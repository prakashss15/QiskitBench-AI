import { useState, lazy, Suspense } from "react";
import { Code2, Play, Wrench } from "lucide-react";
import { api, fmt, show, type Entry } from "./api";
import {
  Chart,
  Empty,
  Field,
  Loading,
  Metrics,
  ms,
  Notice,
  Panel,
  Status,
  Tests,
  Title,
  ModelInput,
} from "./components";
import { demoLabel, useWorkspace } from "./workspace";
const Editor = lazy(() =>
  import("./Editor").then((m) => ({ default: m.CodeEditor })),
);
const Diff = lazy(() =>
  import("./Editor").then((m) => ({ default: m.CodeDiff })),
);
function Bloch({ v }: { v: number[] }) {
  const [x, y, z] = v;
  return (
    <div className="bloch">
      <svg
        role="img"
        aria-label={"Bloch vector " + v.join(", ")}
        viewBox="0 0 220 190"
      >
        <g stroke="#475373" fill="none">
          <circle cx="105" cy="95" r="66" />
          <ellipse cx="105" cy="95" rx="66" ry="22" />
          <path d="M105 18v152 M28 95h158 M67 121l79-52" />
        </g>
        <g fill="#c1cbe2" fontSize="12">
          <text x="109" y="20">
            z
          </text>
          <text x="186" y="99">
            x
          </text>
          <text x="147" y="67">
            y
          </text>
        </g>
        <line
          x1="105"
          y1="95"
          x2={105 + 60 * x + 32 * y}
          y2={95 - 60 * z - 18 * y}
          stroke="#62dbd5"
          strokeWidth="3"
        />
        <circle
          cx={105 + 60 * x + 32 * y}
          cy={95 - 60 * z - 18 * y}
          r="4"
          fill="#62dbd5"
        />
      </svg>
      <code>({v.map((n) => fmt(n, 4)).join(", ")})</code>
    </div>
  );
}
export function Simulation({ sim }: { sim?: Entry }) {
  if (!sim?.counts)
    return (
      <Empty icon="box">Execute a circuit to inspect its simulation</Empty>
    );
  const dist = Object.keys({ ...sim.counts, ...sim.probabilities })
    .sort()
    .map((name) => ({
      name,
      count: sim.counts[name] ?? 0,
      prob: 100 * (sim.probabilities?.[name] ?? 0),
    }));
  return (
    <>
      <Metrics
        items={[
          ["Qubits", fmt(sim.qubits)],
          ["Classical bits", fmt(sim.classical_bits)],
          ["Circuit depth", fmt(sim.depth)],
          ["Circuit size", fmt(sim.size)],
        ]}
      />
      <Panel
        title="Quantum circuit"
        aside={<small>{ms(sim.simulation_time)}</small>}
      >
        <pre className="circuit">{sim.diagram}</pre>
      </Panel>
      <div className="grid-two">
        <Panel title="Measurement histogram">
          <Chart
            rows={dist}
            series={[{ key: "count", label: "Measured shots" }]}
          />
        </Panel>
        <Panel title="Basis probabilities">
          <Chart
            rows={dist}
            series={[{ key: "prob", label: "Probability" }]}
            unit="%"
          />
        </Panel>
        <Panel title="Gate counts">
          <Chart
            rows={Object.entries(sim.gate_counts ?? {}).map(
              ([name, count]) => ({ name, count }),
            )}
            series={[{ key: "count", label: "Operations" }]}
          />
        </Panel>
        {Array.isArray(sim.bloch) && (
          <Panel title="Bloch vector">
            <Bloch v={sim.bloch} />
          </Panel>
        )}
      </div>
      {sim.statevector && (
        <Panel title="Statevector amplitudes">
          <div className="overflow">
            <table>
              <thead>
                <tr>
                  <th>Basis state</th>
                  <th>Real</th>
                  <th>Imaginary</th>
                </tr>
              </thead>
              <tbody>
                {sim.statevector.map(([re, im]: number[], i: number) => (
                  <tr key={i}>
                    <td>
                      <code>{i.toString(2).padStart(sim.qubits, "0")}</code>
                    </td>
                    <td>{fmt(re, 6)}</td>
                    <td>{fmt(im, 6)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </>
  );
}
export default function Lab({ page }: { page: string }) {
  const { tasks, providers, draft, setDraft, prefs, toast } = useWorkspace();
  // Fixed experimental settings (not user-editable), so results stay comparable.
  const temp = 0.2,
    strategy = "structured",
    prompt = "",
    shots = 1024,
    seed = 42;
  const [noise, setNoise] = useState(prefs.noise),
    [mode, setMode] = useState("C"),
    [budget, setBudget] = useState(3);
  const [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [rep, setRep] = useState<Entry | null>(null);
  const task =
    tasks.find((t) => t.id === draft.task_id) ??
    tasks.find((t) => t.id === "bell") ??
    tasks[0];
  const options = {
    task_id: task?.id,
    provider: draft.provider,
    model: draft.model,
    temperature: temp,
    strategy,
    custom_prompt: prompt,
    shots,
    seed,
    noise,
  };
  function reset() {
    setRep(null);
    setError("");
  }
  async function action(type: string) {
    setBusy(type);
    setError("");
    try {
      if (type === "generate") {
        const g = await api("generate", {
          task_id: options.task_id,
          provider: options.provider,
          model: options.model,
          temperature: temp,
          seed,
          strategy,
          custom_prompt: prompt,
        });
        setDraft({
          ...draft,
          task_id: task.id,
          code: g.code,
          generation: g,
          result: undefined,
        });
        setRep(null);
        toast("Code generated");
      } else if (type === "execute") {
        const r = await api("execute", {
          task_id: task.id,
          code: draft.code,
          shots,
          seed,
          noise,
        });
        setDraft({ ...draft, task_id: task.id, result: r });
        toast(r.passed ? "Public tests passed" : "Execution results available");
      } else {
        const r = await api("repair", {
          ...options,
          code: draft.code,
          mode,
          max_repairs: budget,
        });
        setRep(r);
        toast("Repair evaluation finished");
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  const names: Record<string, string> = {
    playground: "Code generation playground",
    simulator: "Quantum circuit simulator",
    repair: "Automated repair lab",
  };
  const updates = (v: Entry) => {
    reset();
    setDraft({ ...draft, ...v, result: undefined, generation: undefined });
  };
  const attempts: Entry[] = rep?.attempts ?? [];
  return (
    <>
      <Title
        title={names[page]}
        description={
          page === "playground"
            ? "Generate a circuit and evaluate its quantum behavior."
            : page === "simulator"
              ? "Inspect circuit structure, amplitudes and sampled measurements."
              : "Inspect failure feedback and compare each repair with the original circuit."
        }
      />
      <Panel title="Circuit configuration">
        <fieldset disabled={!!busy}>
          <div className="form-grid">
            <Field name="Quantum task">
              <select
                value={task?.id ?? ""}
                onChange={(e) => updates({ task_id: e.target.value, code: "" })}
              >
                {tasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </Field>
            <Field name="LLM provider">
              <select
                value={draft.provider}
                onChange={(e) =>
                  updates({
                    provider: e.target.value,
                    model:
                      providers.find((p) => p.name === e.target.value)?.model ??
                      "",
                    code: "",
                  })
                }
              >
                {providers.map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field name="Model identifier">
              <ModelInput
                value={draft.model}
                options={
                  providers.find((p) => p.name === draft.provider)?.models ?? []
                }
                onChange={(model) => updates({ model, code: "" })}
              />
            </Field>
            {page !== "playground" && (
              <>
                <Field name="Noise">
                  <select
                    value={String(noise)}
                    onChange={(e) => setNoise(e.target.value === "true")}
                  >
                    <option value="false">Ideal simulation</option>
                    <option value="true">Noisy simulation</option>
                  </select>
                </Field>
              </>
            )}
            {page === "repair" && (
              <>
                <Field name="Repair feedback">
                  <select
                    value={mode}
                    onChange={(e) => setMode(e.target.value)}
                  >
                    <option value="B">B · Runtime errors</option>
                    <option value="C">C · Structured tests</option>
                  </select>
                </Field>
                <Field name="Maximum repairs">
                  <input
                    type="number"
                    min="0"
                    max="8"
                    value={budget}
                    onChange={(e) => setBudget(+e.target.value)}
                  />
                </Field>
              </>
            )}
          </div>
        </fieldset>
        {draft.provider === "mock" && (
          <p className="source-note">{demoLabel}</p>
        )}
        <div className="actions">
          <button
            disabled={!!busy || !task || !draft.model}
            onClick={() => action("generate")}
          >
            <Code2 size={16} />
            {busy === "generate" ? "Generating…" : "Generate code"}
          </button>
        </div>
      </Panel>
      <Notice message={error} />
      <Panel
        title={page === "repair" ? "Original program" : "Circuit program"}
        aside={<code>Python</code>}
      >
        <Suspense fallback={<Loading />}>
          <Editor
            code={draft.code}
            readOnly={!!busy}
            onChange={(code) => {
              if (code === draft.code) return;
              setRep(null);
              setDraft({
                ...draft,
                task_id: task?.id ?? "",
                code,
                generation: undefined,
                result: undefined,
              });
            }}
          />
        </Suspense>
        {draft.generation && (
          <div className="panel-foot">
            <span>Generation {ms(draft.generation.latency)}</span>
            <span>
              Syntax{" "}
              {draft.generation.validation?.syntax_valid === true
                ? "valid"
                : draft.generation.validation?.syntax_valid === false
                  ? "invalid"
                  : "unavailable"}
            </span>
          </div>
        )}
        <div className="actions">
          <button
            className="primary"
            disabled={!!busy || !draft.code.trim() || !task}
            onClick={() => action("execute")}
          >
            <Play size={15} />
            {busy === "execute" ? "Executing…" : "Execute and test"}
          </button>
          {page === "repair" && (
            <button
              disabled={!!busy || !draft.code.trim() || !task}
              onClick={() => action("repair")}
            >
              <Wrench size={16} />
              {busy === "repair" ? "Repairing…" : "Start repair"}
            </button>
          )}
        </div>
      </Panel>
      <Panel title="Public test results">
        <Tests
          result={
            draft.result ??
            (page === "repair" ? attempts[0]?.result : undefined)
          }
        />
      </Panel>
      {page === "simulator" && <Simulation sim={draft.result?.simulation} />}
      {page === "repair" && rep && (
        <>
          <Notice message={rep.error ?? ""} />
          <Panel
            title="Repair timeline"
            aside={
              <Status value={rep.held_out?.passed ? "Passed" : "Failed"} />
            }
          >
            {attempts.map((a, i) => (
              <details
                key={i}
                className="test"
                open={i === attempts.length - 1}
              >
                <summary>
                  {i === 0 ? "Original evaluation" : "Repair " + i} ·{" "}
                  {ms(a.latency)}
                </summary>
                <Tests result={a.result} />
              </details>
            ))}
            <p className="source-note">
              Final held-out evaluation ·{" "}
              {rep.held_out?.passed ? "passed" : "failed"}
            </p>
          </Panel>
          {attempts.length > 0 && (
            <Panel title="Original and final programs">
              <Suspense fallback={<Loading />}>
                <Diff
                  before={draft.code}
                  after={attempts.at(-1)?.code ?? draft.code}
                />
              </Suspense>
              <div className="actions">
                <button
                  onClick={() => {
                    const last = attempts.at(-1)!;
                    setDraft({
                      ...draft,
                      code: last.code,
                      result: last.result,
                    });
                    setRep(null);
                    toast("Final program loaded");
                  }}
                >
                  Use final program
                </button>
              </div>
            </Panel>
          )}
        </>
      )}
    </>
  );
}
