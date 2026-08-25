import json
import time

import httpx
import paho.mqtt.client as mqtt
import pytest

import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://localhost:8000"
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 8883
MQTT_TOPIC = "armazem/01/telemetria"
API_KEY = os.environ.get("API_KEY", "test-key")
HEADERS = {"X-API-Key": API_KEY}


def publish_payload(payload: dict, use_tls: bool = True) -> None:
    import uuid
    client_id = f"e2e-test-publisher-{uuid.uuid4().hex[:8]}"
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
    )
    if use_tls:
        client.tls_set()
        client.tls_insecure_set(True)
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=10)
    client.loop_start()
    time.sleep(1)
    client.publish(MQTT_TOPIC, json.dumps(payload))
    time.sleep(1)
    client.loop_stop()
    client.disconnect()


@pytest.mark.e2e
def test_normal_flow():
    payload = {"temperatura": 25.0, "umidade": 60.0, "alerta": False}
    publish_payload(payload)

    deadline = time.time() + 5
    while time.time() < deadline:
        response = httpx.get(f"{BASE_URL}/latest", headers=HEADERS)
        if response.status_code == 200:
            data = response.json()
            if data["temperatura"] == 25.0 and data["umidade"] == 60.0:
                return
        time.sleep(0.5)

    pytest.fail("Dado não apareceu em /latest dentro de 5 segundos")


@pytest.mark.e2e
def test_alert_flow():
    payload = {"temperatura": 40.0, "umidade": 80.0, "alerta": True}
    publish_payload(payload)
    time.sleep(2)

    response = httpx.get(f"{BASE_URL}/latest", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["alerta"] is True


@pytest.mark.e2e
def test_security_no_api_key_returns_403():
    response = httpx.get(f"{BASE_URL}/latest")
    assert response.status_code == 403


@pytest.mark.e2e
def test_security_wrong_api_key_returns_403():
    response = httpx.get(f"{BASE_URL}/latest", headers={"X-API-Key": "wrong"})
    assert response.status_code == 403


@pytest.mark.e2e
def test_health_is_public():
    response = httpx.get(f"{BASE_URL}/health")
    assert response.status_code == 200
