import argparse
import json
from pathlib import Path

from src.network_model import build_sample_network, sample_telemetry
from src.mqtt_publisher import TelemetryPublisher
from src.mqtt_subscriber import TelemetrySubscriber
from src.qubo_optimizer import QuboRoutingOptimizer


def run_publish(args: argparse.Namespace) -> None:
    publisher = TelemetryPublisher(broker_host=args.broker_host, broker_port=args.broker_port)
    publisher.publish_loop(interval_seconds=args.interval, iterations=args.iterations)


def run_subscribe(args: argparse.Namespace) -> None:
    subscriber = TelemetrySubscriber(broker_host=args.broker_host, broker_port=args.broker_port)
    metrics = subscriber.collect_metrics(timeout_seconds=args.timeout)
    print(json.dumps(metrics, indent=2))


def run_optimize(args: argparse.Namespace) -> None:
    graph = build_sample_network()
    telemetry = sample_telemetry(graph)
    optimizer = QuboRoutingOptimizer(graph, telemetry)
    result = optimizer.solve_qaoa(source=args.source, sink=args.sink, shots=args.shots, reps=args.reps)

    if result is None:
        print("No valid optimization result returned.")
        return

    print("--- Optimization Result ---")
    print(f"Source: {args.source}")
    print(f"Sink: {args.sink}")
    print(f"Bitstring: {result.bitstring}")
    print(f"Selected edges: {result.selected_edges}")
    print(f"Path: {result.path}")
    print(f"Objective energy: {result.energy:.4f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Quantum routing simulation orchestrator")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    publish_parser = subparsers.add_parser("publish", help="Run MQTT telemetry publisher")
    publish_parser.add_argument("--broker-host", default="localhost")
    publish_parser.add_argument("--broker-port", type=int, default=1883)
    publish_parser.add_argument("--interval", type=float, default=2.5)
    publish_parser.add_argument("--iterations", type=int, default=6)
    publish_parser.set_defaults(func=run_publish)

    subscribe_parser = subparsers.add_parser("subscribe", help="Collect MQTT telemetry from broker")
    subscribe_parser.add_argument("--broker-host", default="localhost")
    subscribe_parser.add_argument("--broker-port", type=int, default=1883)
    subscribe_parser.add_argument("--timeout", type=float, default=10.0)
    subscribe_parser.set_defaults(func=run_subscribe)

    optimize_parser = subparsers.add_parser("optimize", help="Build QUBO and run QAOA optimization")
    optimize_parser.add_argument("--source", default="A")
    optimize_parser.add_argument("--sink", default="E")
    optimize_parser.add_argument("--shots", type=int, default=256)
    optimize_parser.add_argument("--reps", type=int, default=1)
    optimize_parser.set_defaults(func=run_optimize)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
