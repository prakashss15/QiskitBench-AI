from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(1)
    q.x(0)
    return q
