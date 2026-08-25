import pytest
from unittest.mock import MagicMock, patch
from app.config import Settings
from app.services.email_service import EmailService


@pytest.fixture
def settings_with_smtp() -> Settings:
    return Settings(
        influxdb_write_token="t",
        api_key="k",
        smtp_user="user@gmail.com",
        smtp_password="app-password",
        smtp_from="user@gmail.com",
        alert_recipients="dest@example.com",
    )


@pytest.fixture
def settings_no_smtp() -> Settings:
    return Settings(influxdb_write_token="t", api_key="k")


class TestEmailService:
    def test_send_alert_calls_smtp_when_configured(self, settings_with_smtp):
        service = EmailService(settings_with_smtp)
        with patch("smtplib.SMTP") as mock_smtp:
            instance = MagicMock()
            mock_smtp.return_value.__enter__ = MagicMock(return_value=instance)
            mock_smtp.return_value.__exit__ = MagicMock(return_value=False)
            service.send_alert(39.0, 75.0, "esp32-test")
            mock_smtp.assert_called_once_with("smtp.gmail.com", 587)

    def test_send_alert_does_not_raise_when_not_configured(self, settings_no_smtp):
        service = EmailService(settings_no_smtp)
        service.send_alert(39.0, 75.0, "esp32-test")

    def test_send_recovery_does_not_raise_when_not_configured(self, settings_no_smtp):
        service = EmailService(settings_no_smtp)
        service.send_recovery(25.0, 60.0, "esp32-test")

    def test_smtp_failure_does_not_propagate(self, settings_with_smtp):
        service = EmailService(settings_with_smtp)
        with patch("smtplib.SMTP", side_effect=ConnectionRefusedError):
            service.send_alert(39.0, 75.0, "esp32-test")
