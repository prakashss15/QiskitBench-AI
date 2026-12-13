import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Download, Play, Plus, Save, Trash2, X } from "lucide-react";
import {
  api,
  date,
  fmt,
  isActive,
  show,
  useData,
  type Entry,
  type Run,
} from "./api";
import {
  Empty,
  Field,
  Loading,
  ModelInput,
  Notice,
  Panel,
  Status,
  Tests,
  Title,
} from "./components";
import { useWorkspace, demoLabel } from "./workspace";
import { RunTable } from "./overview";
export function Benchmark() {
  const { tasks, providers, prefs, toast, reload } = useWorkspace(),
    nav = useNavigate();
  const [models, setModels] = useState([
    { provider: prefs.provider, model: prefs.model },
  ]);
  const [ids, setIds] = useState<string[]>([]),
    [diff, setDiff] = useState(""),
    [cat, setCat] = useState(""),
    [modes, setModes] = useState(["A", "B", "C"]),
    [runs, setRuns] = useState(3),
    [max, setMax] = useState(3),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const visible = tasks.filter(
    (t) => (!diff || t.difficulty === diff) && (!cat || t.category === cat),
  );
  const selected = ids.filter((id) => visible.some((t) => t.id === id));
  function updateModel(i: number, m: { provider: string; model: string }) {
    setModels(models.map((p, j) => (i === j ? m : p)));
  }
  async function start() {
    setBusy(true);
    setError("");
    try {
      const r = await api("benchmarks", {
        task_ids: selected,
        models,
        runs,
        modes,
        // Fixed experimental settings for every benchmark.
        strategy: "structured",
        temperature: 0.2,
        shots: 1024,
        seed: 42,
        max_repairs: max,
      });
      reload();
      toast("Benchmark queued");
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
        title="Benchmark runner"
        description="Compare feedback strategies using paired initial programs."
      />
      <Panel title="Models">
        <div>
          {models.map((m, i) => (
            <div key={i} className="model-row">
              <Field name="Provider">
                <select
                  value={m.provider}
                  onChange={(e) =>
                    updateModel(i, {
                      provider: e.target.value,
                      model:
                        providers.find((p) => p.name === e.target.value)
                          ?.model ?? "",
                    })
                  }
                >
                  {providers.map((p) => (
                    <option key={p.name}>{p.name}</option>
                  ))}
                </select>
              </Field>
              <Field name="Model identifier">
                <ModelInput
                  value={m.model}
                  options={
                    providers.find((p) => p.name === m.provider)?.models ?? []
                  }
                  onChange={(model) => updateModel(i, { ...m, model })}
                />
              </Field>
              {models.length > 1 && (
                <button
                  aria-label="Remove model"
                  onClick={() => setModels(models.filter((_, j) => i !== j))}
                >
                  <Trash2 size={16} />
                </button>
              )}
            </div>
          ))}
        </div>
        <button
          onClick={() => {
            // Suggest the next installed model of the same provider not yet listed.
            const last = models[models.length - 1] ?? prefs;
            const known =
              providers.find((p) => p.name === last.provider)?.models ?? [];
            const next =
              known.find((k) => !models.some((m) => m.model === k)) ?? "";
            setModels([...models, { provider: last.provider, model: next }]);
          }}
        >
          <Plus size={15} />
          Add model
        </button>
        {models.some((m) => m.provider === "mock") && (
          <p className="source-note">{demoLabel}</p>
        )}
      </Panel>
      <Panel
        title="Benchmark tasks"
        aside={<small>{selected.length} selected</small>}
      >
        <div className="filter">
          <Field name="Difficulty">
            <select value={diff} onChange={(e) => setDiff(e.target.value)}>
              <option value="">All levels</option>
              {["Easy", "Medium", "Hard"].map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </Field>
          <Field name="Algorithm category">
            <select value={cat} onChange={(e) => setCat(e.target.value)}>
              <option value="">All categories</option>
              {[...new Set(tasks.map((t) => t.category))].sort().map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </Field>
          <button
            onClick={() =>
              setIds(
                selected.length === visible.length
                  ? []
                  : visible.map((t) => t.id),
              )
            }
          >
            {selected.length === visible.length && visible.length
              ? "Clear selection"
              : "Select visible tasks"}
          </button>
        </div>
        <div className="checks">
          {visible.map((t) => (
            <label key={t.id}>
              <input
                type="checkbox"
                checked={ids.includes(t.id)}
                onChange={(e) =>
                  setIds(
                    e.target.checked
                      ? [...ids, t.id]
                      : ids.filter((i) => i !== t.id),
                  )
                }
              />
              {t.title}
            </label>
          ))}
        </div>
      </Panel>
      <Panel title="Experiment settings">
        <div className="form-grid">
          <Field name="Independent generations">
            <input
              type="number"
              min="1"
              value={runs}
              onChange={(e) => setRuns(+e.target.value)}
            />
          </Field>
          <Field name="Maximum repair attempts">
            <input
              type="number"
              min="0"
              value={max}
              onChange={(e) => setMax(+e.target.value)}
            />
          </Field>
        </div>
        <div className="checks">
          {[
            "A · No repair",
            "B · Runtime feedback",
            "C · Structured test feedback",
          ].map((s) => (
            <label key={s}>
              <input
                type="checkbox"
                checked={modes.includes(s[0])}
                onChange={(e) =>
                  setModes(
                    e.target.checked
                      ? [...modes, s[0]]
                      : modes.filter((m) => m !== s[0]),
                  )
                }
              />
              {s}
            </label>
          ))}
        </div>
      </Panel>
      <Notice message={error} />
      <button
        disabled={
          busy ||
          !selected.length ||
          !modes.length ||
          models.some((m) => !m.model.trim())
        }
        className="primary"
        onClick={start}
      >
        <Play size={15} />
        {busy ? "Submitting…" : "Start benchmark"}
      </button>
    </>
  );
}
function ExportLinks({ id }: { id: string }) {
  return (
    <div className="actions">
      {["csv", "json", "report", "png"].map((f) => (
        <a
          key={f}
          className="btn"
          download
          href={"/api/export/" + encodeURIComponent(id) + "?format=" + f}
        >
          <Download size={15} />
          {f === "report" ? "Summary report" : f.toUpperCase()}
        </a>
      ))}
    </div>
  );
}
function Detail({ id }: { id: string }) {
  const [tick, setTick] = useState(0),
    run = useData<Run>("benchmarks/" + encodeURIComponent(id), tick);
  const [error, setError] = useState(""),
    [cancelling, setCancelling] = useState(false);
  const { toast } = useWorkspace();
  const r = run.data;
  const active = !!r && isActive(r.status);
  const [live, setLive] = useState<Entry | null>(null);
  // Live progress over Server-Sent Events; refetch rows when progress changes.
  // Falls back to polling if the browser or proxy cannot hold the stream.
  useEffect(() => {
    if (!active) return;
    if (typeof EventSource === "undefined") {
      const timer = setInterval(() => setTick((v) => v + 1), 1500);
      return () => clearInterval(timer);
    }
    const source = new EventSource(
      "/api/benchmarks/" + encodeURIComponent(id) + "/events",
    );
    let fallback: ReturnType<typeof setInterval> | undefined;
    source.addEventListener("progress", (e) => {
      setLive(JSON.parse((e as MessageEvent).data));
      setTick((v) => v + 1);
    });
    source.addEventListener("done", () => {
      source.close();
      setTick((v) => v + 1);
    });
    source.onerror = () => {
      source.close();
      fallback ??= setInterval(() => setTick((v) => v + 1), 1500);
    };
    return () => {
      source.close();
      if (fallback) clearInterval(fallback);
    };
  }, [active, id]);
  async function cancel() {
    setCancelling(true);
    try {
      await api("benchmarks/" + id + "/cancel", {});
      toast("Cancellation requested");
      setTick((v) => v + 1);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setCancelling(false);
    }
  }
  if (!r) return run.error ? <Notice message={run.error} /> : <Loading />;
  return (
    <>
      <Link className="back" to="/history">
        Experiment history
      </Link>
      <Title
        title="Experiment detail"
        description={id}
        action={<Status value={r.status} />}
      />
      {(r.settings?.models ?? []).some((m: Entry) => m.provider === "mock") && (
        <p className="source-note">{demoLabel}</p>
      )}
      <Panel
        title="Run progress"
        aside={
          <b style={{ whiteSpace: "nowrap" }}>
            {live?.completed ?? r.completed} / {r.total}
            {active && <small> · live</small>}
          </b>
        }
      >
        <progress
          value={live?.completed ?? r.completed}
          max={Math.max(1, r.total)}
        />
        <div className="actions">
          {isActive(r.status) && (
            <button disabled={cancelling} onClick={cancel}>
              <X size={15} />
              Cancel benchmark
            </button>
          )}
        </div>
        <Notice
          message={
            error ||
            r.settings?.error ||
            ("error" in r ? String(r.error || "") : "")
          }
        />
      </Panel>
      <Panel title="Task-level results">
        {(r.rows ?? []).length === 0 ? (
          <Empty>Waiting for completed evaluations</Empty>
        ) : (
          r.rows!.map((row, i) => (
            <details
              className="test"
              key={i}
              open={r.rows?.length === 1 || undefined}
            >
              <summary>
                <span>
                  {row.task_id} · {row.model} · Mode {row.mode} · Sample{" "}
                  {row.sample}
                </span>
                <Status
                  value={
                    row.error
                      ? "Error"
                      : row.final_held?.passed && row.final?.passed
                        ? "Passed"
                        : "Failed"
                  }
                />
              </summary>
              <Notice message={row.error ?? ""} />
              <div className="test-summary">
                <span>Held-out baseline</span>
                <Status
                  value={row.initial_held?.passed ? "Passed" : "Failed"}
                />
                <span>After repair</span>
                <Status value={row.final_held?.passed ? "Passed" : "Failed"} />
              </div>
              <details>
                <summary>Original code and tests</summary>
                <pre>{row.generation?.code}</pre>
                <Tests result={row.initial} />
              </details>
              {(row.attempts ?? []).slice(1).map((a: Entry, j: number) => (
                <details key={j}>
                  <summary>Attempt {a.attempt ?? j + 1}</summary>
                  <pre>{a.code}</pre>
                  <Tests result={a.result} />
                </details>
              ))}
              {row.final?.simulation?.counts && (
                <details>
                  <summary>Final measurement counts</summary>
                  <pre>{show(row.final.simulation.counts)}</pre>
                </details>
              )}
            </details>
          ))
        )}
      </Panel>
      <Panel title="Experiment configuration">
        <details>
          <summary>Show settings and package versions</summary>
          <pre>{show(r.settings)}</pre>
        </details>
      </Panel>
      <Panel title="Export results">
        <ExportLinks id={id} />
      </Panel>
    </>
  );
}
export function HistoryPage() {
  const { id } = useParams();
  const { tick } = useWorkspace();
  const runs = useData<Run[]>("benchmarks", tick),
    [q, setQ] = useState(""),
    [status, setStatus] = useState("");
  if (id) return <Detail key={id} id={id} />;
  const rows = runs.data ?? [];
  const filtered = rows.filter(
    (r) =>
      (!status || r.status === status) &&
      [r.id, ...(r.settings?.models ?? []).map((m: Entry) => m.model)]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <>
      <Title
        title="Experiment history"
        action={
          <Link className="primary" to="/benchmarks">
            <Plus size={16} />
            New benchmark
          </Link>
        }
      />
      <div className="filter">
        <Field name="Search experiments">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Run ID or model"
          />
        </Field>
        <Field name="Status">
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {[...new Set(rows.map((r) => r.status))].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </Field>
      </div>
      <Notice message={runs.error} />
      <Panel title="Saved experiments">
        {runs.loading ? <Loading /> : <RunTable rows={filtered} />}
      </Panel>
    </>
  );
}
export function Reports() {
  const { tick, health, providers, prefs, setPrefs, toast } = useWorkspace();
  const runs = useData<Run[]>("benchmarks", tick),
    [id, setId] = useState("");
  const [form, setForm] = useState(prefs);
  const selected = id || runs.data?.[0]?.id;
  return (
    <>
      <Title
        title="Reports & settings"
        description="Export recorded experiments and configure local workspace defaults."
      />
      <Panel title="Experiment exports">
        <Field name="Saved experiment">
          <select
            value={selected ?? ""}
            onChange={(e) => setId(e.target.value)}
          >
            {!runs.data?.length && (
              <option value="">No saved experiments</option>
            )}
            {runs.data?.map((r) => (
              <option key={r.id} value={r.id}>
                {r.id} · {date(r.created)}
              </option>
            ))}
          </select>
        </Field>
        {selected && <ExportLinks id={selected} />}
      </Panel>
      <Panel title="Workspace defaults">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPrefs(form);
            toast("Workspace defaults saved");
          }}
        >
          <div className="form-grid">
            <Field name="Default provider">
              <select
                value={form.provider}
                onChange={(e) =>
                  setForm({
                    ...form,
                    provider: e.target.value,
                    model:
                      providers.find((p) => p.name === e.target.value)?.model ??
                      "",
                  })
                }
              >
                {providers.map((p) => (
                  <option key={p.name}>{p.name}</option>
                ))}
              </select>
            </Field>
            <Field name="Model identifier">
              <ModelInput
                required
                value={form.model}
                options={
                  providers.find((p) => p.name === form.provider)?.models ?? []
                }
                onChange={(model) => setForm({ ...form, model })}
              />
            </Field>
            <Field name="Simulation model">
              <select
                value={String(form.noise)}
                onChange={(e) =>
                  setForm({ ...form, noise: e.target.value === "true" })
                }
              >
                <option value="false">Ideal</option>
                <option value="true">Noisy</option>
              </select>
            </Field>
          </div>
          <button className="primary">
            <Save size={15} />
            Save defaults
          </button>
        </form>
      </Panel>
      <div className="grid-two">
        <Panel title="Provider connections">
          <p className="source-note">
            Manage endpoint URLs and credentials in the backend environment.
          </p>
          {providers.map((p) => (
            <div className="pair" key={p.name}>
              <b>{p.name}</b>
              <Status value={p.configured ? "Configured" : "Unconfigured"} />
            </div>
          ))}
        </Panel>
        <Panel title="Runtime environment">
          <div className="pair">
            <b>Application version</b>
            <code>{health?.version ?? "N/A"}</code>
          </div>
          <div className="pair">
            <b>Container worker</b>
            <span>
              {health?.docker_enabled ? "Enabled" : "Trusted circuits only"}
            </span>
          </div>
          {Object.entries(health?.versions ?? {}).map(([k, v]) => (
            <div className="pair" key={k}>
              <b>{k}</b>
              <code>{String(v)}</code>
            </div>
          ))}
        </Panel>
      </div>
    </>
  );
}
