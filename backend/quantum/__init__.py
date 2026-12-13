"""Execution gateway. Host Python runs only byte-for-byte bundled sources."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid

from .catalog import CATALOG, demo_code, reference, tasks
from .validation import validate

ROOT = Path(__file__).resolve().parents[1]
_MAX_OUTPUT = 512 * 1024
_preflight_lock = threading.Lock()
_verified = None


def find_docker():
    """Locate the Docker CLI, including Docker Desktop folders missing from a stale PATH."""
    found = shutil.which("docker")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/DockerDesktop/resources/bin/docker.exe",
        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Docker/Docker/resources/bin/docker.exe",
    ]
    return next((str(c) for c in candidates if c.is_file()), None)


class WorkerError(Exception):
    def __init__(self, category, message):
        self.category = category
        super().__init__(message)


def invoke(payload, *, container=False, timeout=45):
    name = "qiskitbench-" + uuid.uuid4().hex
    if container:
        docker = find_docker()
        if not docker or os.environ.get("QISKITBENCH_DOCKER") != "1":
            raise WorkerError(
                "Execution unavailable",
                "Enable the isolated Docker worker to run edited or generated Python.",
            )
        command = [
            docker,
            "run",
            "--rm",
            "--pull=never",
            "--name",
            name,
            "-i",
            "--network",
            "none",
            "--read-only",
            "--user",
            "65532:65532",
            "--cap-drop=ALL",
            "--security-opt",
            "no-new-privileges",
            "--memory",
            "768m",
            "--memory-swap",
            "768m",
            "--cpus",
            "1",
            "--pids-limit",
            "64",
            "--tmpfs",
            "/tmp:rw,nosuid,noexec,size=24m",
            "qiskitbench-worker:local",
        ]
    else:
        command = [sys.executable, "-B", "-m", "quantum.worker"]
    # Never transmit the host environment to an execution container. Bundled
    # reference workers also receive only their interpreter/runtime variables.
    env = (
        None
        if container
        else {
            k: os.environ[k]
            for k in (
                "SystemRoot",
                "WINDIR",
                "PATH",
                "TEMP",
                "TMP",
                "TMPDIR",
                "LD_LIBRARY_PATH",
            )
            if k in os.environ
        }
    )
    if env is not None:
        # Temp HOME so library caches never create a literal "~" folder in backend/.
        home = tempfile.gettempdir()
        env.update(
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="1",
            PYTHONUTF8="1",
            HOME=home,
            USERPROFILE=home,
        )
    try:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        raise WorkerError(
            "Execution unavailable", "Worker process could not start."
        ) from exc
    output = bytearray()

    def collect():
        while block := process.stdout.read(8192):
            output.extend(block)
            if len(output) > _MAX_OUTPUT:
                process.kill()
                break

    def send_input():
        try:
            process.stdin.write(json.dumps(payload).encode("utf-8"))
            process.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            pass

    reader = threading.Thread(target=collect, daemon=True)
    writer = threading.Thread(target=send_input, daemon=True)
    reader.start()
    writer.start()
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        process.wait()
        raise WorkerError(
            "Execution timeout", f"Execution exceeded {timeout} seconds."
        ) from exc
    finally:
        writer.join(timeout=2)
        reader.join(timeout=2)
        process.stdout.close()
        if container and process.returncode:
            try:
                subprocess.run(
                    [docker, "rm", "-f", name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
    if len(output) > _MAX_OUTPUT or process.returncode == 137:
        raise WorkerError(
            "Resource limit violation", "Worker exceeded its memory or output limit."
        )
    if process.returncode:
        raise WorkerError("Execution unavailable", _diagnose(container))
    try:
        return json.loads(output)
    except (ValueError, UnicodeError) as exc:
        raise WorkerError(
            "Unclassified failure", "Worker returned invalid output."
        ) from exc


def _diagnose(container):
    """Explain a worker that exited without results, in terms a user can act on."""
    if not container:
        return "Trusted worker exited without results."
    docker = find_docker()
    try:
        daemon = subprocess.run([docker, "info"], capture_output=True, timeout=15)
        if daemon.returncode:
            return "Docker Desktop is not running. Start Docker Desktop and retry."
        image = subprocess.run(
            [docker, "image", "inspect", "qiskitbench-worker:local"],
            capture_output=True,
            timeout=15,
        )
        if image.returncode:
            return (
                "Worker image qiskitbench-worker:local is missing. "
                "Run: docker compose --profile worker build worker"
            )
    except (OSError, subprocess.TimeoutExpired):
        return "Docker did not respond. Restart Docker Desktop and retry."
    return "Worker container exited without results."


def evaluate(task_id, code, shots=1024, seed=42, held_out=False, noise=False):
    check = validate(task_id, code)
    empty = dict(
        check, passed=False, executed=False, execution_time=0, tests=[], simulation={}
    )
    if not check["passed"]:
        return empty
    if not 1 <= shots <= 16384 or not 0 <= seed <= 2**32 - 1:
        return dict(
            empty,
            category="Resource limit violation",
            error="Shots or seed outside supported range.",
        )
    trusted = code.strip() in (reference(task_id), demo_code(task_id))
    try:
        return invoke(
            dict(
                task_id=task_id,
                code=code,
                shots=shots,
                seed=seed,
                held_out=held_out,
                noise=noise,
            ),
            container=not trusted,
            timeout=int(os.getenv("QISKITBENCH_TIMEOUT", "45")),
        )
    except WorkerError as exc:
        return dict(empty, category=exc.category, error=str(exc))


def preflight():
    global _verified
    with _preflight_lock:
        if _verified:
            return _verified
        try:
            result = invoke({"action": "preflight"}, timeout=180)
        except WorkerError as exc:
            return dict(passed=False, checked=0, failures={"worker": str(exc)})
        if result["passed"]:
            _verified = result
        return result
