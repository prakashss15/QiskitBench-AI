from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(4)
    q.mcx([0, 1, 2], 3)
    return q
