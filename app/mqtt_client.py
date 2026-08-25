from __future__ import annotations

import logging
from collections.abc import Callable

import paho.mqtt.client as mqtt

from app.config import Settings

logger = logging.getLogger(__name__)

OnMessageCallback = Callable[[str], None]


class MQTTSubscriber:
    """Cliente MQTT que recebe telemetria e encaminha para o serviço."""

    def __init__(self, settings: Settings, on_message: OnMessageCallback) -> None:
        self._settings = settings
        self._on_message = on_message
        self._connected = False

        import uuid
        client_id = f"{settings.mqtt_client_id}-{uuid.uuid4().hex[:8]}"

        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            protocol=mqtt.MQTTv311,
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._handle_message
        self._client.reconnect_delay_set(min_delay=1, max_delay=30)

        if settings.mqtt_username:
            self._client.username_pw_set(
                settings.mqtt_username,
                self._settings.mqtt_password or None,
            )

        # Estrutura pronta para TLS; certificados customizados ficam para depois.
        if settings.mqtt_use_tls:
            self._client.tls_set()

    @property
    def connected(self) -> bool:
        return self._connected

    def start(self) -> None:
        logger.info("Conectando ao broker MQTT...")
        try:
            result = self._client.connect_async(
                host=self._settings.mqtt_broker,
                port=self._settings.mqtt_port,
                keepalive=self._settings.mqtt_keepalive,
            )
            if result != mqtt.MQTT_ERR_SUCCESS:
                logger.error("Não foi possível iniciar a conexão MQTT: %s", result)
            self._client.loop_start()
        except Exception as exc:
            logger.error("Falha ao conectar ao broker MQTT: %s", exc)

    def stop(self) -> None:
        try:
            self._client.loop_stop()
            self._client.disconnect()
            self._connected = False
            logger.info("MQTT desconectado")
        except Exception as exc:
            logger.warning("Erro ao desconectar o MQTT: %s", exc)

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        connect_flags: object,
        reason_code: mqtt.ReasonCode,
        properties: object | None,
    ) -> None:
        if reason_code.is_failure:
            self._connected = False
            logger.error("Falha na conexão MQTT: %s", reason_code)
            return

        self._connected = True
        logger.info("MQTT conectado")

        result, _mid = client.subscribe(self._settings.mqtt_topic_telemetry, qos=1)
        if result == mqtt.MQTT_ERR_SUCCESS:
            logger.info("Inscrito no tópico %s", self._settings.mqtt_topic_telemetry)
        else:
            logger.error("Falha ao se inscrever no tópico MQTT: %s", result)

    def _on_disconnect(
        self,
        client: mqtt.Client,
        userdata: object,
        disconnect_flags: object,
        reason_code: mqtt.ReasonCode,
        properties: object | None,
    ) -> None:
        self._connected = False
        if reason_code.is_failure:
            logger.warning(
                "MQTT desconectado (%s). Tentando reconectar automaticamente...",
                reason_code,
            )
        else:
            logger.info("MQTT desconectado")

    def _handle_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        try:
            payload = message.payload.decode("utf-8")
        except UnicodeDecodeError:
            logger.warning("Payload MQTT inválido: conteúdo não é UTF-8")
            return

        logger.debug("Mensagem MQTT recebida no tópico %s", message.topic)

        try:
            self._on_message(payload)
        except Exception as exc:
            logger.error("Erro ao processar mensagem MQTT: %s", exc)
