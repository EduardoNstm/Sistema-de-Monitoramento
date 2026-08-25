import logging
import smtplib
import ssl
from email.mime.text import MIMEText

from app.config import Settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _enabled(self) -> bool:
        return bool(self._settings.smtp_user and self._settings.alert_recipients)

    def _recipients(self) -> list[str]:
        return [r.strip() for r in self._settings.alert_recipients.split(",") if r.strip()]

    def _send(self, subject: str, body: str) -> None:
        if not self._enabled():
            return

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = self._settings.smtp_from or self._settings.smtp_user
        msg["To"] = ", ".join(self._recipients())

        context = ssl.create_default_context()
        with smtplib.SMTP(self._settings.smtp_host, self._settings.smtp_port) as server:
            server.starttls(context=context)
            server.login(self._settings.smtp_user, self._settings.smtp_password)
            server.sendmail(msg["From"], self._recipients(), msg.as_string())

        logger.info("E-mail enviado", extra={"subject": subject, "recipients": self._recipients()})

    def send_alert(self, temperatura: float, umidade: float, device_id: str) -> None:
        subject = f"[ALERTA] Condições críticas detectadas — {device_id}"
        body = (
            f"Dispositivo: {device_id}\n"
            f"Temperatura: {temperatura:.1f} °C\n"
            f"Umidade: {umidade:.1f} %\n\n"
            "Os limites ambientais foram excedidos. Verifique o armazém."
        )
        try:
            self._send(subject, body)
        except Exception as exc:
            logger.error("Falha ao enviar e-mail de alerta: %s", exc)

    def send_recovery(self, temperatura: float, umidade: float, device_id: str) -> None:
        subject = f"[NORMALIZADO] Condições restabelecidas — {device_id}"
        body = (
            f"Dispositivo: {device_id}\n"
            f"Temperatura: {temperatura:.1f} °C\n"
            f"Umidade: {umidade:.1f} %\n\n"
            "As condições ambientais voltaram ao normal."
        )
        try:
            self._send(subject, body)
        except Exception as exc:
            logger.error("Falha ao enviar e-mail de normalização: %s", exc)
