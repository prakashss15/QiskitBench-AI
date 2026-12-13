from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(2)
    q.h(0)
    q.cx(0, 1)
    return q
