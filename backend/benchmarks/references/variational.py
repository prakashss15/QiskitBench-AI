from qiskit import QuantumCircuit


def build_circuit(alpha, beta):
    q = QuantumCircuit(2)
    q.ry(alpha, 0)
    q.cx(0, 1)
    q.p(beta, 1)
    return q
