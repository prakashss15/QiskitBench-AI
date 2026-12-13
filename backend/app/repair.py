import json
from quantum import evaluate, validate
from .providers import generate, prompt_for, ProviderError


def generation(task, cfg):
    result = generate(task, cfg, prompt_for(task, cfg))
    result["validation"] = validate(task["id"], result["code"])
    return result


def assess(task, cfg, code, hidden=False):
    result = evaluate(
        task["id"],
        code,
        shots=cfg.shots,
        seed=cfg.seed,
        held_out=hidden,
        noise=cfg.noise,
    )
    if result.get("category") == "Execution unavailable":
        raise WorkerUnavailable(result["error"])
    return result


class WorkerUnavailable(RuntimeError):
    """Infrastructure failures cannot be scored as program failures."""


def repair(task, cfg, original, initial, stop=lambda: False):
    code = original
    result = initial
    attempts = [dict(code=code, result=result, latency=0)]
    provider_error = None
    for _ in range(cfg.max_repairs):
        if cfg.mode == "A" or result["passed"] or stop():
            break
        semantic = bool(result.get("tests")) and not result.get("runtime_error")
        feedback = (
            "Execution completed."
            if semantic
            else result.get("error") or result.get("category")
        )
        if cfg.mode == "C":
            feedback = json.dumps(
                {
                    "observed": result.get("error"),
                    "public_tests": result.get("tests", []),
                }
            )
        prompt = "\n".join(
            [
                prompt_for(task, cfg),
                "Correct the previous submission. Preserve passing behavior.",
                code,
                "Diagnostic feedback:",
                str(feedback),
            ]
        )
        try:
            update = generate(task, cfg, prompt, repair=True)
        except ProviderError as exc:
            provider_error = str(exc)
            break
        code = update["code"]
        result = assess(task, cfg, code)
        attempts.append(dict(**update, result=result))
    return dict(attempts=attempts, error=provider_error)
