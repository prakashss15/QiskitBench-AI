# Demonstration guide

A step-by-step script for presenting QiskitBench AI in a class, project review or viva. The full demo takes **12–15 minutes**. A short version (Parts 1, 2 and 6 only) takes **5 minutes**.

---

## Part 0 — Before the audience arrives (10 minutes earlier)

| ✓ | Step | How |
|---|---|---|
| ☐ | Start **Docker Desktop** | Start menu → Docker Desktop. Wait until it says *Engine running*. |
| ☐ | Start **Ollama** | It normally runs in the system tray. Check at http://localhost:11434, which should say *Ollama is running*. |
| ☐ | Start the app | In PowerShell, from the project folder: `powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1`. Leave this window open. |
| ☐ | Open the dashboard | http://127.0.0.1:5173. The top-right badge must say **Backend online** (green dot). |
| ☐ | Warm up the model | Code playground → pick *Bell state* → provider `ollama` → **Generate code** once. The first call loads the model (about 15 s). Later calls take about 5 s. |
| ☐ | Have a finished benchmark | Experiment history should already contain a completed real run (e.g. the 30-task Ollama run). **Never start a full benchmark live**; it takes about an hour. |
| ☐ | Browser zoom | 110–125% so the back row can read it. Close unrelated tabs. |

> If anything fails on the day, the **offline demo** (Part 2) works with no internet, no Docker and no LLM.

---

## Part 1 — The problem (1 minute, Overview page)

**Open:** Overview (dashboard).

**Say:**
> "LLMs can write quantum code, but code that *runs* is not code that is *correct*. QiskitBench AI benchmarks LLM-generated Qiskit programs on 30 tasks, checks real quantum correctness on Qiskit Aer, classifies why programs fail, and tests whether feedback lets the model repair its own code."

**Point at:** the six metric cards (tasks, generated programs, initial vs. final correctness, repair success, models evaluated).

---

## Part 2 — One-click offline demo (2 minutes)

**Click:** **Run offline demo** on the Overview banner. You are taken to the experiment page and the progress bar fills live.

**Say:**
> "This uses a deterministic simulated LLM, clearly labelled *Offline demonstration — simulated LLM responses*. Its first answer for the Bell state is deliberately wrong: it applies X on qubit 1 instead of a CNOT."

**Expand the result row** and show:
1. **Original code and tests**: state fidelity **0.25** (≈ 1/4), *Incorrect quantum state*.
2. **Attempt 1**: the repaired code replaces `x(1)` with `cx(0, 1)` and passes.
3. **Held-out baseline: Failed → After repair: Passed.**

---

## Part 3 — Real LLM code generation (3 minutes, Code playground)

**Open:** Code playground.

1. **Quantum task:** *Three-qubit GHZ state* (or *Bell state*).
2. **Provider:** `ollama` · **Model identifier:** `qwen2.5-coder:7b`. (Temperature 0.2, structured prompts, 1024 shots and seed 42 are fixed by the app.)
3. Click **Generate code** and wait about 5 s.

**Say:**
> "This is a real model running locally on this laptop through Ollama. The prompt contains only the task description and the required function signature, never the reference solution or the hidden tests."

4. Show the code in the editor and the footer: **generation latency** and **Syntax valid**.
5. Click **Execute and test**. Show **Public test results**: each check (qubit count, classical width, state fidelity) with expected vs. observed values.

**Say:**
> "The code runs inside an isolated Docker container — no network, read-only filesystem, memory and time limits — because AI-generated code is untrusted." 

---

## Part 4 — Quantum simulation (2 minutes, Circuit simulator)

**Open:** Circuit simulator. The same code is already loaded. Click **Execute and test**.

Show, top to bottom:
- **Quantum circuit** diagram.
- **Measurement histogram** (1024 shots): GHZ gives about 50% `000` and 50% `111`.
- **Basis probabilities**, **Gate counts**, depth and size.
- **Statevector amplitudes**: real parts ≈ 0.707 on `000` and `111`.

**Key teaching point (examiners love this):**
> "The histogram alone can't prove correctness. (|000⟩ + |111⟩)/√2 and (|000⟩ − |111⟩)/√2 give the *same* histogram. That's why our tests compare the full statevector using **state fidelity**, not just measurement counts."

