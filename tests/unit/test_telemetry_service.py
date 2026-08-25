import pytest
from unittest.mock import MagicMock, patch
from app.config import Settings
from app.services.telemetry_service import TelemetryService
from app.services.email_service import EmailService
from app.influx_client import InfluxWriter


@pytest.fixture
def settings() -> Settings:
    return Settings(
        influxdb_write_token="test-token",
        api_key="test-key",
        device_id="esp32-test",
    )


@pytest.fixture
def influx_mock() -> MagicMock:
    return MagicMock(spec=InfluxWriter)


@pytest.fixture
def email_mock() -> MagicMock:
    return MagicMock(spec=EmailService)


@pytest.fixture
def service(settings, influx_mock, email_mock) -> TelemetryService:
    return TelemetryService(settings, influx_mock, email_mock)


def valid_payload(alerta: bool = False) -> str:
    return f'{{"temperatura": 25.0, "umidade": 60.0, "alerta": {str(alerta).lower()}}}'


class TestProcessPayload:
    def test_valid_payload_saves_to_influx(self, service, influx_mock):
        service.process_payload(valid_payload())
        influx_mock.write_environment.assert_called_once()

    def test_malformed_json_does_not_save(self, service, influx_mock):
        service.process_payload("not-json")
        influx_mock.write_environment.assert_not_called()

    def test_invalid_schema_does_not_save(self, service, influx_mock):
        service.process_payload('{"wrong_field": 1}')
        influx_mock.write_environment.assert_not_called()

    def test_invalid_payload_does_not_raise(self, service):
        service.process_payload("not-json")


class TestGetLatest:
    def test_returns_none_before_first_reading(self, service):
        assert service.get_latest() is None

    def test_returns_data_after_process_payload(self, service):
        service.process_payload(valid_payload())
        result = service.get_latest()
        assert result is not None
        assert result.temperatura == 25.0
        assert result.umidade == 60.0


class TestAlertDebounce:
    def test_false_to_true_sends_alert(self, service, email_mock):
        service.process_payload(valid_payload(alerta=True))
        email_mock.send_alert.assert_called_once()
        email_mock.send_recovery.assert_not_called()

    def test_consecutive_true_sends_alert_only_once(self, service, email_mock):
        service.process_payload(valid_payload(alerta=True))
        service.process_payload(valid_payload(alerta=True))
        service.process_payload(valid_payload(alerta=True))
        email_mock.send_alert.assert_called_once()

    def test_true_to_false_sends_recovery(self, service, email_mock):
        service.process_payload(valid_payload(alerta=True))
        service.process_payload(valid_payload(alerta=False))
        email_mock.send_recovery.assert_called_once()

    def test_false_to_false_sends_nothing(self, service, email_mock):
        service.process_payload(valid_payload(alerta=False))
        service.process_payload(valid_payload(alerta=False))
        email_mock.send_alert.assert_not_called()
        email_mock.send_recovery.assert_not_called()
