from qiskit import QuantumCircuit


def build_circuit(bit):
    q = QuantumCircuit(1, 1)
    if bit:
        q.x(0)
    q.measure(0, 0)
    return q
