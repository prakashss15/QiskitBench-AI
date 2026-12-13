# Development status

Last updated: 2026-12-10

## Completed modules

| Phase | Module | Location | State |
|---|---|---|---|
| 1 | Project structure, pinned dependencies (Python 3.11, Qiskit 2.6.3, Qiskit Aer 0.18.4) | `backend/requirements.txt`, `frontend/package.json` | Done |
| 2 | 30 benchmark tasks (10 Easy / 10 Medium / 10 Hard), references, public and held-out cases | `backend/benchmarks/` | Done, all references verified |
| 2 | Analytical oracles (target states and unitaries independent of circuit synthesis) | `backend/quantum/oracles.py` | Done |
| 3 | Static validator (AST, import and member allowlists, removed-API detection) | `backend/quantum/validation.py` | Done |
| 3 | Execution gateway: trusted host worker for bundled code, Docker worker for anything else | `backend/quantum/__init__.py`, `Dockerfile.worker` | Done |
| 3 | Aer simulation: counts, statevector, conditional density matrix, optional readout noise, circuit metrics, diagrams, Bloch vector | `backend/quantum/worker.py` | Done |
| 4 | Providers: mock, OpenAI, Gemini, Ollama, OpenAI-compatible; retries, rate limits, token usage, optional cost | `backend/app/providers.py` | Done |
| 4 | Zero-shot and structured prompt strategies (prompt version `circuit-v2`) | `backend/app/providers.py` | Done |
| 5 | Failure classification (18 categories, multi-label qubit-ordering diagnosis) | `validation.py`, `worker.py`, `benchmarks.py` | Done |
| 5 | Test-driven repair, modes A/B/C with a shared initial program | `backend/app/repair.py` | Done |
| 6 | Batch benchmarking, cancellation, interruption recovery, reproducibility metadata | `backend/app/benchmarks.py` | Done |
| 6 | SQLite persistence (9 spec tables + playground activity) | `backend/app/database.py` | Done |
| 6 | Metrics: initial/final/repair rates, improvement, Pass@1, Pass@k, Wilson CI, latencies, complexity, tokens, cost | `backend/app/analytics.py` | Done |
| 6 | Server-Sent Events progress stream | `GET /api/benchmarks/{id}/events` | Done |
| 6 | Exports: JSON, CSV, Markdown report, PNG chart | `GET /api/export/{id}` | Done |
| 7 | 9 frontend pages (the Failure analysis page was removed at the user's request on 2026-12-10; failure records are still stored, shown per result in Experiment history, summarised on Overview, and exported), Monaco editor and diff, Recharts charts, toasts, connectivity indicator, light/dark mode | `frontend/src/` | Done |
| 8 | Offline demo: deterministic mock with six labelled faulty fixtures and repairs, one-click demo | `backend/quantum/catalog.py`, dashboard | Done |
| 9 | Automated tests | `backend/tests/`, `frontend/tests/` | Done (see below) |
| 10 | Docs (20 files, 9 Mermaid diagrams), README, PowerShell scripts | `docs/`, `scripts/` | Done |

## Work completed in the latest session

- Broadened the static validator so that idiomatic LLM output is no longer rejected as "unsafe". It now accepts `numpy`, `QuantumRegister`/`ClassicalRegister`, gate classes, helper functions, comprehensions and f-strings.
- The validator now detects removed Qiskit APIs (`c_if`, `cnot`, `u3`, `execute`, `Aer` from `qiskit`, ...) with specific messages. Names used without an import are reported as *Missing import* before execution. Previously `np.pi` was mislabelled as a deprecated API.
- Rewrote the generation prompt to follow the specified template and to state the permitted imports. The prompt version is now `circuit-v2`.
- Added the unbiased Pass@k estimator. Pass@3 and Pass@5 are reported only when every group has enough independent samples.
- Added the SSE progress endpoint. The experiment page subscribes to it and falls back to polling.
- Added "Repair success" and "Models evaluated" dashboard cards and Pass@k on Model comparison.
- Added an optional light mode.
- Made the Vite API proxy and port configurable (`QBENCH_API`, `QBENCH_PORT`).
- Set pytest to use a project-local temp dir to avoid a Windows `PermissionError`.
- Fixed difficulty charts to order Easy → Medium → Hard.
- Added validator, Pass@k, SSE, ordering and isolation-gate tests (27 → 55 backend tests).
- Added the use-case diagram, validation-policy table and live-progress notes to `docs/SYSTEM_ARCHITECTURE.md`.
- Removed a stray `backend/~` package-cache folder.

## Test results (verified 2026-12-10, Windows 11, Python 3.11.18, Node 22.19)

| Suite | Command | Result |
|---|---|---|
| Backend (pytest) | `cd backend; ..\.venv\Scripts\python.exe -m pytest -q` | **55 passed** (~35–90 s) |
| Reference preflight | included in the backend suite | 30/30 tasks pass public and held-out suites |
| Frontend UI (playwright-core + Edge) | `cd frontend; $env:QBENCH_LIVE_URL='http://127.0.0.1:5173/'; npm.cmd test` | **3 passed** including the live one-click demo |
| Frontend production build | `cd frontend; npm.cmd run build` | Succeeds (Monaco chunk-size warning only) |
| Docker worker (pytest) | `tests/test_docker_worker.py` (skips without the image) | **4 passed**: container preflight 30/30, edited code graded in container, deadline enforced, no network and read-only root |
| Live pipeline via Docker | Benchmark with provider `compatible` pointed at a local stand-in endpoint, task Bell, 2 runs, modes A/B/C | Completed: initial *Incorrect quantum state*; modes B and C repaired in 1 attempt and passed held-out; tokens and Wilson CI recorded |
| Manual end-to-end | 8-task × 3-run × modes A/B/C mock benchmark through the UI | Completed and persisted; SSE progress, analytics, failure charts and light mode inspected |

## Acceptance criteria

| Criterion | Status |
|---|---|
| Backend starts | Verified |
| Frontend starts | Verified |
| All 30 benchmark tasks available | Verified (`/api/tasks`) |
| References pass their correctness tests | Verified (preflight 30/30, both suites) |
| At least one real LLM provider integration implemented | Implemented (OpenAI, Gemini, Ollama, compatible). The HTTP transport, retry and redaction are unit-tested with a mocked transport. **Not verified against a live API**, because no credentials are available in this environment |
| Offline demonstration without credentials | Verified |
| Circuits execute on Qiskit Aer | Verified |
| Measurement results displayed | Verified |
| Incorrect code identified and categorised | Verified |
| Iterative repair | Verified (mock provider) |
| Benchmark results persisted | Verified |
| Before/after metrics correct | Verified by unit tests against hand-computed values |
| Model comparison charts | Verified (mock data) |
| Export | Verified (JSON, CSV, report, PNG) |
| Backend tests pass | Verified |
| Frontend build succeeds | Verified |
| Installation instructions | Complete (`README.md`, `scripts/*.ps1`) |

## Known issues and limitations

- **Docker Desktop must be running** for live LLM code. If it is not, generated or edited code is refused (fail-closed by design), and only byte-identical bundled reference or demo code runs. `scripts/start.ps1` warns when this happens.
- **No run against a real LLM has been performed.** The live pipeline has been verified with a local stand-in OpenAI-compatible endpoint, not a model. Real benchmark numbers must come from the user's own runs with real credentials.
- Mock results are fixed fixtures. They exercise the pipeline but say nothing about real model performance. They are always labelled "Offline demonstration — simulated LLM responses".
- Benchmarks run one job at a time (single worker thread) to respect provider rate limits and laptop resources.
- The Monaco editor bundle is large (~3.7 MB, loaded lazily on the lab pages only).
- Light mode uses a root-level colour inversion rather than a hand-tuned palette.
- The backend layout is `app/` (API, providers, repair, jobs, analytics) plus `quantum/` (validator, gateway, worker, oracles). This differs from the suggested `routes/` + `services/` layout but keeps the same separation of concerns.

## Remaining tasks (user environment)

1. ~~Install Docker Desktop and build the worker~~ (done 2026-12-10).
2. Add at least one provider key (or run Ollama locally), then run a small live benchmark to confirm the integration end to end.
3. Record real results in `docs/RESULTS_TEMPLATE.md`. Do not reuse mock numbers.
