"""Isolated Docker worker. Skipped unless Docker and qiskitbench-worker:local exist."""

import subprocess

import pytest

from quantum import evaluate, find_docker, invoke
from quantum.catalog import reference


def image_ready():
    docker = find_docker()
    if not docker:
        return False
    try:
        probe = subprocess.run(
            [docker, "image", "inspect", "qiskitbench-worker:local"],
            capture_output=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return probe.returncode == 0


pytestmark = pytest.mark.skipif(not image_ready(), reason="Docker worker image not built")


@pytest.fixture(autouse=True)
def enable_docker(monkeypatch):
    monkeypatch.setenv("QISKITBENCH_DOCKER", "1")


def test_container_reference_preflight():
    result = invoke({"action": "preflight"}, container=True, timeout=300)
    assert result == {"passed": True, "checked": 30, "failures": {}}


def test_edited_code_runs_in_container_and_is_graded():
    good = reference("bell") + "\n# edited, so not byte-identical to a trusted file"
    assert evaluate("bell", good, held_out=True)["passed"]
    wrong = good.replace("return q", "q.z(1)\n    return q")
    assert evaluate("bell", wrong)["category"] == "Incorrect quantum state"


def test_container_deadline(monkeypatch):
    monkeypatch.setenv("QISKITBENCH_TIMEOUT", "8")
    spin = (
        "from qiskit import QuantumCircuit\n"
        "def build_circuit():\n"
        "    while True:\n"
        "        pass\n"
        "    return QuantumCircuit(2)\n"
    )
    assert evaluate("bell", spin)["category"] == "Execution timeout"


def test_container_has_no_network_and_read_only_root():
    docker = find_docker()
    script = (
        "import os, socket\n"
        "assert os.getuid() == 65532\n"
        "try:\n    open('/opt/worker/x', 'w'); print('WRITABLE')\nexcept OSError: pass\n"
        "try:\n    socket.create_connection(('1.1.1.1', 80), timeout=3); print('ONLINE')\n"
        "except OSError: pass\n"
        "print('OK')\n"
    )
    out = subprocess.run(
        [docker, "run", "--rm", "-i", "--network", "none", "--read-only",
         "--user", "65532:65532", "--cap-drop=ALL", "--entrypoint", "python",
         "qiskitbench-worker:local", "-"],
        input=script.encode(), capture_output=True, timeout=120,
    ).stdout.decode()
    assert out.strip() == "OK", out