*Optional:* change **Simulation** to *Noisy simulation* and execute again. The histogram shows small error counts (2% readout noise), but correctness is still judged on the ideal simulation.

*Optional (single qubit):* pick *RY rotation*, generate and execute. A **Bloch vector** panel appears.

---

## Part 5 — Real automated repair (3 minutes, Repair lab)

The real model often gets easy tasks right, so **introduce a bug on purpose** to guarantee a failure.

**Open:** Repair lab. Set the task to **Bell state** and the provider to `ollama`. Paste this code into the editor:

```python
from qiskit import QuantumCircuit

def build_circuit():
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    qc.z(1)          # bug: flips the relative phase -> wrong Bell state
    return qc
```

1. Click **Execute and test**. It fails with *Incorrect quantum state* and fidelity ≈ 0.
   > "Notice the histogram would still show only 00 and 11 — a counts-only checker would wrongly accept this."
2. Set **Repair feedback** to **C · Structured tests** and **Maximum repairs** to 3. Click **Start repair**.
3. Show the **Repair timeline**: attempt number, latency, pass/fail per attempt.
4. Show **Original and final programs**: the side-by-side diff highlights the removed `z(1)`.
5. Show the final **held-out** result.

**Say:**
> "The model only saw public test feedback. The final verdict comes from held-out tests it never saw — so it can't cheat by fitting the visible tests."

> **Other good bugs to paste:** remove the import line (*Missing import*); write `qc.cnot(0, 1)` (*Unsupported or deprecated Qiskit API*, since `cnot` was removed in Qiskit 1.0); or use `QuantumCircuit(3)` (*Incorrect qubit count*).

---

## Part 6 — Research results (3 minutes)

Use the **completed real benchmark**. On every analytics page, set the filters (top right) to **Live providers** and the repair mode you're discussing.

**Experiment history → open the real run:**
- Configuration (model, 30 tasks, 3 generations, modes A/B/C, package versions, seed): "fully reproducible".
- Expand one hard task and show the repair attempts.

**Model comparison:**
- **Initial Pass@1 / Pass@3**, **Absolute improvement (pp)** and the **95% Wilson interval**.
- Switch the mode filter **A → B → C** and watch final correctness change. This answers *RQ4/RQ5: does feedback help, and does structured test feedback help more?*
- **Correctness by difficulty**: Easy vs. Medium vs. Hard (RQ6).
- **Average latency**: the time cost of repair (RQ7).

**Failure types (RQ2/RQ3):**
- **Overview → Failure distribution** pie chart: the most common failure categories.
- **Experiment history → a run → expand a failed row**: the exact category, error message and failed tests.
- **Model comparison → Algorithm success rate**: which algorithms fail most.

**Reports & settings:**
- Export **CSV / JSON / Summary report / PNG** for the selected run.
- **Runtime environment** lists the exact Qiskit and Aer versions.

---

## Part 7 — Closing (30 seconds)

> "To summarise: we built a 30-task quantum benchmark with semantic correctness tests, safely executed LLM code in an isolated container, classified 18 failure types, and measured how much test-driven feedback improves correctness on held-out tests. Limitations: small task set, possible training-data contamination, and simulator-only execution."

---

## Troubleshooting during the demo

| Symptom | Fix |
|---|---|
| Badge says **Backend offline** | The start window was closed. Run `scripts\start.ps1` again. |
| *"Docker Desktop is not running"* | Start Docker Desktop, wait for *Engine running*, retry. |
| *"ollama connection failed or timed out"* | Start Ollama from the Start menu. The first request after a restart takes about 15 s. |
| *"Execution unavailable"* while using the mock | Mock code is trusted, but **edited** code needs Docker. Undo the edit or start Docker. |
| Charts empty | Check the filters: **Live providers** vs. **Offline demonstration**, and the repair mode. |
| Port 8000/5173 in use | An old instance is running. Close it (see README → Troubleshooting). |

## Honesty rules for the presentation

- Mock results are labelled *Offline demonstration — simulated LLM responses*. **Never present them as real model performance.**
- Quote numbers only from completed real runs, and say which model, how many tasks and how many generations.
- One model on 30 tasks is a small study. Present the results as indicative, not definitive.

See also: [Presentation content](PRESENTATION_CONTENT.md) · [Viva questions](VIVA_QUESTIONS.md) · [Results template](RESULTS_TEMPLATE.md)
