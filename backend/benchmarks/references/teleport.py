from qiskit import QuantumCircuit


def build_circuit(theta, phi):
    q = QuantumCircuit(3, 2)
    q.ry(theta, 0)
    q.p(phi, 0)
    q.h(1)
    q.cx(1, 2)
    q.cx(0, 1)
    q.h(0)
    q.measure(0, 0)
    q.measure(1, 1)
    with q.if_test((q.clbits[1], 1)):
        q.x(2)
    with q.if_test((q.clbits[0], 1)):
        q.z(2)
    return q
