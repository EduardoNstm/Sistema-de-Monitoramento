from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações carregadas do ambiente / arquivo .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    mqtt_broker: str = "broker.hivemq.com"
    mqtt_port: int = 1883
    mqtt_topic_telemetry: str = "armazem/01/telemetria"
    mqtt_topic_status: str = "armazem/01/status"
    mqtt_username: str = ""
    mqtt_password: str = ""
    mqtt_client_id: str = "backend-armazem-01"
    mqtt_use_tls: bool = False
    mqtt_keepalive: int = 60

    influxdb_url: str = "http://influxdb:8086"
    influxdb_token: str = "PREENCHER_TOKEN_INFLUXDB"
    influxdb_org: str = "armazem"
    influxdb_bucket: str = "monitoramento"

    device_id: str = "esp32-armazem-01"
    location: str = "armazem-01"


@lru_cache
def get_settings() -> Settings:
    return Settings()
