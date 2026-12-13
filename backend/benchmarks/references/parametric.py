from qiskit import QuantumCircuit


def build_circuit(theta, phi):
    q = QuantumCircuit(2)
    q.ry(theta, 0)
    q.rx(phi, 1)
    q.cx(0, 1)
    return q
