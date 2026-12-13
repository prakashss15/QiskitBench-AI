from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(4)
    q.h(0)
    for j in range(1, 4):
        q.cx(0, j)
    return q
