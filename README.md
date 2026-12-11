# QiskitBench AI

**LLMs for Qiskit Code Generation: Benchmarking, Failure Analysis and Test-Driven Repair on Qiskit Aer**

QiskitBench AI is a local research workbench for an undergraduate quantum computing course. Generate a `build_circuit` function, inspect its behavior on Aer, give the model public diagnostic feedback, and measure the revised program against independent held-out checks. Each benchmark preserves its initial response, every revision, simulator settings and measured results.

## All commands, step by step

Run every command in **Windows PowerShell**. The project path contains an apostrophe (`BRO'S`), so always wrap it in **double quotes**.

### Step 1: Install the tools (first time only)

Skip any tool that is already installed. Close and reopen PowerShell afterwards so the new commands are found.

```powershell
winget install -e --id Python.Python.3.11        # Python 3.11 (backend)
winget install -e --id OpenJS.NodeJS.LTS         # Node.js 22.12+ and npm (frontend)
winget install -e --id Docker.DockerDesktop      # isolated execution of AI-generated code
winget install -e --id Ollama.Ollama             # free local LLMs
```

Check that they work:

```powershell
.\.venv\Scripts\python.exe --version   # if the project's .venv already exists (Python 3.11 inside the project)
py -3.11 --version                     # only needed on a new machine without .venv
node --version
npm.cmd --version
docker --version
ollama --version
```

### Step 2: Go to the project folder

```powershell
Set-Location "D:\BRO'S\Sagar\QiskitBench AI"
```

### Step 3: Install the project dependencies (first time only)

This creates `.venv`, installs the Python packages and frontend packages, and creates `backend\.env` from the template.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

### Step 4: Download the AI models (first time only)

Ollama must be running: open it from the Start menu, or run `ollama serve` in a separate window.

```powershell
ollama pull qwen2.5-coder:7b        # about 4.7 GB, fast, the default model
ollama pull deepseek-coder:6.7b     # about 3.8 GB, a second model for comparison
ollama list                         # shows the installed models
```

Every installed model appears automatically in the app's **Model identifier** dropdown.

### Step 5: Configure the backend (first time only)

```powershell
notepad backend\.env
```

Make sure these lines are set, then save:

```ini
OLLAMA_MODEL=qwen2.5-coder:7b
OLLAMA_ENDPOINT=http://localhost:11434/v1
QISKITBENCH_DOCKER=1
```

Optional: for OpenAI or Gemini, also fill in `OPENAI_API_KEY` + `OPENAI_MODEL` or `GEMINI_API_KEY` + `GEMINI_MODEL`. Never share this file; it is excluded from git.

### Step 6: Build the Docker worker (first time, and after changing files in `backend\quantum` or `backend\benchmarks`)

Start **Docker Desktop** from the Start menu and wait until it shows *Engine running*. Then:

```powershell
docker info --format "{{.OSType}} {{.ServerVersion}}"     # must print: linux <version>
docker compose --profile worker build worker              # builds qiskitbench-worker:local
docker image ls qiskitbench-worker                        # confirms the image exists
```

### Step 7: Start the application (every time)

First make sure **Docker Desktop** and **Ollama** are running. Then choose one option.

**Option A, one command** (recommended). Keep this window open:

```powershell
Set-Location "D:\BRO'S\Sagar\QiskitBench AI"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

**Option B, two separate windows** (shows the backend logs):

```powershell
# Window 1: backend API on port 8000
Set-Location "D:\BRO'S\Sagar\QiskitBench AI\backend"
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Window 2: frontend on port 5173
Set-Location "D:\BRO'S\Sagar\QiskitBench AI\frontend"
npm.cmd run dev
```

### Step 8: Open the app

| What | Address |
|---|---|
| Dashboard | http://127.0.0.1:5173 |
| API documentation (Swagger) | http://127.0.0.1:8000/docs |

The top-right badge must say **Backend online**. To check from PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health | Select-Object status, docker_enabled
Invoke-RestMethod http://127.0.0.1:8000/api/providers | Format-Table name, configured, models
```

### Step 9: Run the automated tests (optional)

Run these in a separate window while nothing else is using the database:

```powershell
Set-Location "D:\BRO'S\Sagar\QiskitBench AI"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\test.ps1     # backend tests + UI tests + production build
```

Or run them individually:

```powershell
Set-Location "D:\BRO'S\Sagar\QiskitBench AI\backend"
..\.venv\Scripts\python.exe -m pytest -q          # backend: about 62 tests (Docker tests skip if the image is missing)

Set-Location "D:\BRO'S\Sagar\QiskitBench AI\frontend"
npm.cmd test                                      # UI tests (uses Microsoft Edge)
npm.cmd run build                                 # production build check
```

### Step 10: Offline demonstration (no AI or internet needed)

Either click **Run offline demo** on the Overview page, or, while the app is running, run this in a second window:

```powershell
Set-Location "D:\BRO'S\Sagar\QiskitBench AI"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo.ps1
```

### Step 11: Stop everything

