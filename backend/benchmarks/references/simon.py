from qiskit import QuantumCircuit


def build_circuit(secret):
    q = QuantumCircuit(4)
    q.h(0)
    q.h(1)
    for x in range(4):
        value = min(x, x ^ secret)
        for j in range(2):
            if not (x & (1 << j)):
                q.x(j)
        for j in range(2):
            if value & (1 << j):
                q.ccx(0, 1, 2+j)
        for j in range(2):
            if not (x & (1 << j)):
                q.x(j)
    q.h(0)
    q.h(1)
    return q
