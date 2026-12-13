import time
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app import database as db, benchmarks as bench
from app.main import app
from app.providers import extract, generate, ProviderError, prompt_for
from app.schemas import Generate
from app.analytics import metrics


@pytest.fixture
def api(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite:///" + (tmp_path / "test.db").as_posix(),
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "Session", sessionmaker(engine, expire_on_commit=False))
    with TestClient(app) as client:
        yield client
    engine.dispose()


def test_contract(api):
    tasks = api.get("/api/tasks").json()
    assert len(tasks) == 30
    assert "reference" not in tasks[0] and "test_cases" not in tasks[0]
    assert api.get("/api/tasks/bell").json()["id"] == "bell"
    assert api.get("/api/tasks/unknown").status_code == 404
    assert api.get("/api/health").json()["versions"]["qiskit"]
    assert api.get("/api/providers").json()[0]["configured"]
    assert api.post("/api/benchmarks", json={"task_ids": []}).status_code == 422
    assert api.get("/api/analytics/summary").json()["metrics"]["initial_rate"] is None


def test_mock_playground(api):
    code = api.post("/api/generate", json={"task_id": "bell"}).json()["code"]
    request = {"task_id": "bell", "code": code}
    run = api.post("/api/execute", json=request).json()
    assert not run["passed"] and run["simulation"]["counts"]
    result = api.post("/api/repair", json=request).json()
    assert len(result["attempts"]) == 2 and result["held_out"]["passed"]
    with db.Session() as s:
        assert len(s.scalars(select(db.Activity)).all()) == 3


def test_batch_pairing_and_exports(api):
    cfg = {
        "models": [{"provider": "mock", "model": "demo-v1"}],
        "task_ids": ["bell"],
        "runs": 1,
        "modes": ["A", "B", "C"],
    }
    rid = api.post("/api/benchmarks", json=cfg).json()["id"]
    for _ in range(900):
        progress = api.get(f"/api/benchmarks/{rid}/progress").json()
        if progress["status"] not in ("running", "queued"):
            break
        time.sleep(0.2)
    assert progress["status"] == "completed", progress
    rows = api.get(f"/api/benchmarks/{rid}").json()["rows"]
    assert len(rows) == 3 and len({r["generation_id"] for r in rows}) == 1
    assert [r["final_held"]["passed"] for r in rows] == [False, True, True]
    assert "public_tests" not in rows[1]["attempts"][1]["prompt"]
    assert "public_tests" in rows[2]["attempts"][1]["prompt"]
    assert "held-out" not in rows[2]["attempts"][1]["prompt"].lower()
    stats = api.get("/api/analytics/summary?source=mock&mode=C").json()["metrics"]
    assert (
        stats["generated"],
        stats["initial_rate"],
        stats["final_rate"],
        stats["repair_rate"],
    ) == (1, 0, 100, 100)
    assert (
        api.get("/api/analytics/summary?source=live").json()["metrics"]["generated"]
        == 0
    )
    assert api.get("/api/analytics/failures").json()
    for fmt in ("csv", "json", "report", "png"):
        response = api.get(f"/api/export/{rid}?format={fmt}")
        assert response.status_code == 200 and response.content
    with db.Session() as s:
        assert s.get(db.Aggregate, rid).data["generated"] == 1
        assert s.scalars(select(db.RepairRecord)).first()
        assert s.scalars(select(db.TestRecord)).first()


def test_extraction():
    assert extract("Here is the program\n```python\nx = 1\n```") == "x = 1"
    assert extract("x = 2") == "x = 2"


def test_provider_transport(monkeypatch):
    import httpx

    monkeypatch.setenv("OPENAI_API_KEY", "unit-test-token")
    seen = []

    def respond(url, **kwargs):
        seen.append(kwargs)
        if len(seen) == 1:
            return httpx.Response(429)
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "pass"}}],
                "usage": {"total_tokens": 3},
            },
        )

    monkeypatch.setattr(httpx, "post", respond)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    cfg = Generate(task_id="bell", provider="openai", model="test-model")
    t = bench.catalog["bell"]
    result = generate(t, cfg, prompt_for(t, cfg))
    assert result["code"] == "pass" and result["tokens"] == {"total_tokens": 3}
    assert seen[0]["json"]["model"] == "test-model"
    assert "unit-test-token" not in str(result)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(401))
    with pytest.raises(ProviderError, match="401"):
        generate(t, cfg, "generate")


def test_infrastructure_excluded():
    row = dict(
        generation_id=1, generation=None, attempts=[], error="service unavailable"
    )
    assert metrics([row])["generated"] == 0 and metrics([row])["provider_errors"] == 1


def test_pass_at_k_estimator():
    from app.analytics import pass_at_k

    # n=3, c=1: pass@1 = 1/3, pass@3 = 1.
    assert pass_at_k([[True, False, False]], 1) == pytest.approx(33.333, abs=1e-3)
    assert pass_at_k([[True, False, False]], 3) == 100
    # Insufficient samples must not produce an estimate.
    assert pass_at_k([[True, False]], 3) is None
    assert pass_at_k([], 1) is None
    # n=5, c=2, k=3: 1 - C(3,3)/C(5,3) = 0.9.
    assert pass_at_k([[1, 1, 0, 0, 0]], 3) == 90


def test_progress_event_stream(api):
    cfg = {"task_ids": ["x"], "runs": 1, "modes": ["A"]}
    rid = api.post("/api/benchmarks", json=cfg).json()["id"]
    with api.stream("GET", f"/api/benchmarks/{rid}/events") as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        text = "".join(response.iter_text())
    assert "event: progress" in text and "event: done" in text
    assert '"status": "completed"' in text
    assert api.get("/api/benchmarks/unknown/events").status_code == 404


def test_benchmark_rejects_live_provider_without_isolation(api, monkeypatch):
    monkeypatch.setenv("QISKITBENCH_DOCKER", "0")
    cfg = {"task_ids": ["x"], "models": [{"provider": "openai", "model": "m"}]}
    assert api.post("/api/benchmarks", json=cfg).status_code == 409


def test_difficulty_groups_are_ordered():
    from app.analytics import summary

    rows = [
        dict(generation_id=i, generation=None, attempts=[], error="x",
             provider="mock", model="m", difficulty=d, category="c", mode="A")
        for i, d in enumerate(["Hard", "Easy", "Medium"])
    ]
    assert [g["name"] for g in summary(rows, [])["difficulties"]] == ["Easy", "Medium", "Hard"]


def test_billing_errors_are_explained_and_not_retried(monkeypatch):
    import httpx

    monkeypatch.setenv("OPENAI_API_KEY", "unit-test-token")
    calls = []
    body = {"error": {"type": "insufficient_quota", "code": "insufficient_quota",
                      "message": "You have no credits remaining."}}

    def respond(url, **kwargs):
        calls.append(url)
        return httpx.Response(429, json=body)

    monkeypatch.setattr(httpx, "post", respond)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    cfg = Generate(task_id="bell", provider="openai", model="m", retries=3)
    with pytest.raises(ProviderError, match="insufficient_quota: You have no credits"):
        generate(bench.catalog["bell"], cfg, "prompt")
    assert len(calls) == 1
