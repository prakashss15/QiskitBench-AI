from collections import Counter, defaultdict
from math import comb, sqrt
from statistics import mean


def rate(values):
    return round(100 * mean(values), 3) if values else None


def average(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return round(mean(values), 5) if values else None


def wilson(successes, n):
    if not n:
        return None
    p = successes / n
    z = 1.96
    center = p + z * z / (2 * n)
    delta = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * (center + s * delta) / (1 + z * z / n), 2) for s in (-1, 1)]


def pass_at_k(groups, k):
    """Unbiased Pass@k estimator (Chen et al., 2021), averaged over task/model groups.

    For a group with n independent samples of which c are correct,
    pass@k = 1 - C(n - c, k) / C(n, k). Returns None unless every group has
    at least k independent samples, so the estimate is never extrapolated.
    """
    if not groups or any(len(samples) < k for samples in groups):
        return None
    values = []
    for samples in groups:
        n, c = len(samples), sum(samples)
        values.append(1.0 if n - c < k else 1 - comb(n - c, k) / comb(n, k))
    return round(100 * mean(values), 3)


def metrics(rows):
    unique = {r["generation_id"]: r for r in rows}
    programs = [r for r in unique.values() if r.get("generation")]
    arms = [r for r in rows if r.get("generation")]
    first = [
        bool(r["initial_held"]["passed"] and r["initial"]["passed"]) for r in programs
    ]
    finals = [bool(r["final_held"]["passed"] and r["final"]["passed"]) for r in arms]
    repaired = [
        f
        for r, f in zip(arms, finals)
        if not (r["initial_held"]["passed"] and r["initial"]["passed"])
    ]
    attempts = [a for r in arms for a in r["attempts"][1:]]
    generations = [r["generation"] for r in programs]
    calls = generations + attempts
    sims = [(r["final"].get("simulation") or {}) for r in arms]
    tested = [r["final_held"]["passed"] for r in arms]
    initial_rate, final_rate = rate(first), rate(finals)
    per_task = defaultdict(list)
    for r, passed in zip(programs, first):
        per_task[(r["task_id"], r["provider"], r["model"])].append(passed)
    pass_at_1 = rate([mean(samples) for samples in per_task.values()])
    return dict(
        generated=len(programs),
        provider_errors=sum(not r.get("generation") for r in unique.values())
        + sum(bool(r.get("error")) for r in arms),
        initial_rate=initial_rate,
        final_rate=final_rate,
        pass_at_1=pass_at_1,
        pass_at_k={
            str(k): pass_at_k(list(per_task.values()), k)
            for k in (1, 3, 5)
            if pass_at_k(list(per_task.values()), k) is not None
        },
        initial_ci95=wilson(sum(first), len(first))
        if len(first) > 1 and all(r["provider"] != "mock" for r in programs)
        else None,
        repair_rate=rate(repaired),
        improvement_pp=round(final_rate - initial_rate, 3)
        if finals and first
        else None,
        syntax_rate=rate(
            [bool(g["validation"].get("syntax_valid")) for g in generations]
        ),
        execution_rate=rate(
            [
                bool(r["initial"].get("executed"))
                and not r["initial"].get("runtime_error")
                for r in programs
            ]
        ),
        functional_rate=rate([r["final"]["passed"] for r in arms]),
        held_out_rate=rate(tested),
        avg_repairs=average([len(r["attempts"]) - 1 for r in arms]),
        generation_latency=average([g["latency"] for g in generations]),
        execution_latency=average([r["final"].get("execution_time") for r in arms]),
        repair_latency=average([a["latency"] for a in attempts]),
        avg_depth=average([s.get("depth") for s in sims]),
        avg_gates=average([s.get("size") for s in sims]),
        tokens=sum(
            c["tokens"]["total_tokens"]
            for c in calls
            if "total_tokens" in c.get("tokens", {})
        )
        if any("total_tokens" in c.get("tokens", {}) for c in calls)
        else None,
        cost=sum(c["cost"] for c in calls if c.get("cost") is not None)
        if any(c.get("cost") is not None for c in calls)
        else None,
        models_evaluated=len({(r["provider"], r["model"]) for r in programs}),
    )


def summary(rows, failures):
    def grouped(key):
        groups = defaultdict(list)
        for r in rows:
            group = r["provider"] + "/" + r["model"] if key == "model" else r[key]
            groups[group].append(r)
        order = {"Easy": 0, "Medium": 1, "Hard": 2}
        ranked = sorted(groups.items(), key=lambda kv: (order.get(kv[0], 9), kv[0]))
        return [dict(name=k, **metrics(v)) for k, v in ranked]

    def counts(values):
        return [dict(name=str(k), count=v) for k, v in Counter(values).most_common()]

    return dict(
        metrics=metrics(rows),
        models=grouped("model"),
        difficulties=grouped("difficulty"),
        algorithms=grouped("category"),
        modes=grouped("mode"),
        failures=counts(f["category"] for f in failures),
        iterations=counts(
            len(r["attempts"]) - 1
            for r in rows
            if len(r["attempts"]) > 1
            and r["final"]["passed"]
            and r["final_held"]["passed"]
        ),
    )
