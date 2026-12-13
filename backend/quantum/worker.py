"""Worker entry point. Never import this module into the web application's execution path."""

import json
import sys
import time
from collections import Counter

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError

from .catalog import CASES, CATALOG, reference
from .oracles import bloch_ket, target_state, transformation
from .validation import IMPORTABLE, validate


def run_aer(circuit, shots, seed, noise=False):
    model = None
    if noise:
        model = NoiseModel()
        model.add_all_qubit_readout_error(ReadoutError([[0.98, 0.02], [0.02, 0.98]]))
    aer = AerSimulator(max_parallel_threads=1, noise_model=model)
    job = transpile(circuit, aer, optimization_level=0, seed_transpiler=seed)
    result = aer.run(job, shots=shots, seed_simulator=seed).result()
    if not result.success:
        raise RuntimeError(str(result.status))
    return result


def shot_counts(circuit, shots, seed, noise=False):
    measured = circuit.copy()
    measured.measure_all()
    result = run_aer(measured, shots, seed, noise)
    # measure_all appends a new register, printed on the left by Qiskit.
    grouped = Counter()
    for bit_string, count in result.get_counts().items():
        grouped[bit_string.split(" ")[0]] += count
    return dict(sorted(grouped.items()))


def exact_state(circuit, seed):
    saved = circuit.copy()
    saved.save_statevector()
    return np.asarray(run_aer(saved, 1, seed).get_statevector())


def result_template(task_id, code):
    validation = validate(task_id, code)
    return dict(
        validation,
        passed=False,
        executed=False,
        tests=[],
        simulation={},
        execution_time=0,
    )


class CircuitFailure(Exception):
    def __init__(self, category, message):
        self.category = category
        super().__init__(message)


def check_resources(circuit):
    if not isinstance(circuit, QuantumCircuit):
        raise CircuitFailure(
            "Incorrect function signature", "build_circuit must return QuantumCircuit."
        )
    if circuit.num_qubits > 8 or circuit.num_clbits > 16:
        raise CircuitFailure(
            "Resource limit violation", "Circuit exceeds the 8-qubit or 16-bit limit."
        )

    def op_count(block):
        return len(block.data) + sum(
            op_count(nested)
            for op in block.data
            for nested in getattr(op.operation, "blocks", ())
        )

    if op_count(circuit) > 512:
        raise CircuitFailure(
            "Resource limit violation", "Circuit exceeds 512 operations."
        )


