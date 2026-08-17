from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_serializer


class TelemetryData(BaseModel):
    """Payload JSON enviado pelo ESP32 via MQTT."""

    temperatura: float
    umidade: float
    alerta: bool


class LatestTelemetry(BaseModel):
    """Última leitura válida, enriquecida pelo backend."""

    temperatura: float
    umidade: float
    alerta: bool
    device_id: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        utc_value = value.astimezone(timezone.utc).replace(microsecond=0)
        return utc_value.isoformat().replace("+00:00", "Z")


class RootResponse(BaseModel):
    service: str
    status: str


class HealthResponse(BaseModel):
    status: str
    mqtt: str
    influxdb: str


class StatusResponse(BaseModel):
    mqtt_connected: bool
    database_connected: bool
    device: str
