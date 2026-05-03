# Quantum-Based Network Traffic Optimization using IoT Telemetry

## Overview
This project demonstrates a practical end-to-end architecture for optimizing routing decisions in a small simulated network using real-time IoT telemetry and quantum optimization with Qiskit.

It is designed for IoT engineers moving into quantum-enhanced network automation.

---

## 1. Problem Definition

### Network congestion problem
Network congestion occurs when multiple flows compete for limited bandwidth on the same links. As load grows, latency increases, packet loss rises, and end-to-end throughput degrades.

### Why classical routing is sometimes insufficient
Classical routing protocols use heuristics or shortest-path metrics that can miss globally optimal routes under dynamic telemetry conditions. In medium-sized networks, finding the best combination of routes while simultaneously satisfying capacity and flow constraints becomes combinatorial.

### Where quantum optimization fits
Quantum optimization can encode routing decisions as a binary optimization problem (QUBO). A quantum algorithm such as QAOA can then search for low-cost routing patterns using a hardware-inspired approach, making it a useful experimental tool for improving decision quality in dynamic IoT networks.

---

## 2. Architecture Design

### End-to-end architecture

1. IoT device / router simulator publishes link telemetry over MQTT.
2. Local broker receives telemetry and forwards it to subscribers.
3. A Python subscriber collects real-time link metrics.
4. A QUBO builder transforms the network routing problem into a quadratic binary model.
5. Qiskit runs QAOA on a quantum simulator to find an optimized edge selection.
6. A Flask automation API receives the selected route and exposes it for network policy enforcement.

### Components

- `src/network_model.py`: defines the graph model and sample dataset.
- `src/mqtt_publisher.py`: publishes link metrics to MQTT topics.
- `src/mqtt_subscriber.py`: listens for telemetry and keeps the latest metrics.
- `src/qubo_optimizer.py`: builds the QUBO, converts it to a Hamiltonian, and runs QAOA.
- `src/routing_api.py`: exposes a REST endpoint to accept and read routing decisions.
- `docker-compose.yml`: launches a local MQTT broker.

### Data flow steps

1. Telemetry simulator publishes messages to `telemetry/{device_id}/metrics`.
2. Subscriber listens to those topics and stores metrics for every edge.
3. The optimizer reads the graph and current telemetry values.
4. QUBO is built using latency, congestion, and flow constraints.
5. QAOA runs on Qiskit simulator to produce an optimal bitstring.
6. The bitstring is decoded into a routing path.
7. The Flask API receives the routing decision as JSON.

---

## 3. Network Modeling

### Graph representation
The network is represented as a directed graph. Each edge is a candidate route segment with:

- `latency`: base latency in milliseconds
- `capacity`: available bandwidth capacity in Mbps

### Sample dataset (5 nodes)

Nodes: `A`, `B`, `C`, `D`, `E`

Edges:

- A → B: latency=10 ms, capacity=100 Mbps
- A → C: latency=20 ms, capacity=80 Mbps
- B → C: latency=5 ms, capacity=70 Mbps
- B → D: latency=15 ms, capacity=100 Mbps
- C → D: latency=10 ms, capacity=60 Mbps
- C → E: latency=25 ms, capacity=90 Mbps
- D → E: latency=5 ms, capacity=120 Mbps
- A → D: latency=40 ms, capacity=30 Mbps
- B → E: latency=35 ms, capacity=40 Mbps

The graph is built in `src/network_model.py`.

---

## 4. MQTT Data Pipeline

### Topic structure

Telemetry is published with the topic:

```
telemetry/{device_id}/metrics
```

Example device IDs:

- `router-A-B`
- `router-C-D`

### JSON telemetry payload example

```json
{
  "edge": "A->B",
  "source": "A",
  "target": "B",
  "timestamp": "2026-05-03T12:00:00Z",
  "latency_ms": 11.8,
  "bandwidth_mbps": 45.3,
  "packet_loss": 0.012
}
```

### MQTT publisher + subscriber

- Run `python src/mqtt_publisher.py` to publish synthetic edge metrics to the local broker.
- Run `python src/mqtt_subscriber.py` to subscribe to telemetry updates and keep the latest values.

---

## 5. QUBO Formulation (CORE)

