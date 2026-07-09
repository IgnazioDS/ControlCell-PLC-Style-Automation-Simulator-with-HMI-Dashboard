"""Optional MQTT bridge.

If CONTROLCELL_MQTT_BROKER is set and paho-mqtt is importable, state and
events are published for external SCADA/historian consumers. Every failure
path degrades to "MQTT disabled" — the simulator never depends on a broker.
"""
import json
import logging

from .. import config

logger = logging.getLogger("controlcell.mqtt")

try:  # pragma: no cover - import guard
    import paho.mqtt.client as paho_mqtt
except ImportError:  # pragma: no cover
    paho_mqtt = None


class MqttBridge:
    def __init__(self, broker: str = config.MQTT_BROKER, port: int = config.MQTT_PORT) -> None:
        self._client = None
        self.enabled = False
        if not broker:
            logger.info("MQTT disabled (no broker configured)")
            return
        if paho_mqtt is None:
            logger.warning("MQTT broker configured but paho-mqtt not installed")
            return
        try:
            client = paho_mqtt.Client(
                callback_api_version=paho_mqtt.CallbackAPIVersion.VERSION2,
                client_id="controlcell-sim",
            )
            client.connect_async(broker, port)
            client.loop_start()  # network I/O on its own thread
            self._client = client
            self.enabled = True
            logger.info("MQTT bridge connecting to %s:%s", broker, port)
        except Exception:
            logger.exception("MQTT connection setup failed; bridge disabled")

    def publish_state(self, state_payload: dict) -> None:
        self._publish(config.MQTT_TOPIC_STATE, state_payload)

    def publish_events(self, events: list[dict]) -> None:
        for event in events:
            self._publish(config.MQTT_TOPIC_EVENTS, event)

    def _publish(self, topic: str, payload: dict) -> None:
        if not self.enabled or self._client is None:
            return
        try:
            self._client.publish(topic, json.dumps(payload, default=str), qos=0)
        except Exception:
            logger.exception("MQTT publish to %s failed", topic)

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:
                logger.exception("MQTT shutdown error")
