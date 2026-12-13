from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import Lock
from uuid import uuid4
import hashlib
import os
from pathlib import Path
from urllib.parse import urlsplit
from sqlalchemy import select
from quantum import tasks, preflight, invoke, WorkerError
from . import database as db
from .analytics import metrics
from .config import PROMPT_VERSION, VERSIONS
from .providers import ProviderError
from .repair import generation, assess, repair
from .schemas import Batch, Repair

catalog = {t["id"]: t for t in tasks()}
pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="benchmark")
gate = Lock()


@lru_cache(maxsize=1)
def verified():
    result = preflight()
    if not result["passed"]:
        raise RuntimeError(
            "Reference preflight failed: " + str(result.get("failures", []))[:1000]
        )
    return True


def ensure_verified():
    with gate:
        verified()


def initialize():
    db.Base.metadata.create_all(db.engine)
    with db.Session.begin() as s:
        for t in catalog.values():
            s.merge(db.Task(id=t["id"], data=t))
        for r in s.scalars(
            select(db.Run).where(db.Run.status.in_(["queued", "running", "cancelling"]))
        ):
            r.status = "interrupted"


def start(cfg):
    rid = uuid4().hex
    settings = {
        **cfg.model_dump(),
        "versions": VERSIONS,
        "prompt_version": PROMPT_VERSION,
    }
    data_dir = Path(__file__).resolve().parents[1] / "benchmarks"
    digest = hashlib.sha256()
    for file in sorted(p for p in data_dir.rglob("*") if p.suffix in {".json", ".py"}):
        digest.update(file.relative_to(data_dir).as_posix().encode())
        digest.update(file.read_bytes())
    settings["dataset_sha256"] = digest.hexdigest()
    settings["worker_timeout_seconds"] = int(os.getenv("QISKITBENCH_TIMEOUT", "45"))
    settings["provider_seed_rule"] = (
        "(simulator seed + zero-based generation index) modulo 2147483647 where supported"
    )
    settings["custom_endpoint_hosts"] = {
        m.provider: urlsplit(os.getenv(m.provider.upper() + "_ENDPOINT", "")).hostname
        for m in cfg.models
    }
    with db.Session.begin() as s:
        s.add(
            db.Run(
                id=rid,
                status="queued",
                settings=settings,
                total=len(cfg.models) * len(cfg.task_ids) * cfg.runs * len(cfg.modes),
            )
        )
    pool.submit(process, rid, cfg)
    return rid


def cancelled(rid):
    with db.Session() as s:
        return s.get(db.Run, rid).status == "cancelling"


def process(rid, cfg):
    try:
        with db.Session.begin() as s:
            r = s.get(db.Run, rid)
            if r.status == "cancelling":
                r.status = "cancelled"
                return
            r.status = "running"
        ensure_verified()
        if any(m.provider != "mock" for m in cfg.models):
            try:
                isolated = invoke({"action": "preflight"}, container=True, timeout=180)
            except WorkerError as exc:
                raise RuntimeError(f"Isolated worker preflight failed: {exc}") from None
            if not isolated["passed"]:
                raise RuntimeError("Isolated worker failed the reference suite.")
        for m in cfg.models:
            for tid in cfg.task_ids:
                for index in range(cfg.runs):
                    if cancelled(rid):
                        break
                    sample(rid, cfg, m, catalog[tid], index)
                if cancelled(rid):
                    break
            if cancelled(rid):
                break
        with db.Session.begin() as s:
            r = s.get(db.Run, rid)
            r.status = "cancelled" if r.status == "cancelling" else "completed"
            s.merge(db.Aggregate(run_id=rid, data=metrics(rows(s, rid))))
    except Exception as exc:
        with db.Session.begin() as s:
            r = s.get(db.Run, rid)
            r.status = "failed"
            r.error = f"{type(exc).__name__}: {str(exc)[:500]}"


