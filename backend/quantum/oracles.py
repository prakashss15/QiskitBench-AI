"""Closed-form target states and transformations, independent of circuit synthesis."""

import numpy as np

I = np.eye(2)
X = np.array([[0, 1], [1, 0]])
Y = np.array([[0, -1j], [1j, 0]])
Z = np.diag([1, -1])
H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)


def basis(n, index):
    state = np.zeros(n, dtype=complex)
    state[index] = 1
    return state


def bloch_ket(theta, phi=0):
    return np.array([np.cos(theta / 2), np.exp(1j * phi) * np.sin(theta / 2)])


def transformation(key, args, n):
    if key in ("x", "z", "hadamard"):
        return {"x": X, "z": Z, "hadamard": H}[key]
    if key == "phase":
        return np.diag([1, np.exp(1j * args[0])])
    if key in ("rx", "ry", "rz"):
        axis = {"rx": X, "ry": Y, "rz": Z}[key]
        return np.cos(args[0] / 2) * I - 1j * np.sin(args[0] / 2) * axis
    if key in ("qft", "iqft"):
        indices = np.arange(n)
        sign = 1 if key == "qft" else -1
        return np.exp(sign * 2j * np.pi * np.outer(indices, indices) / n) / np.sqrt(n)
    swap = {"cx": (1, 3), "swap": (1, 2), "mcx": (7, 15)}[key]
    perm = np.arange(n)
    perm[list(swap)] = swap[::-1]
    return np.eye(n)[:, perm]


def target_state(key, args, n):
    if key in ("bell", "ghz3", "ghz4"):
        return (basis(n, 0) + basis(n, n - 1)) / np.sqrt(2)
    if key == "dense":
        return basis(n, args[0])
    if key in ("deutsch", "constant", "balanced", "bv"):
        data = 0 if key == "constant" else args[0]
        return (basis(n, data) - basis(n, data + n // 2)) / np.sqrt(2)
    if key == "qpe":
        return basis(n, args[0] + 4)
    if key in ("bitflip", "phaseflip"):
        syndrome = [3, 1, 2][args[1]]
        return np.kron(basis(4, syndrome), bloch_ket(args[0]))
    if key == "parametric":
        a, b = args
        product = np.kron([np.cos(b / 2), -1j * np.sin(b / 2)], bloch_ket(a))
        return product[[0, 3, 2, 1]]
    if key == "variational":
        v = bloch_ket(*args)
        return v[0] * basis(4, 0) + v[1] * basis(4, 3)
    if key == "simon":
        state = np.zeros(16, dtype=complex)
        for x in range(4):
            fx = min(x, x ^ args[0])
            for y in range(4):
                state[4 * fx + y] += (-1) ** ((x & y).bit_count()) / 4
        return state
    raise KeyError(key)
