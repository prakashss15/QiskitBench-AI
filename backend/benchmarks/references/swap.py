from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(2)
    q.cx(0, 1)
    q.cx(1, 0)
    q.cx(0, 1)
    return q
