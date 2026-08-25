import json
import time

import httpx
import pytest

import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "http://localhost:8000"
API_KEY = os.environ.get("API_KEY", "test-key")
HEADERS = {"X-API-Key": API_KEY}


@pytest.mark.integration
def test_health_is_public():
    response = httpx.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")


@pytest.mark.integration
def test_latest_requires_api_key():
    response = httpx.get(f"{BASE_URL}/latest")
    assert response.status_code == 403


@pytest.mark.integration
def test_latest_with_valid_key_returns_data_or_404():
    response = httpx.get(f"{BASE_URL}/latest", headers=HEADERS)
    assert response.status_code in (200, 404)


@pytest.mark.integration
def test_status_requires_api_key():
    response = httpx.get(f"{BASE_URL}/status")
    assert response.status_code == 403


@pytest.mark.integration
def test_status_with_valid_key():
    response = httpx.get(f"{BASE_URL}/status", headers=HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert "mqtt_connected" in data
    assert "database_connected" in data