### Binary variables

Each directed edge is represented by a binary variable `x_e`:

- `x_e = 1` if the edge is included in the selected route
- `x_e = 0` otherwise

### Cost function

The cost function minimizes:

- link latency
- congestion penalty from usage/capacity
- packet loss impact

For an edge `e`, the linear term is:

```
latency_e + congestion_weight * (usage_e / capacity_e) + loss_weight * packet_loss_e
```

### Constraints

The route must obey flow conservation:

- source node: outgoing flow − incoming flow = 1
- sink node: incoming flow − outgoing flow = 1
- intermediate nodes: incoming flow − outgoing flow = 0

These constraints are added as quadratic penalty terms in the QUBO.

---

## 6. Quantum Algorithm Implementation

### Approach

1. Build the QUBO matrix from the directed graph and telemetry.
2. Convert the QUBO into a Pauli Hamiltonian using binary-to-Z operator mapping.
3. Run QAOA on Qiskit `Aer` simulator.
4. Extract the highest-probability bitstring.

### Running the optimizer

Use:

```bash
python src/run_simulation.py optimize --source A --sink E
```

This will print the selected routing path and the QAOA bitstring.

---

## 7. Result Interpretation

### Convert bitstring → routing path

The optimizer decodes the bitstring into selected edges. It then reconstructs a directed path from the source to the sink.

Example routing output:

```text
Selected path: A -> B -> D -> E
Selected edges: ['A->B', 'B->D', 'D->E']
```

The route is then ready to be pushed to an automation API.

---

## 8. Automation Layer

### REST API design

A Flask service exposes:

- `POST /routing/decision`: submit routing decisions
- `GET /routing/latest`: read the latest decision

Example payload:

```json
{
  "source": "A",
  "sink": "E",
  "path": ["A", "B", "D", "E"],
  "selected_edges": ["A->B", "B->D", "D->E"],
  "cost": 84.6
}
```

---

## 9. Simulation Setup

### Docker services

Use `docker-compose.yml` to launch a local MQTT broker:

```bash
docker compose up -d
```

The broker listens on:

- `localhost:1883`

### Running the simulator

1. Start the broker.
2. Run `python src/mqtt_publisher.py` to stream edge telemetry.
3. Run `python src/mqtt_subscriber.py` to capture incoming metrics.
4. Run the optimizer with `python src/run_simulation.py optimize --source A --sink E`.
5. Start the automation API with `python src/routing_api.py`.

Optional: Add Mininet later for packet-level emulation, but the current design uses MQTT telemetry and graph routing.

---

## 10. Deployment Steps

### Required tools

- Python 3.11+
- Docker
- `pip` package manager
- `git` (optional)

### Install dependencies

```bash
pip install -r requirements.txt
```

### Local run order

1. `docker compose up -d`
2. `python src/routing_api.py`
3. `python src/mqtt_subscriber.py`
4. `python src/mqtt_publisher.py`
5. `python src/run_simulation.py optimize --source A --sink E`

---

## 11. Scaling Strategy

### From 5 nodes → 1000 nodes

- Replace the small graph with a larger network model stored in a database or telemetry stream.
- Use batching: partition the network into smaller subproblems and solve them in parallel.
- Use classical pre-processing to identify candidate edges and reduce the QUBO size.
- Run quantum optimization as a guidance layer, not a full network controller.

### Role of cloud + batching

- Cloud services can host MQTT ingestion, telemetry storage, and route decision APIs.
- A hybrid pipeline can collect telemetry in Azure IoT Hub, forward metrics to a compute layer, and use a quantum simulator or hardware-access layer for optimization.
- Batching helps by solving route subgraphs or service slices together instead of the entire 1000-node graph at once.

---

## File summary

- `docker-compose.yml`: local MQTT broker
- `requirements.txt`: Python dependency list
- `src/network_model.py`: network graph and telemetry generator
- `src/mqtt_publisher.py`: MQTT telemetry publisher
- `src/mqtt_subscriber.py`: MQTT subscriber
- `src/qubo_optimizer.py`: QUBO builder and QAOA optimizer
- `src/routing_api.py`: Flask automation service
- `src/run_simulation.py`: orchestrator for simulation and optimization
