import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request

from app.auth import require_api_key
from app.config import Settings, get_settings
from app.influx_client import InfluxWriter
from app.logging_setup import configure_logging
from app.models import HealthResponse, LatestTelemetry, RootResponse, StatusResponse
from app.mqtt_client import MQTTSubscriber
from app.services.email_service import EmailService
from app.services.telemetry_service import TelemetryService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    logger.info("Aplicação iniciada")

    influx = InfluxWriter(settings)
    email = EmailService(settings)
    telemetry = TelemetryService(settings, influx, email)
    mqtt_subscriber = MQTTSubscriber(settings, telemetry.process_payload)

    app.state.settings = settings
    app.state.influx = influx
    app.state.telemetry = telemetry
    app.state.mqtt = mqtt_subscriber

    mqtt_subscriber.start()

    yield

    mqtt_subscriber.stop()
    influx.close()
    logger.info("Aplicação encerrada")


app = FastAPI(
    title="Warehouse Environmental Monitoring API",
    description="Backend subscriber MQTT para monitoramento ambiental de armazém industrial.",
    version="1.0.0",
    lifespan=lifespan,
)


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def _mqtt(request: Request) -> MQTTSubscriber:
    return request.app.state.mqtt


def _influx(request: Request) -> InfluxWriter:
    return request.app.state.influx


def _telemetry(request: Request) -> TelemetryService:
    return request.app.state.telemetry


@app.get("/", response_model=RootResponse)
def root() -> RootResponse:
    return RootResponse(
        service="Warehouse Environmental Monitoring API",
        status="running",
    )


@app.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    mqtt_ok = _mqtt(request).connected
    influx_ok = _influx(request).is_connected()

    if mqtt_ok and influx_ok:
        status = "healthy"
    elif mqtt_ok or influx_ok:
        status = "degraded"
    else:
        status = "unhealthy"

    return HealthResponse(
        status=status,
        mqtt="connected" if mqtt_ok else "disconnected",
        influxdb="connected" if influx_ok else "disconnected",
    )


@app.get("/latest", response_model=LatestTelemetry, dependencies=[Depends(require_api_key)])
def latest(request: Request) -> LatestTelemetry:
    reading = _telemetry(request).get_latest()
    if reading is None:
        raise HTTPException(
            status_code=404,
            detail="Nenhuma telemetria recebida ainda.",
        )
    return reading


@app.get("/status", response_model=StatusResponse, dependencies=[Depends(require_api_key)])
def status(request: Request) -> StatusResponse:
    return StatusResponse(
        mqtt_connected=_mqtt(request).connected,
        database_connected=_influx(request).is_connected(),
        device=_settings(request).device_id,
    )