- If you used **Option A** or **Option B**, press **Ctrl+C** in each window.
- If a server keeps running in the background, stop whatever is using ports 8000 and 5173:

```powershell
foreach ($port in 8000, 5173) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
}
```

- Optionally, quit **Docker Desktop** and **Ollama** from the system tray (right-click → Quit) to free memory.

### Next time (short version)

```powershell
# 1. Start Docker Desktop and Ollama from the Start menu
# 2. Then:
Set-Location "D:\BRO'S\Sagar\QiskitBench AI"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
# 3. Open http://127.0.0.1:5173
```

## Start on Windows 11 (details)

Use 64-bit Python 3.11 with its Windows launcher, Node.js 22.12 or later with npm, and PowerShell. Initial dependency installation needs internet access. The offline demo subsequently uses local assets and CPU simulation. From the project root, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Open [the dashboard](http://127.0.0.1:5173) and [the interactive API documentation](http://127.0.0.1:8000/docs). Leave the start terminal open. Ctrl+C stops the services it owns. The execution policy option applies only to that PowerShell process. A local `.venv` already exists in the tested workspace.

For separate development terminals, use the following from the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location frontend
npm.cmd run dev
```

Vite proxies `/api` to port 8000. API startup initializes SQLite tables and loads the public catalog. The default database is `backend/results/bench.db`. Run one API process per database. After an unexpected shutdown, completed results remain accessible and the next startup marks unfinished jobs interrupted.

## Offline demonstration

1. On **Research overview**, select **Run offline demo**. It submits one Bell task to the deterministic mock provider. Its label is **Offline demonstration — simulated LLM responses**.
2. In experiment detail, inspect the initial code, failed state fidelity, revised code, public test results and final held-out verdict. The baseline uses an X gate where the entangling operation belongs.
3. In the playground, generate the mock Bell case again and execute it. In the simulator, inspect the circuit, histogram, amplitudes and gate counts. In the repair lab, start a repair and inspect the diff.
4. In Model comparison, select demonstration data and a repair mode. Export the experiment from its history entry or Reports and Settings.

To run a paired baseline and structured repair from a second terminal:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo.ps1
```

The script waits for completion and prints the measured verdicts. The JSON configuration is in `experiments/quick-demo.json`. The mock provider uses fixed fixtures. Repeating the demo exercises persistence and the pipeline but adds no evidence about real-model performance.

## Live providers and isolated execution

Copy `backend/.env.example` to `backend/.env` if setup has not already created it. Set the matching model identifier in the UI or provider environment. Only backend code sends provider requests.

| Provider | Environment configuration |
|---|---|
| Mock | No credentials or environment variables required |
| OpenAI | `OPENAI_API_KEY`, optionally `OPENAI_MODEL` and `OPENAI_ENDPOINT` |
| Google Gemini | `GEMINI_API_KEY`, optionally `GEMINI_MODEL` and `GEMINI_ENDPOINT` |
| Ollama | Install and start Ollama, pull your selected model, set `OLLAMA_MODEL`; default `OLLAMA_ENDPOINT=http://localhost:11434/v1` |
| OpenAI-compatible | `COMPATIBLE_ENDPOINT` including the API base path, `COMPATIBLE_MODEL`, and `COMPATIBLE_API_KEY` if needed |

Use a chat-completions model that accepts the requested temperature and token limits. OpenAI and compatible providers have model-specific support for sampling seeds. Gemini uses Google's OpenAI-compatible endpoint. [Gemini compatibility API](https://ai.google.dev/gemini-api/docs/openai) · [Ollama compatibility API](https://docs.ollama.com/api/openai-compatibility) · [OpenAI Chat Completions](https://platform.openai.com/docs/api-reference/chat/create)

1. Start Docker Desktop in Linux containers mode. After a fresh install, open a new terminal so `docker` is on PATH (the API also finds a per-user Docker Desktop install without PATH). From the project root build the worker with `docker compose --profile worker build worker`.
2. Set `QISKITBENCH_DOCKER=1` in `backend/.env`, configure the provider, then restart the API. The image tag is `qiskitbench-worker:local`.
3. In the playground, generate and execute one small task to check the provider and worker. In **Benchmark runner**, choose the model identifiers, tasks, number of independent draws and revision budget. The interface fixes the other experimental settings for comparability: structured prompt, temperature 0.2, 1024 shots and simulator seed 42. The API still accepts them for scripted experiments. Select A, B and C for paired comparisons. Three initial draws per task is the default.
4. Inspect live progress (streamed with Server-Sent Events from `/api/benchmarks/{id}/events`), cancel if needed, and open **Experiment history**. Export JSON for a complete trace, CSV for a row per experimental arm, Markdown for a summary, or PNG for the correctness chart.
5. Repeat with the other prompt strategy using the same settings. Analyse live results separately from demonstration runs.

The gateway parses Python with an explicit AST, import and member allowlist (see [validation policy](docs/SYSTEM_ARCHITECTURE.md#static-validation-policy)). It accepts idiomatic Qiskit such as numpy, registers, helper functions and comprehensions. It rejects unsafe constructs and removed Qiskit APIs such as `execute`, `c_if` and `cnot`, each with a distinct failure category. Bundled source can run in a separate trusted host worker. All other accepted code needs an ephemeral Docker worker with no network, no bind mounts, a non-root UID, a read-only root, a small temporary filesystem, process and resource limits and an execution deadline. The API process never directly executes submitted Python. Arbitrary-code execution is disabled by default.

## Reproducibility and interpretation

Modes A (baseline), B (runtime feedback) and C (runtime plus public test diagnostics) share one initial draw per task, model and generation index. Repairs stop as soon as public tests pass. Hidden tests never enter model prompts. Each code candidate must pass both public and held-out tests for full correctness. The source and feedback mode filters define the comparison population. Failure frequency counts observations across stages, so one program can contribute several observations.

The API records prompt text and version, model, temperature, token limit, Python and package versions, simulator settings, dataset digest and timestamps. Execution latency measures evaluation inside the worker. Generation and repair latencies measure provider calls including retries. Token usage and priced cost require provider-supplied usage. Set `QISKITBENCH_PRICES` to a JSON object keyed by `provider/model` with numeric `input` and `output` prices per million tokens if you have verified the pricing. Report its currency alongside results. Unavailable percentages and costs are null. Pass@1 averages initial pass fractions per task and model. Pass@3 and Pass@5 use the unbiased estimator of Chen et al. and appear only when every task/model group has at least k independent generations. Initial Wilson intervals are descriptive for live samples and assume independence. Task clustering and stochastic model changes limit inference.

| Optional setting | Purpose |
|---|---|
| `QISKITBENCH_TIMEOUT` | Execution worker deadline in seconds, default 45 |
| `DATABASE_URL` | Alternate local SQLite URL for a separate experiment database |
| `QISKITBENCH_PRICES` | Explicit per-model cost schedule |
| `QISKITBENCH_DOCKER` | Set to 1 after building the worker for arbitrary-code execution |

## Project structure

```text
backend/
  app/               FastAPI, provider adapters, repair loop, job queue, ORM and analytics
  benchmarks/        JSON task metadata, public/held-out cases and 30 reference files
  quantum/           AST checks, process gateway, Aer worker and analytical oracles
  tests/             Scientific, API, persistence, export and workflow regressions
  results/           Runtime SQLite database (ignored)
  Dockerfile.worker  Linux worker image
  requirements.txt   Tested Windows Python package pins
frontend/
  src/               React routes, Monaco code and diff editors, Recharts, API client
  tests/             Frontend tests
experiments/         Reproducible demonstration request
docs/                Academic report sections, eight diagrams, viva and presentation
scripts/             Windows setup, launch, test and demo entry points
docker-compose.yml   Isolated worker build profile
```

## Tests and troubleshooting

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

The backend suite takes about 1.5 minutes and covers 55 tests. The frontend UI tests use the installed Microsoft Edge through `playwright-core`. Set `BROWSER_PATH` for another Chromium. To include the full end-to-end demo test, start the app and then run:

```powershell
Set-Location frontend
$env:QBENCH_LIVE_URL='http://127.0.0.1:5173/'; npm.cmd test
```

To inspect reference verification alone:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -c "from quantum import preflight; print(preflight())"
```

- **Port in use** — an earlier QiskitBench instance is often still running. Run `netstat -ano | findstr ":8000 :5173"` and stop that PID. Alternatively, run the API on another port and point Vite at it with `$env:QBENCH_API='http://127.0.0.1:8001'; $env:QBENCH_PORT='5174'; npm.cmd run dev`.
- **Pytest PermissionError in `pytest-of-<user>`** — the suite already uses the project-local `backend/.pytest-tmp` (see `backend/pytest.ini`). Delete any stale system folder if it persists.
- **Python launcher missing** — install 64-bit Python 3.11, select the launcher option, and open a new terminal. `py -0p` lists installed interpreters.
- **First benchmark stays running** — the first job checks all bundled references in both suites before model generation. The API records a failed preflight as a job error.
- **Execution unavailable** — check Docker Desktop, image tag, environment flag and API restart. The bundled offline demo remains usable without Docker.
- **Provider failure** — check the selected model, endpoint, credentials and rate limits in the backend environment. HTTP errors are retained separately from quantum test failures.
- **Blank chart** — run an experiment and select the matching data source and mode. Denominators of zero have no measured percentage.
- **Academic presentation** — demonstrate an actual Bell failure, inspect the repair diff, compare paired mode results, then show an export and identify limits of the 30-task suite. Use the [demonstration guide](docs/DEMONSTRATION_GUIDE.md), [presentation outline](docs/PRESENTATION_CONTENT.md), and [results worksheet](docs/RESULTS_TEMPLATE.md).

See [development status](DEVELOPMENT_STATUS.md) for verified checks, remaining environmental checks and known limits.

#   Q i s k i t B e n c h - A I  
 