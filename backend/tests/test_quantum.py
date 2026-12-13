"""Dataset, simulator, validator and offline trust boundary regression checks."""

from collections import Counter

import pytest

from quantum import demo_code, evaluate, preflight, tasks, validate
from quantum.catalog import CASES, CATALOG, reference
from quantum.worker import evaluate_local


def test_dataset_contract():
    catalog = tasks()
    assert len(catalog) == len({t["id"] for t in catalog}) == 30
    assert Counter(t["difficulty"] for t in catalog) == {
        "Easy": 10,
        "Medium": 10,
        "Hard": 10,
    }
    for t in catalog:
        assert (
            set(
                (
                    "concept",
                    "category",
                    "parameters",
                    "qubits",
                    "signature",
                    "description",
                    "expected",
                    "tolerance",
                    "public_tests",
                    "measurement_outcomes",
                )
            )
            <= t.keys()
        )
        assert "reference" not in t and "test_cases" not in t
        assert set(CASES[t["id"]]) == {"public", "held_out"}
        assert t["qubits"] <= 8
        assert validate(t["id"], reference(t["id"]))["passed"]


def test_reference_preflight_in_separate_worker():
    assert preflight() == {"passed": True, "checked": 30, "failures": {}}


@pytest.mark.parametrize(
    "key,category",
    [
        ("x", "Missing import"),
        ("z", "Unsupported or deprecated Qiskit API"),
        ("hadamard", "Incorrect gate sequence or quantum operation"),
        ("bell", "Incorrect quantum state"),
        ("ghz3", "Incorrect quantum state"),
        ("measurement", "Incorrect measurement"),
    ],
)
def test_bundled_errors(key, category):
    result = evaluate_local(key, demo_code(key), 128, 42, False, False)
    assert not result["passed"]
    assert result["category"] == category


def test_bell_coherence_is_required():
    # Phi-minus has exactly the same computational measurement probabilities.
    wrong = reference("bell").replace("return q", "q.z(1)\n    return q")
    result = evaluate_local("bell", wrong, 1024, 8, False, False)
    assert set(result["simulation"]["counts"]) == {"00", "11"}
    assert result["category"] == "Incorrect quantum state"


def test_qft_wire_order_is_semantic():
    wrong = reference("qft").replace("q.swap(0, 2)", "")
    result = evaluate_local("qft", wrong, 128, 1, False, False)
    assert not result["passed"]


def test_control_order_label_requires_matching_reversed_matrix():
    wrong = reference("cx").replace("cx(0, 1)", "cx(1, 0)")
    result = evaluate_local("cx", wrong, 128, 1, False, False)
    assert "Qubit ordering error" in result["labels"]


def test_teleportation_detects_absent_conditional_phase():
    wrong = reference("teleport").replace("q.z(2)", "q.id(2)")
    result = evaluate_local("teleport", wrong, 128, 42, True, False)
    assert result["category"] == "Incorrect quantum state"
    assert any(t["passed"] for t in result["tests"])
    assert any(not t["passed"] for t in result["tests"])


def test_private_angle_rejects_public_only_program():
    wrong = reference("ry").replace(
        "q.ry(angle, 0)", "if angle == 0.5 or angle == -1.2:\n        q.ry(angle, 0)"
    )
    assert evaluate_local("ry", wrong, 32, 42, False, False)["passed"]
    assert not evaluate_local("ry", wrong, 32, 42, True, False)["passed"]


def test_execution_fails_closed_for_edited_python(monkeypatch):
    monkeypatch.delenv("QISKITBENCH_DOCKER", raising=False)
    amended = reference("bell") + "\n# Edited in the playground"
    assert evaluate("bell", amended)["category"] == "Execution unavailable"


def test_seeded_demo_shots_and_ideal_probabilities():
    ideal = evaluate("bell", demo_code("bell", True), shots=256, seed=8)
    assert ideal["passed"] and ideal["executed"]
    sim = ideal["simulation"]
    assert sum(sim["counts"].values()) == 256
    assert sim["probabilities"] == pytest.approx({"00": 0.5, "11": 0.5})
    assert sim["depth"] == 2 and sim["size"] == 2 and sim["qubits"] == 2
    assert sim["diagram"] and sim["simulation_time"] > 0


def test_noisy_display_keeps_correctness_ideal():
    ideal = evaluate_local("x", reference("x"), 4096, 5, False, True)
    assert ideal["passed"] and ideal["simulation"]["counts"]["0"] > 0


@pytest.mark.parametrize(
    "mutate,category",
    [
        (lambda c: c + "\n(", "Python syntax error"),
        (
            lambda c: c.replace("build_circuit()", "build_circuit(s)"),
            "Incorrect function signature",
        ),
        (
            lambda c: c.replace("return q", "open('hello')\n    return q"),
            "Invalid or unsafe generated code",
        ),
        (lambda c: c + "\nimport socket", "Invalid or unsafe generated code"),
        (lambda c: c + "\n" + " " * 33000, "Resource limit violation"),
    ],
)
def test_validation_failures(mutate, category):
    assert validate("bell", mutate(reference("bell")))["category"] == category
