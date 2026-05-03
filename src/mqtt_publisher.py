import json
import time
import random
from typing import Dict, Tuple

import paho.mqtt.client as mqtt

from src.network_model import build_sample_network, build_telemetry_payload, sample_telemetry


class TelemetryPublisher:
    def __init__(self, broker_host: str = "localhost", broker_port: int = 1883, topic_prefix: str = "telemetry"):
        self.client = mqtt.Client()
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.topic_prefix = topic_prefix

    def connect(self) -> None:
        self.client.connect(self.broker_host, self.broker_port, keepalive=60)
        self.client.loop_start()

    def disconnect(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def build_topic(self, source: str, target: str) -> str:
        device_id = f"router-{source}-{target}"
        return f"{self.topic_prefix}/{device_id}/metrics"

    def publish_message(self, source: str, target: str, payload: Dict) -> None:
        topic = self.build_topic(source, target)
        self.client.publish(topic, json.dumps(payload), qos=1)
        print(f"Published to {topic}: {payload}")

    def publish_loop(self, interval_seconds: float = 2.0, iterations: int = 8) -> None:
        graph = build_sample_network()
        telemetry = sample_telemetry(graph)
        self.connect()

        try:
            for iteration in range(iterations):
                print(f"Publishing iteration {iteration + 1}/{iterations}")
                for (source, target), metrics in telemetry.items():
                    payload = build_telemetry_payload(
                        source,
                        target,
                        metrics["latency"],
                        metrics["bandwidth_mbps"],
                        metrics["packet_loss"],
                    )
                    self.publish_message(source, target, payload)
                time.sleep(interval_seconds)

                # refresh telemetry metrics to simulate changing network conditions
                telemetry = sample_telemetry(graph, seed=random.randint(0, 9999))
        finally:
            self.disconnect()


if __name__ == "__main__":
    publisher = TelemetryPublisher()
    publisher.publish_loop(interval_seconds=2.5, iterations=6)
