import random
from datetime import datetime, timezone

import networkx as nx


def build_sample_network() -> nx.DiGraph:
    """Build a sample directed network graph for routing optimization."""
    graph = nx.DiGraph()
    edges = [
        ("A", "B", 10, 100),
        ("A", "C", 20, 80),
        ("A", "D", 40, 30),
        ("B", "C", 5, 70),
        ("B", "D", 15, 100),
        ("B", "E", 35, 40),
        ("C", "D", 10, 60),
        ("C", "E", 25, 90),
        ("D", "E", 5, 120),
    ]

    for source, target, latency, capacity in edges:
        graph.add_edge(source, target, latency=latency, capacity=capacity)

    return graph


def build_telemetry_payload(source: str, target: str, latency: float, bandwidth: float, packet_loss: float) -> dict:
    return {
        "edge": f"{source}->{target}",
        "source": source,
        "target": target,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "latency_ms": round(latency, 3),
        "bandwidth_mbps": round(bandwidth, 3),
        "packet_loss": round(packet_loss, 5),
    }


def sample_telemetry(graph: nx.DiGraph, seed: int = 42) -> dict:
    """Generate synthetic telemetry for every edge in the graph."""
    random.seed(seed)
    telemetry = {}
    for source, target, data in graph.edges(data=True):
        base_latency = data["latency"]
        capacity = data["capacity"]
        usage = random.uniform(0.15, 0.75) * capacity
        packet_loss = random.uniform(0.001, 0.03)
        latency = base_latency + random.uniform(-2.0, 5.0)
        telemetry[(source, target)] = {
            "latency": max(1.0, latency),
            "bandwidth_mbps": round(min(capacity, usage), 3),
            "packet_loss": round(packet_loss, 5),
        }
    return telemetry


def format_graph(graph: nx.DiGraph) -> list:
    return [
        {
            "edge": f"{u}->{v}",
            "latency_ms": data["latency"],
            "capacity_mbps": data["capacity"],
        }
        for u, v, data in graph.edges(data=True)
    ]


if __name__ == "__main__":
    network = build_sample_network()
    print("Sample network edges:")
    for line in format_graph(network):
        print(line)
    print("\nSample telemetry:")
    for edge, payload in sample_telemetry(network).items():
        print(edge, payload)
