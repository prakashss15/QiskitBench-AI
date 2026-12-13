"""Static validator: accepts idiomatic Qiskit, rejects unsafe or removed APIs."""

import pytest

from quantum import tasks, validate
from quantum.catalog import reference
from quantum.worker import evaluate_local

HEADER = "from qiskit import QuantumCircuit\n"


def body(lines, params=""):
    inner = "\n".join("    " + line for line in lines)
    return f"{HEADER}def build_circuit({params}):\n{inner}\n"


def test_every_reference_passes_validation():
    for t in tasks():
        assert validate(t["id"], reference(t["id"]))["passed"], t["id"]


def test_idiomatic_llm_style_code_is_accepted_and_correct():
    code = (
        "import numpy as np\n"
        "from qiskit import QuantumCircuit, QuantumRegister\n\n"
        "def build_circuit():\n"
        '    """Three-qubit GHZ."""\n'
        "    qr = QuantumRegister(3, 'q')\n"
        "    qc = QuantumCircuit(qr)\n"
        "    qc.h(qr[0])\n"
        "    for i in range(1, qc.num_qubits):\n"
        "        qc.cx(0, i)\n"
        "    qc.global_phase = 0 * np.pi\n"
        "    return qc\n"
    )
    assert validate("ghz3", code)["passed"]
    assert evaluate_local("ghz3", code, 128, 42, True, False)["passed"]


def test_helper_functions_and_comprehensions_are_accepted():
    code = (
        HEADER
        + "def oracle(qc, marked):\n"
        "    bits = format(marked, '02b')[::-1]\n"
        "    flips = [i for i, b in enumerate(bits) if b == '0']\n"
        "    for i in flips:\n"
        "        qc.x(i)\n"
        "    qc.cz(0, 1)\n"
        "    for i in flips:\n"
        "        qc.x(i)\n\n"
        "def build_circuit(marked):\n"
        "    qc = QuantumCircuit(2)\n"
        "    qc.h([0, 1])\n"
        "    oracle(qc, marked)\n"
        "    qc.h([0, 1])\n"
        "    qc.z([0, 1])\n"
        "    qc.cz(0, 1)\n"
        "    qc.h([0, 1])\n"
        "    return qc\n"
    )
    assert validate("grover2", code)["passed"]
    assert evaluate_local("grover2", code, 128, 42, True, False)["passed"]


@pytest.mark.parametrize(
    "task,code,category",
    [
        ("x", "def build_circuit(:\n    pass", "Python syntax error"),
        ("x", "", "Python syntax error"),
        ("x", "import os\n" + body(["return QuantumCircuit(1)"]), "Invalid or unsafe generated code"),
        ("x", "import subprocess\n" + body(["return QuantumCircuit(1)"]), "Invalid or unsafe generated code"),
        ("x", body(["eval('1')", "return QuantumCircuit(1)"]), "Invalid or unsafe generated code"),
        ("x", body(["open('f')", "return QuantumCircuit(1)"]), "Invalid or unsafe generated code"),
        ("x", body(["q = QuantumCircuit(1)", "q.__class__", "return q"]), "Invalid or unsafe generated code"),
        ("x", body(["f = lambda: 1", "return QuantumCircuit(1)"]), "Invalid or unsafe generated code"),
        ("x", HEADER + "Q = QuantumCircuit(1)\ndef build_circuit():\n    return Q\n", "Invalid or unsafe generated code"),
        ("x", HEADER + "N = 10**100\n" + body(["return QuantumCircuit(1)"])[len(HEADER):], "Resource limit violation"),
        ("x", "from qiskit import QuantumCircuit, execute\n" + body(["return QuantumCircuit(1)"])[len(HEADER):], "Unsupported or deprecated Qiskit API"),
        ("x", "from qiskit import QuantumCircuit, Aer\n" + body(["return QuantumCircuit(1)"])[len(HEADER):], "Unsupported or deprecated Qiskit API"),
        ("cx", body(["q = QuantumCircuit(2)", "q.cnot(0, 1)", "return q"]), "Unsupported or deprecated Qiskit API"),
        ("x", body(["q = QuantumCircuit(1)", "q.u3(1, 2, 3, 0)", "return q"]), "Unsupported or deprecated Qiskit API"),
        ("x", body(["q = QuantumCircuit(1)", "q.rx(np.pi, 0)", "return q"]), "Missing import"),
        ("x", body(["q = QuantumCircuit(1)", "q.rx(pi, 0)", "return q"]), "Missing import"),
        ("x", "def build_circuit():\n    return QuantumCircuit(1)\n", "Missing import"),
        ("x", body(["return QuantumCircuit(1)"], "n"), "Incorrect function signature"),
        ("x", HEADER + "def make():\n    return QuantumCircuit(1)\n", "Incorrect function signature"),
    ],
)
def test_rejections_are_categorised(task, code, category):
    result = validate(task, code)
    assert not result["passed"]
    assert result["category"] == category, result["error"]


def test_c_if_is_reported_as_removed_api():
    code = reference("teleport").replace(
        "with q.if_test((q.clbits[1], 1)):\n        q.x(2)",
        "q.x(2).c_if(q.clbits[1], 1)",
    )
    result = validate("teleport", code)
    assert result["category"] == "Unsupported or deprecated Qiskit API"
    assert not result["api_compatible"] and result["syntax_valid"]


def test_validation_flags_are_progressive():
    result = validate("x", body(["return QuantumCircuit(1)"], "n"))
    assert result["syntax_valid"] and result["import_valid"]
    assert result["api_compatible"] and not result["signature_valid"]


def test_hallucinated_qiskit_names_get_actionable_feedback():
    code = "from qiskit import QuantumCircuit\nfrom qiskit.circuit.library import RZ\n" + body(
        ["q = QuantumCircuit(1)", "q.rz(angle, 0)", "return q"], "angle"
    )[len(HEADER):]
    result = validate("rz", code)
    assert result["category"] == "Unsupported or deprecated Qiskit API"
    assert "does not exist" in result["error"] and "RZGate" in result["error"]


def test_real_but_disallowed_qiskit_name_is_explained():
    code = "from qiskit import QuantumCircuit, transpile\n" + body(["return QuantumCircuit(1)"])[len(HEADER):]
    assert "exists but is outside" in validate("x", code)["error"]
