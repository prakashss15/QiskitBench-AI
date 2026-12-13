from qiskit import QuantumCircuit


def build_circuit(theta, error):
    q = QuantumCircuit(3)
    q.ry(theta, 0)
    q.cx(0, 1)
    q.cx(0, 2)
    for j in range(3):
        q.h(j)
    q.z(error)
    for j in range(3):
        q.h(j)
    q.cx(0, 1)
    q.cx(0, 2)
    q.ccx(1, 2, 0)
    return q