def evaluate_local(task_id, code, shots, seed, held_out, noise, preview=True):
    start = time.perf_counter()
    out = result_template(task_id, code)
    if out["error"]:
        return out
    task = CATALOG[task_id]
    dim = 2 ** task["qubits"]
    kind = task["kind"]
    tol = task["tolerance"]
    sample = None

    def record(name, ok, expected, actual, category):
        out["tests"].append(
            dict(name=name, passed=bool(ok), expected=expected, actual=actual)
        )
        if not ok and not out["category"]:
            out.update(
                category=category,
                error=f"{name}: expected {expected}; observed {actual}.",
            )

    try:
        ns = {}
        exec(compile(code, "<candidate>", "exec"), ns)
        for case_no, args in enumerate(
            CASES[task_id]["held_out" if held_out else "public"]
        ):
            label = f"Case {case_no + 1}"
            q = ns["build_circuit"](*args)
            check_resources(q)
            out["executed"] = True
            record(
                f"{label} qubit count",
                q.num_qubits == task["qubits"],
                task["qubits"],
                q.num_qubits,
                "Incorrect qubit count",
            )
            record(
                f"{label} classical width",
                q.num_clbits == task["classical_bits"],
                task["classical_bits"],
                q.num_clbits,
                "Incorrect classical register usage",
            )
            if q.num_qubits != task["qubits"] or q.num_clbits != task["classical_bits"]:
                continue
            state = None
            counts = None
            if kind in ("state", "unitary", "grover"):
                if "measure" in q.count_ops():
                    raise CircuitFailure(
                        "Incorrect measurement",
                        "This task requires an unmeasured output.",
                    )
            if kind == "unitary":
                matrix = Operator(q).data
                target = transformation(task_id, args, dim)
                if held_out:
                    rng = np.random.default_rng(731)
                    probe = rng.normal(size=dim) + 1j * rng.normal(size=dim)
                    probe /= np.linalg.norm(probe)
                    fidelity = abs(np.vdot(target @ probe, matrix @ probe)) ** 2
                    name = "superposition probe fidelity"
                else:
                    fidelity = abs(np.vdot(target, matrix) / dim) ** 2
                    name = "process fidelity"
                record(
                    f"{label} {name}",
                    abs(1 - fidelity) < tol,
                    1,
                    float(fidelity),
                    "Incorrect gate sequence or quantum operation",
                )
                if abs(1 - fidelity) >= tol and q.num_qubits > 1:
                    perm = [
                        int(format(j, f"0{q.num_qubits}b")[::-1], 2) for j in range(dim)
                    ]
                    reversed_fidelity = (
                        abs(np.vdot(target[np.ix_(perm, perm)], matrix) / dim) ** 2
                    )
                    if abs(1 - reversed_fidelity) < tol:
                        out["labels"] = [
                            "Incorrect gate sequence or quantum operation",
                            "Qubit ordering error",
                        ]
                        out["diagnostic_explanation"] = (
                            "The transformation matches the target after reversing all wire labels."
                        )
            elif kind == "counts":
                if q.count_ops().get("measure", 0) < 1:
                    raise CircuitFailure(
                        "Incorrect measurement", "Circuit must measure q0 into c0."
                    )
                counts = run_aer(q, shots, seed).get_counts()
                # The target is deterministic; exact sampling has zero variance.
                freq = counts.get(str(args[0]), 0) / shots
                record(
                    f"{label} readout",
                    freq == 1,
                    str(args[0]),
                    dict(counts),
                    "Incorrect measurement",
                )
            elif kind == "receiver":
                saved = q.copy()
                saved.save_density_matrix([2], conditional=True)
                # Condition separately on both classical Bell bits. More shots are
                # used for this test even when the requested display has one shot.
                branches = run_aer(saved, max(256, shots), seed).data()[
                    "density_matrix"
                ]
                target = bloch_ket(*args)
                record(
                    f"{label} Bell branches",
                    len(branches) == 4,
                    4,
                    len(branches),
                    "Incorrect classical register usage",
                )
                for branch, rho in branches.items():
                    fidelity = np.vdot(target, np.asarray(rho) @ target).real
                    record(
                        f"{label} receiver fidelity {branch}",
                        abs(1 - fidelity) < tol,
                        1,
                        float(fidelity),
                        "Incorrect quantum state",
                    )
            else:
                state = exact_state(q, seed)
                probabilities = np.abs(state) ** 2
                record(
                    f"{label} normalization",
                    abs(sum(probabilities) - 1) < tol,
                    1,
                    float(sum(probabilities)),
                    "Incorrect quantum state",
                )
                if kind == "grover":
                    target = np.zeros(dim) if dim == 4 else np.full(dim, 1 / 128)
                    target[args[0]] = 1 if dim == 4 else 121 / 128
                    distance = float(np.sum(abs(probabilities - target)) / 2)
                    record(
                        f"{label} total variation distance",
                        distance < tol,
                        0,
                        distance,
                        "Incorrect probability distribution",
                    )
                else:
                    target = target_state(task_id, args, dim)
                    fidelity = float(abs(np.vdot(target, state)) ** 2)
                    record(
                        f"{label} state fidelity",
                        abs(1 - fidelity) < tol,
                        1,
                        fidelity,
                        "Incorrect algorithm logic"
                        if task_id
                        in {"bv", "constant", "balanced", "simon", "qpe", "deutsch"}
                        else "Incorrect quantum state",
                    )
                    if held_out:
                        # A diagonal probability check in a complementary basis
                        # supplies an independently interpretable observable.
                        rotation = np.array([[1.0]])
                        for _ in range(task["qubits"]):
                            rotation = np.kron(
                                rotation, np.array([[1, 1], [1, -1]]) / np.sqrt(2)
                            )
                        tv = float(
                            sum(
                                abs(
                                    abs(rotation @ target) ** 2
                                    - abs(rotation @ state) ** 2
                                )
                            )
                            / 2
                        )
                        record(
                            f"{label} X-basis distance",
                            tv < tol,
                            0,
                            tv,
                            "Incorrect probability distribution",
                        )
            if preview and sample is None:
                sample = (q, state, counts)
        if sample:
            q, state, counts = sample
            t0 = time.perf_counter()
            if state is None and kind == "unitary":
                state = exact_state(q, seed)
            if kind == "counts":
                if noise:
                    counts = run_aer(q, shots, seed, True).get_counts()
            else:
                counts = shot_counts(q, shots, seed, noise)
            probabilities = (
                {
                    format(i, f"0{q.num_qubits}b"): float(p)
                    for i, p in enumerate(np.abs(state) ** 2)
                    if p > 1e-14
                }
                if state is not None
                else {k: v / shots for k, v in counts.items()}
            )
            sphere = None
            if state is not None and len(state) == 2:
                a, b = state
                sphere = [
                    float(2 * (a.conjugate() * b).real),
                    float(2 * (a.conjugate() * b).imag),
                    float(abs(a) ** 2 - abs(b) ** 2),
                ]
            out["simulation"] = dict(
                qubits=q.num_qubits,
                classical_bits=q.num_clbits,
                depth=q.depth(),
                size=q.size(),
                gate_counts=dict(q.count_ops()),
                counts=counts,
                probabilities=probabilities,
                statevector=[[float(x.real), float(x.imag)] for x in state]
                if state is not None
                else None,
                bloch=sphere,
                diagram=str(q.draw(output="text", fold=100))[:16000],
                simulation_time=time.perf_counter() - t0,
                shots=shots,
                seed=seed,
                noise="2% readout" if noise else "ideal",
            )
        out["passed"] = bool(out["tests"]) and all(t["passed"] for t in out["tests"])
    except CircuitFailure as exc:
        out.update(category=exc.category, error=str(exc))
    except NameError as exc:
        category = (
            "Missing import"
            if exc.name in IMPORTABLE
            else "Runtime exception"
        )
        out.update(
            category=category, runtime_error=True, executed=False, error=str(exc)[:400]
        )
    except Exception as exc:
        out.update(
            category="Runtime exception",
            runtime_error=True,
            executed=False,
            error=f"{type(exc).__name__}: {str(exc)[:400]}",
        )
    out["execution_time"] = time.perf_counter() - start
    return out


def main():
    payload = json.load(sys.stdin)
    if payload.get("action") == "preflight":
        failures = {}
        for key in CATALOG:
            for hidden in (False, True):
                result = evaluate_local(
                    key, reference(key), 256, 42, hidden, False, preview=False
                )
                if not result["passed"]:
                    failures[f"{key}/{'held_out' if hidden else 'public'}"] = result[
                        "error"
                    ]
        result = dict(passed=not failures, checked=len(CATALOG), failures=failures)
    else:
        result = evaluate_local(**payload)
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
