import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import networkx as nx
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import RZZGate
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize

try:
    from qiskit import Aer
except ImportError:
    from qiskit_aer import Aer


@dataclass
class QuboResult:
    selected_edges: List[str]
    path: List[str]
    bitstring: str
    energy: float
    objective: float


class QuboRoutingOptimizer:
    def __init__(self, graph: nx.DiGraph, telemetry: Dict[Tuple[str, str], Dict[str, float]]):
        self.graph = graph
        self.telemetry = telemetry
        self.edge_list = list(graph.edges(data=True))
        self.edge_index = {(u, v): idx for idx, (u, v, _) in enumerate(self.edge_list)}

    def _edge_cost(self, u: str, v: str, data: dict) -> float:
        metrics = self.telemetry.get((u, v), {})
        latency = metrics.get("latency", data["latency"])
        capacity = data["capacity"]
        usage = metrics.get("bandwidth_mbps", capacity * 0.3)
        packet_loss = metrics.get("packet_loss", 0.01)
        congestion = min(1.0, usage / float(capacity))
        return latency + 50.0 * congestion + 250.0 * packet_loss

    def build_qubo(self, source: str, sink: str, penalty: float = 60.0) -> Tuple[np.ndarray, float]:
        n = len(self.edge_list)
        Q = np.zeros((n, n), dtype=float)
        constant = 0.0

        for idx, (u, v, data) in enumerate(self.edge_list):
            Q[idx, idx] += self._edge_cost(u, v, data)

        for node in self.graph.nodes():
            inflow = [self.edge_index[(u, v)] for u, v in self.graph.in_edges(node)]
            outflow = [self.edge_index[(u, v)] for u, v in self.graph.out_edges(node)]
            if node == source:
                desired = 1
            elif node == sink:
                desired = -1
            else:
                desired = 0

            charges = {}
            for idx in inflow:
                charges[idx] = charges.get(idx, 0) - 1
            for idx in outflow:
                charges[idx] = charges.get(idx, 0) + 1

            for i, ci in charges.items():
                for j, cj in charges.items():
                    Q[i, j] += penalty * ci * cj
            constant += penalty * desired * desired
            for idx, charge in charges.items():
                Q[idx, idx] -= 2.0 * penalty * desired * charge

        return Q, constant

    def _qubo_cost(self, x: np.ndarray, Q: np.ndarray, constant: float) -> float:
        return float(x @ Q @ x + constant)

    def _bitstring_cost(self, bitstring: str, Q: np.ndarray, constant: float) -> float:
        x = np.array([int(bit) for bit in reversed(bitstring)], dtype=float)
        return self._qubo_cost(x, Q, constant)

    def _build_qaoa_circuit(self, Q: np.ndarray, constant: float, gamma: float, beta: float) -> QuantumCircuit:
        n = Q.shape[0]
        qc = QuantumCircuit(n)
        for qubit in range(n):
            qc.h(qubit)

        Qsym = (Q + Q.T) / 2
        linear = np.zeros(n, dtype=float)
        quadratic = np.zeros((n, n), dtype=float)

        linear += -0.25 * (np.diag(Qsym) + np.sum(Qsym, axis=1))
        for i in range(n):
            for j in range(i + 1, n):
                quadratic[i, j] = 0.25 * Qsym[i, j]

        for i in range(n):
            angle = 2.0 * gamma * linear[i]
            if abs(angle) > 1e-12:
                qc.rz(angle, i)

        for i in range(n):
            for j in range(i + 1, n):
                angle = 2.0 * gamma * quadratic[i, j]
                if abs(angle) > 1e-12:
                    qc.append(RZZGate(angle), [i, j])

        for qubit in range(n):
            qc.rx(2.0 * beta, qubit)

        return qc

    def _evaluate_qaoa(self, Q: np.ndarray, constant: float, gamma: float, beta: float) -> float:
        qc = self._build_qaoa_circuit(Q, constant, gamma, beta)
        state = Statevector(qc)
        probs = state.probabilities_dict()
        expectation = 0.0
        for bitstring, prob in probs.items():
            expectation += prob * self._bitstring_cost(bitstring, Q, constant)
        return expectation

    def _find_best_bitstring(self, Q: np.ndarray, constant: float, gamma: float, beta: float) -> str:
        qc = self._build_qaoa_circuit(Q, constant, gamma, beta)
        state = Statevector(qc)
        probabilities = state.probabilities_dict()
        if not probabilities:
            return "0" * Q.shape[0]
        return max(probabilities.items(), key=lambda item: item[1])[0]

    def solve_qaoa(self, source: str, sink: str, reps: int = 1, maxiter: int = 80) -> Optional[QuboResult]:
        Q, constant = self.build_qubo(source, sink)
        n = Q.shape[0]

        def objective(params: np.ndarray) -> float:
            gammas = params[:reps]
            betas = params[reps:]
            result = 0.0
            for r in range(reps):
                result += self._evaluate_qaoa(Q, constant, gammas[r], betas[r])
            return result

        x0 = np.concatenate([np.full(reps, 0.8), np.full(reps, 0.8)])
        bounds = [(0.0, np.pi)] * (2 * reps)
        minimize_result = minimize(objective, x0, method="COBYLA", options={"maxiter": maxiter})

        angles = minimize_result.x
        gamma_opt = angles[:reps][-1]
        beta_opt = angles[reps:][-1]
        bitstring = self._find_best_bitstring(Q, constant, gamma_opt, beta_opt)
        path = self._bitstring_to_path(bitstring, source, sink)
        selected_edges = [f"{u}->{v}" for u, v in self._decode_bitstring(bitstring)]
        energy = self._bitstring_cost(bitstring, Q, constant)

        return QuboResult(
            selected_edges=selected_edges,
            path=path,
            bitstring=bitstring,
            energy=energy,
            objective=energy,
        )


if __name__ == "__main__":
    import json
    from src.network_model import build_sample_network, sample_telemetry

    network = build_sample_network()
    telemetry = sample_telemetry(network)
    optimizer = QuboRoutingOptimizer(network, telemetry)
    result = optimizer.solve_qaoa(source="A", sink="E")
    if result is not None:
        print("Optimal bitstring:", result.bitstring)
        print("Selected edges:", result.selected_edges)
        print("Path:", result.path)
        print("Energy:", result.energy)
    else:
        print("QAOA did not return a valid result.")
