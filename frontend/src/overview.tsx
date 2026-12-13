import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Activity,
  Atom,
  BookOpen,
  Braces,
  CheckCheck,
  Cpu,
  GitPullRequest,
  Layers3,
  Wrench,
  Play,
  Plus,
  Workflow,
} from "lucide-react";
import { api, useData, date, fmt, pct, type Run, type Entry } from "./api";
import {
  Chart,
  correctness,
  Empty,
  Field,
  Loading,
  Metrics,
  Notice,
  Panel,
  Status,
  Title,
  Wave,
  ms,
} from "./components";
import { useWorkspace, Source, demoLabel } from "./workspace";
export function RunTable({ rows }: { rows: Run[] }) {
  return rows.length ? (
    <div className="overflow">
      <table>
        <thead>
          <tr>
            <th>Experiment</th>
            <th>Provider / model</th>
            <th>Status</th>
            <th>Progress</th>
            <th>Started</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>
                <Link to={"/history/" + r.id}>{String(r.id).slice(0, 12)}</Link>
              </td>
              <td>
                {(r.settings?.models ?? [])
                  .map((m: Entry) => m.provider + " / " + m.model)
                  .join(", ")}
              </td>
              <td>
                <Status value={r.status} />
              </td>
              <td>
                {r.completed} / {r.total}
              </td>
              <td>{date(r.created)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>No experiments recorded</Empty>
  );
}
export function Dashboard() {
  const { tasks, source, tick, toast, setSource, setMode, filter } =
      useWorkspace(),
    nav = useNavigate();
  const summary = useData<Entry>("analytics/summary?" + filter, tick),
    runs = useData<Run[]>("benchmarks", tick);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const s = summary.data ?? {},
    m = s.metrics ?? {};
  async function demo() {
    setBusy(true);
    setError("");
    try {
      const r = await api("benchmarks", {
        task_ids: ["bell"],
        models: [{ provider: "mock", model: "demo-v1" }],
        runs: 1,
        modes: ["C"],
        max_repairs: 3,
        strategy: "structured",
        temperature: 0,
        shots: 1024,
        seed: 42,
      });
      setSource("mock");
      setMode("C");
      toast("Offline demonstration started");
      nav("/history/" + r.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Title
        title="Research overview"
        action={
          <Link className="primary" to="/benchmarks">
            <Plus size={17} />
            New benchmark
          </Link>
        }
      />
      <section className="hero">
        <Wave />
        <div className="hero-content">
          <div className="hero-tag">
            <Atom size={15} />
            Qiskit Aer
          </div>
          <h2>Quantum benchmark lab</h2>
          <p>LLM-Powered Quantum Code Evaluation and Automated Repair</p>
          <button className="bright" disabled={busy} onClick={demo}>
            <Play size={14} />
            {busy ? "Starting…" : "Run offline demo"}
          </button>
        </div>
      </section>
      <Notice message={error || summary.error || runs.error} />
      <div className="section-title">
        <h2>Experiment metrics</h2>
        <Source />
      </div>
      {source === "mock" && <p className="source-note">{demoLabel}</p>}
      <Metrics
        items={[
          ["Benchmark tasks", fmt(tasks.length), <BookOpen size={16} />],
          ["Generated programs", fmt(m.generated), <Braces size={16} />],
          ["Initial correctness", pct(m.initial_rate), <Activity size={16} />],
          ["Final correctness", pct(m.final_rate), <CheckCheck size={16} />],
          ["Repair success", pct(m.repair_rate), <Wrench size={16} />],
          ["Models evaluated", fmt(m.models_evaluated), <Layers3 size={16} />],
        ]}
      />
      <div className="grid-two">
        <Panel title="Correctness by model" aside={<Workflow size={17} />}>
          <Chart rows={s.models ?? []} series={correctness} unit="%" />
          <div className="panel-foot">
            Models evaluated <b>{fmt(m.models_evaluated)}</b>
          </div>
        </Panel>
        <Panel
          title="Failure distribution"
          aside={<GitPullRequest size={17} />}
        >
          <Chart
            rows={s.failures ?? []}
            series={[{ key: "count", label: "Failures" }]}
            pie
          />
          <div className="panel-foot">
            Repair success <b>{pct(m.repair_rate)}</b>
          </div>
        </Panel>
      </div>
      <Panel
        title="Recent experiments"
        aside={<Link to="/history">View history</Link>}
      >
        <RunTable rows={(runs.data ?? []).slice(0, 5)} />
      </Panel>
    </>
  );
}
export function Library() {
  const { tasks, loading, taskError, setDraft, prefs } = useWorkspace();
  const { id } = useParams();
  const nav = useNavigate();
  const [search, setSearch] = useState(""),
    [difficulty, setDifficulty] = useState(""),
    [cat, setCat] = useState("");
  const t = tasks.find((t) => t.id === id);
  if (id)
    return (
      <>
        <Link className="back" to="/tasks">
          Task library
        </Link>
        {loading && !t ? (
          <Loading />
        ) : !t ? (
          <Notice message={taskError || "Task unavailable"} />
        ) : (
          <>
            <Title title={t.title} description={t.description} />
            <div className="task-meta">
              <Status value={t.difficulty} />
              <span>{t.category}</span>
              <span>{t.qubits} qubits</span>
            </div>
            <Panel title="Task specification">
              <dl>
                <dt>Required function</dt>
                <dd>
                  <code>{t.signature}</code>
                </dd>
                <dt>Expected behavior</dt>
                <dd>{t.expected}</dd>
                <dt>Quantum concept</dt>
                <dd>{t.concept}</dd>
              </dl>
            </Panel>
            <Panel title="Public test requirements">
              <ul>
                {Array.isArray(t.public_tests) &&
                  t.public_tests.map((v: string) => <li key={v}>{v}</li>)}
              </ul>
            </Panel>
            <button
              className="primary"
              onClick={() => {
                setDraft({
                  task_id: t.id,
                  code: "",
                  provider: prefs.provider,
                  model: prefs.model,
                });
                nav("/playground");
              }}
            >
              <Braces size={16} />
              Generate code
            </button>
          </>
        )}
      </>
    );
  const filtered = tasks.filter(
    (t) =>
      (!difficulty || t.difficulty === difficulty) &&
      (!cat || t.category === cat) &&
      (t.title + " " + t.id).toLowerCase().includes(search.toLowerCase()),
  );
  return (
    <>
      <Title
        title="Quantum task library"
        description="Explore circuit specifications and public correctness requirements."
      />
      <div className="filter">
        <Field name="Search tasks">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by title or ID"
          />
        </Field>
        <Field name="Difficulty">
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
          >
            <option value="">All levels</option>
            {["Easy", "Medium", "Hard"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </Field>
        <Field name="Algorithm category">
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option value="">All categories</option>
            {[...new Set(tasks.map((t) => t.category))].sort().map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </Field>
      </div>
      <Notice message={taskError} />
      {loading ? (
        <Loading />
      ) : (
        <div className="task-grid">
          {filtered.map((t) => (
            <Link className="task-card" key={t.id} to={"/tasks/" + t.id}>
              <div>
                <Cpu size={21} />
                <Status value={t.difficulty} />
              </div>
              <h2>{t.title}</h2>
              <p>{t.description}</p>
              <small>
                {t.category} · {t.qubits} qubits
              </small>
            </Link>
          ))}
        </div>
      )}
      {!loading && !filtered.length && <Empty>No matching quantum tasks</Empty>}
    </>
  );
}
export function Analysis() {
  const { source, tick, filter } = useWorkspace();
  const summary = useData<Entry>("analytics/summary?" + filter, tick);
  const s = summary.data ?? {},
    models = s.models ?? [];
  function chart(
    label: string,
    rows: Entry[],
    series: { key: string; label: string }[],
    unit = "",
    pie = false,
  ) {
    return (
      <Panel key={label} title={label}>
        <Chart {...{ rows, series, unit, pie }} />
      </Panel>
    );
  }
  return (
    <>
      <Title title="Model comparison" action={<Source />} />
      {source === "mock" && <p className="source-note">{demoLabel}</p>}
      <Notice message={summary.error} />
      <>
        <Panel title="Evaluation measures">
          <div className="measure-grid">
            {[
              ["Initial Pass@1", pct(s.metrics?.pass_at_1)],
              ...Object.entries(s.metrics?.pass_at_k ?? {})
                .filter(([k]) => k !== "1")
                .map(([k, v]) => ["Initial Pass@" + k, pct(v)]),
              [
                "Initial 95% Wilson interval",
                s.metrics?.initial_ci95
                  ?.map((v: number) => pct(v))
                  .join(" to ") || "N/A",
              ],
              [
                "Absolute improvement",
                typeof s.metrics?.improvement_pp === "number"
                  ? fmt(s.metrics.improvement_pp) + " pp"
                  : "N/A",
              ],
              ["Syntax validity", pct(s.metrics?.syntax_rate)],
              ["Execution success", pct(s.metrics?.execution_rate)],
              ["Public correctness", pct(s.metrics?.functional_rate)],
              ["Held-out pass rate", pct(s.metrics?.held_out_rate)],
              ["Reported tokens", fmt(s.metrics?.tokens)],
              ["Estimated cost (USD)", fmt(s.metrics?.cost, 5)],
              ["Provider errors", fmt(s.metrics?.provider_errors)],
            ].map(([name, val]) => (
              <div key={name}>
                <small>{name}</small>
                <b>{val}</b>
              </div>
            ))}
          </div>
        </Panel>
        <Panel title="Model performance">
          <div className="overflow">
            <table>
              <thead>
                <tr>
                  {[
                    "Model",
                    "Initial",
                    "Final",
                    "Repair success",
                    "Generation",
                    "Execution",
                    "Mean repairs",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {models.map((m: Entry) => (
                  <tr key={m.name}>
                    <td>{m.name}</td>
                    <td>{pct(m.initial_rate)}</td>
                    <td>{pct(m.final_rate)}</td>
                    <td>{pct(m.repair_rate)}</td>
                    <td>{ms(m.generation_latency)}</td>
                    <td>{ms(m.execution_latency)}</td>
                    <td>{fmt(m.avg_repairs)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!models.length && <Empty>No measured models yet</Empty>}
          </div>
        </Panel>
        <div className="grid-two">
          {chart("Correctness by model", models, correctness, "%")}
          {chart(
            "Correctness by difficulty",
            s.difficulties ?? [],
            correctness,
            "%",
          )}
          {chart("Average latency by model", models, [
            { key: "generation_latency", label: "Generation (s)" },
            { key: "execution_latency", label: "Execution (s)" },
            { key: "repair_latency", label: "Repair (s)" },
          ])}
          {chart("Circuit complexity", models, [
            { key: "avg_depth", label: "Depth (layers)" },
            { key: "avg_gates", label: "Operations" },
          ])}
          {chart(
            "Algorithm success rate",
            s.algorithms ?? [],
            correctness,
            "%",
          )}
          {chart("Successful repairs by iteration", s.iterations ?? [], [
            { key: "count", label: "Programs" },
          ])}
        </div>
      </>
    </>
  );
}