def sample(rid, batch, model, task, index):
    cfg = Repair(
        **model.model_dump(),
        task_id=task["id"],
        code="",
        seed=batch.seed,
        **batch.model_dump(exclude={"models", "modes", "task_ids", "runs", "seed"}),
    )
    # Only provider sampling varies across independent draws. Simulation uses the common seed.
    gen = initial = initial_held = None
    error = None
    try:
        gen = generation(
            task, cfg.model_copy(update={"seed": (cfg.seed + index) % 2147483647})
        )
    except ProviderError as exc:
        error = str(exc)
    config_id = model.provider + "/" + model.model
    with db.Session.begin() as s:
        s.merge(db.ModelConfig(id=config_id, data=model.model_dump()))
        s.flush()
        record = db.GenerationRecord(
            run_id=rid,
            task_id=task["id"],
            sample=index + 1,
            config_id=config_id,
            data=gen,
            error=error,
        )
        s.add(record)
        s.flush()
        gid = record.id
    if gen:
        initial = assess(task, cfg, gen["code"])
        initial_held = assess(task, cfg, gen["code"], True)
    for mode in batch.modes:
        if cancelled(rid):
            break
        branch = dict(attempts=[], error=error)
        final, final_held = initial, initial_held
        if gen:
            branch = repair(
                task,
                cfg.model_copy(update={"mode": mode}),
                gen["code"],
                initial,
                lambda: cancelled(rid),
            )
            if cancelled(rid):
                break
            last = branch["attempts"][-1]
            final = last["result"]
            final_held = (
                assess(task, cfg, last["code"], True)
                if len(branch["attempts"]) > 1
                else initial_held
            )
        data = dict(
            initial=initial,
            initial_held=initial_held,
            final=final,
            final_held=final_held,
            error=branch["error"],
        )
        with db.Session.begin() as s:
            outcome = db.Outcome(generation_id=gid, mode=mode, data=data)
            s.add(outcome)
            s.flush()
            stages = [
                (str(i), a["code"], a["result"])
                for i, a in enumerate(branch["attempts"])
            ]
            for i, a in enumerate(branch["attempts"][1:], 1):
                s.add(db.RepairRecord(outcome_id=outcome.id, attempt=i, data=a))
            if final_held:
                stages.append(("held-out", branch["attempts"][-1]["code"], final_held))
            if branch["error"]:
                stages.append(
                    (
                        "provider",
                        "",
                        dict(
                            passed=False,
                            category="LLM provider error",
                            error=branch["error"],
                        ),
                    )
                )
            for stage, code, res in stages:
                for test in res.get("tests", []):
                    s.add(db.TestRecord(outcome_id=outcome.id, stage=stage, data=test))
                if not res["passed"]:
                    s.add(
                        db.Failure(
                            outcome_id=outcome.id,
                            data=dict(
                                task_id=task["id"],
                                model=model.model,
                                provider=model.provider,
                                difficulty=task["difficulty"],
                                algorithm=task["category"],
                                mode=mode,
                                category=res.get("category"),
                                error=res.get("error"),
                                attempt=stage,
                                created=db.now(),
                                code=code,
                                labels=res.get("labels", []),
                                tests=[
                                    t
                                    for t in res.get("tests", [])
                                    if not t.get("passed")
                                ],
                                run_id=rid,
                            ),
                        )
                    )
            s.get(db.Run, rid).completed += 1


def rows(s, rid=None):
    query = (
        select(db.Outcome, db.GenerationRecord, db.ModelConfig)
        .join(db.GenerationRecord, db.Outcome.generation_id == db.GenerationRecord.id)
        .join(db.ModelConfig, db.GenerationRecord.config_id == db.ModelConfig.id)
    )
    if rid:
        query = query.where(db.GenerationRecord.run_id == rid)
    result = []
    for out, g, m in s.execute(query.order_by(db.Outcome.id)):
        attempts = []
        if g.data:
            attempts = [
                dict(code=g.data["code"], result=out.data["initial"], latency=0)
            ]
            attempts.extend(
                s.scalars(
                    select(db.RepairRecord.data)
                    .where(db.RepairRecord.outcome_id == out.id)
                    .order_by(db.RepairRecord.attempt)
                )
            )
        result.append(
            dict(
                run_id=g.run_id,
                generation_id=g.id,
                task_id=g.task_id,
                difficulty=catalog[g.task_id]["difficulty"],
                category=catalog[g.task_id]["category"],
                mode=out.mode,
                sample=g.sample,
                generation=g.data,
                attempts=attempts,
                **m.data,
                **out.data,
            )
        )
    return result


def public_run(r):
    return {
        k: getattr(r, k)
        for k in ("id", "status", "created", "settings", "completed", "total", "error")
    }
