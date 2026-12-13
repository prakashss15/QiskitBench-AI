from qiskit import QuantumCircuit


def build_circuit(marked):
    q = QuantumCircuit(2)
    for j in range(2):
        q.h(j)
    for iteration in range(1):
        for j in range(2):
            if not (marked & (1 << j)):
                q.x(j)
        q.cz(0, 1)
        for j in range(2):
            if not (marked & (1 << j)):
                q.x(j)
            q.h(j)
            q.x(j)
        q.cz(0, 1)
        for j in range(2):
            q.x(j)
            q.h(j)
    return q
