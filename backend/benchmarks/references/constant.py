from qiskit import QuantumCircuit


def build_circuit(offset):
    q = QuantumCircuit(3)
    q.x(2)
    for j in range(3):
        q.h(j)
    if offset:
        q.x(2)
    q.h(0)
    q.h(1)
    return q
