from qiskit import QuantumCircuit


def build_circuit(angle):
    q = QuantumCircuit(1)
    q.rz(angle, 0)
    return q
