import logging
from datetime import datetime

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

from app.config import Settings

logger = logging.getLogger(__name__)


class InfluxWriter:
    """Responsável apenas pela comunicação com o InfluxDB 2.x."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = InfluxDBClient(
            url=settings.influxdb_url,
            token=settings.influxdb_write_token,
            org=settings.influxdb_org,
            timeout=10_000,
        )
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
        logger.info("Cliente InfluxDB configurado em %s", settings.influxdb_url)

    def write_environment(
        self,
        *,
        temperature: float,
        humidity: float,
        alert: bool,
        timestamp: datetime,
    ) -> None:
        point = (
            Point("environment")
            .tag("device_id", self._settings.device_id)
            .tag("location", self._settings.location)
            .field("temperature", float(temperature))
            .field("humidity", float(humidity))
            .field("alert", bool(alert))
            .time(timestamp, WritePrecision.NS)
        )
        self._write_api.write(
            bucket=self._settings.influxdb_bucket,
            org=self._settings.influxdb_org,
            record=point,
        )

    def is_connected(self) -> bool:
        try:
            return bool(self._client.ping())
        except Exception as exc:
            logger.warning("Falha ao verificar InfluxDB: %s", exc)
            return False

    def close(self) -> None:
        try:
            self._write_api.close()
            self._client.close()
            logger.info("Cliente InfluxDB encerrado")
        except Exception as exc:
            logger.warning("Erro ao fechar o cliente InfluxDB: %s", exc)
