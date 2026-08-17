import logging
import threading
from datetime import datetime, timezone

from pydantic import ValidationError

from app.config import Settings
from app.influx_client import InfluxWriter
from app.models import LatestTelemetry, TelemetryData

logger = logging.getLogger(__name__)


class TelemetryService:
    """Valida, armazena em memória e persiste a telemetria no InfluxDB."""

    def __init__(self, settings: Settings, influx: InfluxWriter) -> None:
        self._settings = settings
        self._influx = influx
        self._lock = threading.Lock()
        self._latest: LatestTelemetry | None = None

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
            "Telemetria recebida: temperatura=%s umidade=%s",
            data.temperatura,
            data.umidade,
        )

        with self._lock:
            self._latest = latest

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

    def get_latest(self) -> LatestTelemetry | None:
        with self._lock:
            return self._latest
