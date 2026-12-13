from math import pi
from qiskit import QuantumCircuit


def build_circuit(index):
    q = QuantumCircuit(3)
    q.x(2)
    for j in range(2):
        q.h(j)
        q.cp(2*pi*index*(2**j)/4, j, 2)
    q.swap(0, 1)
    q.h(0)
    q.cp(-pi/2, 0, 1)
    q.h(1)
    return q
