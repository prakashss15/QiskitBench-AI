import asyncio
import csv
import io
import json
import os
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, HTTPException, Response, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from quantum import evaluate
from . import database as db
from . import benchmarks as bench
from .analytics import summary, metrics
from .config import VERSIONS, providers
from .providers import ProviderError
from .repair import generation, repair, assess, WorkerUnavailable
from .schemas import Batch, Execute, Generate, Generation, Repair
from .schemas import BenchmarkProgress, BenchmarkDetail, ExecutionResult, RepairResult


@asynccontextmanager
async def lifespan(app):
    bench.initialize()
    yield


app = FastAPI(title="QiskitBench AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(WorkerUnavailable)
async def unavailable(request: Request, exc: WorkerUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


def task(tid):
    if tid not in bench.catalog:
        raise HTTPException(404, "Unknown task ID.")
    return bench.catalog[tid]


def get_run(session, rid):
    r = session.get(db.Run, rid)
    if not r:
        raise HTTPException(404, "Unknown benchmark ID.")
    return r


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": app.version,
        "versions": VERSIONS,
        "docker_enabled": os.getenv("QISKITBENCH_DOCKER") == "1",
    }


@app.get("/api/tasks")
def tasks():
    return list(bench.catalog.values())


@app.get("/api/tasks/{tid}")
def detail(tid: str):
    return task(tid)


@app.get("/api/providers")
def provider_list():
    return providers()


@app.post("/api/generate", response_model=Generation)
def generate(cfg: Generate):
    try:
        result = generation(task(cfg.task_id), cfg)
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from None
    log_activity("generation", cfg, result)
    return result


def log_activity(kind, cfg, result):
    with db.Session.begin() as s:
        s.add(db.Activity(kind=kind, settings=cfg.model_dump(), result=result))


@app.post("/api/execute", response_model=ExecutionResult)
def execute(cfg: Execute):
    task(cfg.task_id)
    result = evaluate(**cfg.model_dump())
    log_activity("execution", cfg, result)
    return result


@app.post("/api/repair", response_model=RepairResult)
def fix(cfg: Repair):
    t = task(cfg.task_id)
    first = assess(t, cfg, cfg.code)
    branch = repair(t, cfg, cfg.code, first)
    branch["held_out"] = assess(t, cfg, branch["attempts"][-1]["code"], True)
    log_activity("repair", cfg, branch)
    return branch


@app.post("/api/benchmarks", status_code=202)
def launch(cfg: Batch):
    for tid in cfg.task_ids:
        task(tid)
    if (
        len(set(cfg.task_ids)) != len(cfg.task_ids)
        or len(set(cfg.modes)) != len(cfg.modes)
        or len({(m.provider, m.model) for m in cfg.models}) != len(cfg.models)
    ):
        raise HTTPException(422, "Duplicate tasks, model configurations or modes.")
    if (
        any(m.provider != "mock" for m in cfg.models)
        and os.getenv("QISKITBENCH_DOCKER") != "1"
    ):
        raise HTTPException(
            409,
            "Build and enable the isolated Docker worker before benchmarking live generated code.",
        )
    return {"id": bench.start(cfg)}


@app.get("/api/benchmarks", response_model=list[BenchmarkProgress])
def history(status: str | None = None):
    with db.Session() as s:
        query = select(db.Run).order_by(db.Run.created.desc())
        if status:
            query = query.where(db.Run.status == status)
        return [bench.public_run(r) for r in s.scalars(query)]


@app.get("/api/benchmarks/{rid}/progress", response_model=BenchmarkProgress)
def progress(rid: str):
    with db.Session() as s:
        return bench.public_run(get_run(s, rid))


@app.get("/api/benchmarks/{rid}/events")
async def progress_events(rid: str, request: Request):
    """Server-Sent Events stream of benchmark progress.

    Emits a `progress` event whenever the run's status or completed count
    changes, then a final `done` event once the run is no longer active.
    """
    with db.Session() as s:
        get_run(s, rid)

    async def stream():
        last = None
        while not await request.is_disconnected():
            with db.Session() as s:
                state = bench.public_run(s.get(db.Run, rid))
            payload = json.dumps(state)
            if payload != last:
                yield f"event: progress\ndata: {payload}\n\n"
                last = payload
            if state["status"] not in ("queued", "running", "cancelling"):
                yield "event: done\ndata: {}\n\n"
                break
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/benchmarks/{rid}", response_model=BenchmarkDetail)
def inspect(rid: str):
    with db.Session() as s:
        return {**bench.public_run(get_run(s, rid)), "rows": bench.rows(s, rid)}


@app.post("/api/benchmarks/{rid}/cancel")
def cancel(rid: str):
    with db.Session.begin() as s:
        r = get_run(s, rid)
        if r.status in ("running", "queued"):
            r.status = "cancelling"
        return bench.public_run(r)


Source = Literal["mock", "live"]


def select_results(source, mode):
    with db.Session() as s:
        rows = [
            r
            for r in bench.rows(s)
            if (r["provider"] == "mock") == (source == "mock")
            and (not mode or r["mode"] == mode)
        ]
        failures = [
            f
            for f in s.scalars(select(db.Failure.data))
            if (f["provider"] == "mock") == (source == "mock")
            and (not mode or f["mode"] == mode)
        ]
    return rows, failures


@app.get("/api/analytics/summary")
def overview(source: Source = "mock", mode: Literal["A", "B", "C"] | None = None):
    return summary(*select_results(source, mode))


@app.get("/api/analytics/failures")
def failures(source: Source = "mock", mode: Literal["A", "B", "C"] | None = None):
    return select_results(source, mode)[1]


@app.get("/api/analytics/models")
def models(source: Source = "mock", mode: Literal["A", "B", "C"] | None = None):
    return overview(source, mode)["models"]


@app.get("/api/analytics/repair")
def repair_stats(source: Source = "mock", mode: Literal["A", "B", "C"] | None = None):
    data = overview(source, mode)
    return {"modes": data["modes"], "iterations": data["iterations"]}


@app.get("/api/export/{rid}")
def export(rid: str, format: Literal["json", "csv", "report", "png"] = "json"):
    run = inspect(rid)
    rows = run["rows"]
    if format == "json":
        data, mime, ext = json.dumps(run, indent=2), "application/json", "json"
    elif format == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(
            [
                "run",
                "source",
                "model",
                "task",
                "difficulty",
                "sample",
                "mode",
                "initial_correct",
                "final_correct",
                "repairs",
                "generation_seconds",
                "error",
            ]
        )
        for r in rows:
            writer.writerow(
                [
                    rid,
                    r["provider"],
                    r["model"],
                    r["task_id"],
                    r["difficulty"],
                    r["sample"],
                    r["mode"],
                    bool(r["initial"]["passed"] and r["initial_held"]["passed"])
                    if r["initial"]
                    else "",
                    bool(r["final"]["passed"] and r["final_held"]["passed"])
                    if r["final"]
                    else "",
                    max(0, len(r["attempts"]) - 1),
                    (r["generation"] or {}).get("latency"),
                    r["error"],
                ]
            )
        data, mime, ext = stream.getvalue(), "text/csv", "csv"
    else:
        groups = {}
        for r in rows:
            groups.setdefault((r["provider"], r["model"], r["mode"]), []).append(r)
        values = {"/".join(k): metrics(v) for k, v in groups.items()}
        if format == "report":
            lines = [
                f"# QiskitBench AI experiment {rid}",
                f"Created {run['created']} UTC. Status {run['status']}.",
                "Mock groups use offline demonstration — simulated LLM responses.",
                "Rates are percentages. Latencies are seconds. Null indicates unavailable data.",
            ]
            for name, m in values.items():
                lines.extend(["## " + name, "", *(f"- {k}: {v}" for k, v in m.items())])
            lines.extend(
                [
                    "## Experimental settings",
                    "```json",
                    json.dumps(run["settings"], indent=2),
                    "```",
                ]
            )
            data, mime, ext = "\n\n".join(lines), "text/markdown", "md"
        else:
            from matplotlib.figure import Figure

            fig = Figure(figsize=(8, 4.5), layout="constrained")
            ax = fig.subplots()
            valid = [(name, m) for name, m in values.items() if m["generated"]]
            for offset, key, label in [
                (-0.2, "initial_rate", "Initial"),
                (0.2, "final_rate", "Final"),
            ]:
                ax.bar(
                    [i + offset for i in range(len(valid))],
                    [m[key] for _, m in valid],
                    width=0.4,
                    label=label,
                )
            ax.set(
                ylim=(0, 105),
                ylabel="Correct programs (%)",
                title="Correctness by provider, model and repair mode",
            )
            ax.set_xticks(
                range(len(valid)), [n for n, _ in valid], rotation=20, ha="right"
            )
            ax.legend()
            if not valid:
                ax.text(
                    0.5,
                    0.5,
                    "No evaluated programs",
                    ha="center",
                    transform=ax.transAxes,
                )
            stream = io.BytesIO()
            fig.savefig(stream, format="png")
            data, mime, ext = stream.getvalue(), "image/png", "png"
    return Response(
        data,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="qiskitbench-{rid}.{ext}"'
        },
    )
