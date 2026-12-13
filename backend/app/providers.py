import json
import os
import re
import time
import httpx
from quantum import demo_code
from .config import VERSIONS


class ProviderError(Exception):
    pass


# Errors that retrying cannot fix: the account has no credit or quota.
BILLING_CODES = {"insufficient_quota", "credit_balance_exhausted", "billing_hard_limit_reached"}


def provider_reason(res):
    """Short, secret-free reason from an OpenAI-style error body, e.g. 'insufficient_quota: ...'."""
    try:
        err = res.json().get("error") or {}
    except ValueError:
        return ""
    if isinstance(err, list):  # Gemini sometimes wraps errors in a list
        err = err[0].get("error", {}) if err else {}
    if not isinstance(err, dict):
        return ""
    code = err.get("code") or err.get("type") or err.get("status") or ""
    message = " ".join(str(err.get("message", "")).split())[:160]
    return ": ".join(str(x) for x in (code, message) if x)


def extract(raw):
    match = re.search(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", raw, re.S | re.I)
    return (match[1] if match else raw).strip()


def prompt_for(task, settings):
    """Standardised generation prompt. Never includes references or hidden tests."""
    lines = [
        "You are a quantum computing programmer. Generate valid Python code using "
        f"the installed Qiskit version ({VERSIONS['qiskit']}). Implement the requested "
        f"quantum algorithm. Return only Python code containing the required function "
        f"{task['signature']}. The function must return a QuantumCircuit. Do not perform "
        "file operations, network requests or unrelated operations.",
        "",
        "Task: " + task["title"],
        task["description"],
        "Expected behaviour: " + str(task["expected"]),
    ]
    if settings.strategy == "structured":
        lines.extend(
            [
                "",
                "Constraints:",
                f"- Use exactly {task['qubits']} qubits and {task['classical_bits']} classical bits.",
                "- Qubit 0 is the least significant bit (Qiskit little-endian ordering).",
                "- Allowed imports: QuantumCircuit, QuantumRegister, ClassicalRegister from qiskit; "
                "gate classes from qiskit.circuit.library; math; numpy.",
                "- Use current QuantumCircuit methods (h, x, cx, cp, mcx, swap, measure, if_test, ...). "
                "Do not use removed APIs such as execute, Aer from qiskit, c_if, cnot or u3.",
                "- Do not simulate, transpile or print. The evaluator runs the circuit on Qiskit Aer.",
                "- Do not add measurements unless the task asks for them.",
            ]
        )
    if settings.custom_prompt:
        lines.extend(["", settings.custom_prompt])
    return "\n".join(lines)


def generate(task, cfg, prompt, repair=False):
    start = time.perf_counter()
    name = cfg.provider
    usage = {}
    if name == "mock":
        raw = demo_code(task["id"], repaired=repair)
    else:
        defaults = {
            "openai": "https://api.openai.com/v1",
            "ollama": "http://localhost:11434/v1",
            "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
        }
        endpoint = os.getenv(name.upper() + "_ENDPOINT") or defaults.get(name)
        key = os.getenv(name.upper() + "_API_KEY", "")
        if not endpoint or (name in ("openai", "gemini") and not key):
            raise ProviderError(f"Configure the {name} provider in backend/.env.")
        headers = {"Authorization": "Bearer " + key} if key else {}
        payload = {
            "model": cfg.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": cfg.temperature,
            "max_tokens": cfg.max_tokens,
        }
        if name == "openai":
            payload["max_completion_tokens"] = payload.pop("max_tokens")
        if name in ("openai", "ollama", "compatible"):
            payload["seed"] = cfg.seed
        for retry in range(cfg.retries + 1):
            try:
                res = httpx.post(
                    endpoint.rstrip("/") + "/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=cfg.request_timeout,
                )
                reason = provider_reason(res)
                billing = reason.split(":")[0] in BILLING_CODES
                if (res.status_code == 429 and not billing) or res.status_code >= 500:
                    if retry < cfg.retries:
                        delay = res.headers.get("Retry-After", "")
                        time.sleep(
                            min(30, float(delay) if delay.isdecimal() else 2**retry)
                        )
                        continue
                if not res.is_success:
                    detail = f" ({reason})" if reason else ""
                    raise ProviderError(f"{name} returned HTTP {res.status_code}{detail}.")
                data = res.json()
                raw = data["choices"][0]["message"]["content"]
                if not isinstance(raw, str) or not raw.strip():
                    raise ValueError()
                for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    value = (data.get("usage") or {}).get(field)
                    if isinstance(value, int):
                        usage[field] = value
                if key and key in raw:
                    raw = raw.replace(key, "[redacted]")
                break
            except httpx.RequestError:
                if retry == cfg.retries:
                    raise ProviderError(
                        f"{name} connection failed or timed out."
                    ) from None
                time.sleep(2**retry)
            except (ValueError, KeyError, IndexError, TypeError):
                raise ProviderError(f"{name} returned an invalid completion.") from None
    price = json.loads(os.getenv("QISKITBENCH_PRICES", "{}")).get(
        name + "/" + cfg.model
    )
    cost = None
    if price and {"prompt_tokens", "completion_tokens"} <= usage.keys():
        cost = (
            usage["prompt_tokens"] * price["input"]
            + usage["completion_tokens"] * price["output"]
        ) / 1e6
    return dict(
        raw=raw,
        code=extract(raw),
        latency=time.perf_counter() - start,
        tokens=usage,
        cost=cost,
        prompt=prompt,
        demo=name == "mock",
    )
