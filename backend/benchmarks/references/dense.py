from qiskit import QuantumCircuit


def build_circuit(message):
    q = QuantumCircuit(2)
    q.h(0)
    q.cx(0, 1)
    if message & 1:
        q.z(0)
    if message & 2:
        q.x(0)
    q.cx(0, 1)
    q.h(0)
    return q
