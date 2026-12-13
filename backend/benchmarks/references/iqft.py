from math import pi
from qiskit import QuantumCircuit


def build_circuit():
    q = QuantumCircuit(3)
    for j in range(2, -1, -1):
        q.h(j)
        for k in range(j - 1, -1, -1):
            q.cp(pi / (2 ** (j - k)), k, j)
    q.swap(0, 2)
    q = q.inverse()
    return q
