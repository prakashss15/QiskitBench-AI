from qiskit import QuantumCircuit


def build_circuit(mask, offset):
    q = QuantumCircuit(2)
    q.x(1)
    q.h(0)
    q.h(1)
    if mask:
        q.cx(0, 1)
    if offset:
        q.x(1)
    q.h(0)
    return q
