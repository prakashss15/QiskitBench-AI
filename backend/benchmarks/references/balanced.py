from qiskit import QuantumCircuit


def build_circuit(mask):
    q = QuantumCircuit(3)
    q.x(2)
    for j in range(3):
        q.h(j)
    for j in range(2):
        if mask & (1 << j):
            q.cx(j, 2)
    q.h(0)
    q.h(1)
    return q
