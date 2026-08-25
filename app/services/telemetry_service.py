import logging
import threading
from datetime import datetime, timezone

from pydantic import ValidationError

from app.config import Settings
from app.influx_client import InfluxWriter
from app.models import LatestTelemetry, TelemetryData
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)


class TelemetryService:
    def __init__(self, settings: Settings, influx: InfluxWriter, email: EmailService) -> None:
        self._settings = settings
        self._influx = influx
        self._email = email
        self._lock = threading.Lock()
        self._latest: LatestTelemetry | None = None
        self._alert_active: bool = False

    def process_payload(self, payload: str) -> None:
        try:
            data = TelemetryData.model_validate_json(payload)
        except ValidationError:
            logger.warning("Payload MQTT inválido")
            return

        received_at = datetime.now(timezone.utc)
        latest = LatestTelemetry(
            temperatura=data.temperatura,
            umidade=data.umidade,
            alerta=data.alerta,
            device_id=self._settings.device_id,
            timestamp=received_at,
        )

        logger.info(
            "Telemetria recebida",
            extra={"temperatura": data.temperatura, "umidade": data.umidade},
        )

        with self._lock:
            self._latest = latest
            self._handle_alert_transition(data, received_at)

        try:
            self._influx.write_environment(
                temperature=data.temperatura,
                humidity=data.umidade,
                alert=data.alerta,
                timestamp=received_at,
            )
            logger.info("Dados salvos no InfluxDB")
        except Exception as exc:
            logger.error("Falha ao salvar no InfluxDB: %s", exc)

    def _handle_alert_transition(self, data: TelemetryData, received_at: datetime) -> None:
        if data.alerta and not self._alert_active:
            self._alert_active = True
            self._email.send_alert(data.temperatura, data.umidade, self._settings.device_id)
        elif not data.alerta and self._alert_active:
            self._alert_active = False
            self._email.send_recovery(data.temperatura, data.umidade, self._settings.device_id)

    def get_latest(self) -> LatestTelemetry | None:
        with self._lock:
            return self._latest
