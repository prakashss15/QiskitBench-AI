from qiskit import QuantumCircuit


def build_circuit(marked):
    q = QuantumCircuit(3)
    for j in range(3):
        q.h(j)
    for iteration in range(2):
        for j in range(3):
            if not (marked & (1 << j)):
                q.x(j)
        q.h(2)
        q.ccx(0, 1, 2)
        q.h(2)
        for j in range(3):
            if not (marked & (1 << j)):
                q.x(j)
            q.h(j)
            q.x(j)
        q.h(2)
        q.ccx(0, 1, 2)
        q.h(2)
        for j in range(3):
            q.x(j)
            q.h(j)
    return q
