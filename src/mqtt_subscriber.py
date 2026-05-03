import json
import time
from typing import Any, Dict

import paho.mqtt.client as mqtt


class TelemetrySubscriber:
    def __init__(self, broker_host: str = "localhost", broker_port: int = 1883, topic_filter: str = "telemetry/+/metrics"):
        self.client = mqtt.Client()
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.topic_filter = topic_filter
        self.latest_metrics: Dict[str, Dict[str, Any]] = {}
        self._connected = False

        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Dict, rc: int) -> None:
        if rc == 0:
            self._connected = True
            print(f"Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            client.subscribe(self.topic_filter)
            print(f"Subscribed to {self.topic_filter}")
        else:
            print(f"MQTT connection failed with code {rc}")

    def _on_message(self, client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            edge = payload.get("edge", "unknown")
            self.latest_metrics[edge] = payload
            print(f"Received {edge}: {payload}")
        except json.JSONDecodeError:
            print("Received invalid JSON payload")

    def connect(self) -> None:
        self.client.connect(self.broker_host, self.broker_port, keepalive=60)
        self.client.loop_start()
        timeout = time.time() + 10
        while not self._connected and time.time() < timeout:
            time.sleep(0.1)

    def disconnect(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def collect_metrics(self, timeout_seconds: float = 10.0) -> Dict[str, Dict[str, Any]]:
        self.connect()
        try:
            end_time = time.time() + timeout_seconds
            while time.time() < end_time:
                time.sleep(0.25)
            return self.latest_metrics.copy()
        finally:
            self.disconnect()


if __name__ == "__main__":
    subscriber = TelemetrySubscriber()
    collected = subscriber.collect_metrics(timeout_seconds=12.0)
    print("\nCollected metrics summary:")
    for edge, metric in collected.items():
        print(edge, metric)
