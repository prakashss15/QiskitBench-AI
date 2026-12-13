"""Public descriptions and immutable, packaged demonstration fixtures."""

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "benchmarks"
CATALOG = {t["id"]: t for t in json.loads((DATA / "tasks.json").read_text("utf-8"))}
CASES = json.loads((DATA / "test_cases.json").read_text("utf-8"))


def tasks():
    return [
        {k: v for k, v in t.items() if k not in {"reference", "test_cases"}}
        for t in CATALOG.values()
    ]


@lru_cache
def reference(task_id):
    return (DATA / CATALOG[task_id]["reference"]).read_text("utf-8").strip()


@lru_cache
def demo_code(task_id, repaired=False):
    code = reference(task_id)
    if repaired:
        return code
    # Fixed academic examples. Each mutation has an observable consequence.
    mutations = {
        "bell": ("q.cx(0, 1)", "q.x(1)"),
        "x": ("from qiskit import QuantumCircuit", ""),
        "z": (
            "from qiskit import QuantumCircuit",
            "from qiskit import QuantumCircuit, execute",
        ),
        "hadamard": ("q.h(0)", "q.x(0)"),
        "measurement": ("q.measure(0, 0)", "q.x(0)\n    q.measure(0, 0)"),
        "ghz3": ("range(1, 3)", "range(1, 2)"),
    }
    if task_id in mutations:
        code = code.replace(*mutations[task_id])
    return code.strip()
