from pathlib import Path
from importlib.metadata import version
from dotenv import load_dotenv
import os
import platform

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
PROMPT_VERSION = "circuit-v2"
VERSIONS = {
    name: version(name)
    for name in (
        "qiskit",
        "qiskit-aer",
        "numpy",
        "scipy",
        "fastapi",
        "sqlalchemy",
        "pydantic",
        "httpx",
        "pandas",
        "matplotlib",
    )
}
VERSIONS["python"] = platform.python_version()


def ollama_models():
    """Names of models installed in the local Ollama server; [] if it is not running."""
    import httpx

    base = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434/v1").rstrip("/")
    base = base[: -len("/v1")] if base.endswith("/v1") else base
    try:
        tags = httpx.get(base + "/api/tags", timeout=1.5).json()
        return sorted(m["name"] for m in tags.get("models", []))
    except Exception:
        return []


def providers():
    installed = ollama_models()
    rows = [
        {
            "name": name,
            "model": "demo-v1"
            if name == "mock"
            else os.getenv(name.upper() + "_MODEL", ""),
            "configured": name in ("mock", "ollama")
            or bool(
                os.getenv(
                    name.upper() + ("_ENDPOINT" if name == "compatible" else "_API_KEY")
                )
            ),
        }
        for name in ("mock", "openai", "gemini", "ollama", "compatible")
    ]
    for row in rows:
        listed = installed if row["name"] == "ollama" else []
        configured = [row["model"]] if row["model"] else []
        row["models"] = sorted(set(listed + configured))
        if row["name"] == "ollama" and not row["model"] and installed:
            row["model"] = installed[0]
    return rows
