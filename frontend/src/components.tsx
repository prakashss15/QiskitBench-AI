import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  Activity,
  Box,
  ChartNoAxesCombined,
  Inbox,
  LoaderCircle,
} from "lucide-react";
import {
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { fmt, show, type Entry } from "./api";
export function Empty({
  children,
  icon = "inbox",
}: {
  children: ReactNode;
  icon?: string;
}) {
  const Icon =
    icon === "chart" ? ChartNoAxesCombined : icon === "box" ? Box : Inbox;
  return (
    <div className="empty">
      <Icon size={25} />
      <span>{children}</span>
    </div>
  );
}
export function Panel({
  title,
  aside,
  children,
}: {
  title: string;
  aside?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <header>
        <h2>{title}</h2>
        {aside}
      </header>
      {children}
    </section>
  );
}
export function Notice({ message }: { message: string }) {
  return message ? (
    <p role="alert" className="notice">
      {message}
    </p>
  ) : null;
}
export function Loading() {
  return (
    <p className="loading">
      <LoaderCircle size={16} className="spin" />
      Loading workspace data…
    </p>
  );
}
export function Status({ value }: { value: string }) {
  return <span className={"status " + value.toLowerCase()}>{value}</span>;
}
export function Field({
  name,
  children,
}: {
  name: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{name}</span>
      {children}
    </label>
  );
}
export function Title({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-title">
      <div>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}
export function Metrics({ items }: { items: [string, string, ReactNode?][] }) {
  return (
    <div className="metrics">
      {items.map(([label, val, icon]) => (
        <article key={label}>
          <div className="metric-label">
            {icon || <Activity size={15} />} {label}
          </div>
          <strong>{val}</strong>
        </article>
      ))}
    </div>
  );
}
const colors = [
  "#a193ff",
  "#59d6e7",
  "#f3bc76",
  "#72d5aa",
  "#dc90d7",
  "#69a6f4",
];
type Series = { key: string; label: string };
export function Chart({
  rows,
  series,
  unit = "",
  pie = false,
}: {
  rows: Entry[];
  series: Series[];
  unit?: string;
  pie?: boolean;
}) {
  if (
    !rows.some((r) =>
      series.some(
        (s) => typeof r[s.key] === "number" && Number.isFinite(r[s.key]),
      ),
    )
  )
    return <Empty icon="chart">No measured results yet</Empty>;
  const tooltip = {
    backgroundColor: "#181e2a",
    border: "1px solid #3c4457",
    borderRadius: 8,
    color: "#eeeeff",
  };
  return (
    <div
      className="chart"
      role="img"
      aria-label={
        series.map((s) => s.label).join(" and ") +
        " by " +
        rows.map((r) => r.name).join(", ")
      }
    >
      <ResponsiveContainer width="100%" height="100%">
        {pie ? (
          <PieChart>
            <Pie
              isAnimationActive={false}
              data={rows}
              dataKey={series[0].key}
              nameKey="name"
              innerRadius="42%"
              outerRadius="70%"
            >
              {rows.map((r, i) => (
                <Cell key={r.name} fill={colors[i % colors.length]} />
              ))}
            </Pie>
            <Legend />
            <Tooltip contentStyle={tooltip} />
          </PieChart>
        ) : (
          <BarChart
            data={rows}
            margin={{ top: 8, right: 12, bottom: 8, left: 0 }}
          >
            <CartesianGrid
              stroke="#2a3040"
              vertical={false}
              strokeDasharray="3 5"
            />
            <XAxis
              dataKey="name"
              stroke="#959db3"
              tick={{ fontSize: 12 }}
              interval="preserveStartEnd"
            />
            <YAxis
              stroke="#959db3"
              width={50}
              unit={unit}
              tick={{ fontSize: 12 }}
              domain={unit === "%" ? [0, 100] : [0, "auto"]}
            />
            <Tooltip
              contentStyle={tooltip}
              itemStyle={{ color: "#fff" }}
              cursor={{ fill: "#ffffff09" }}
            />
            <Legend />
            {series.map((s, i) => (
              <Bar
                isAnimationActive={false}
                key={s.key}
                dataKey={s.key}
                name={s.label}
                fill={colors[i % colors.length]}
                radius={[4, 4, 0, 0]}
                maxBarSize={48}
              />
            ))}
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}
export function Tests({ result }: { result?: Entry }) {
  if (!result) return <Empty>Execute a circuit to view test results</Empty>;
  return (
    <>
      <div className="test-summary">
        <Status value={result.passed ? "Passed" : "Failed"} />
        <span>{result.category || "Quantum correctness"}</span>
      </div>
      <Notice message={result.error || ""} />
      {(result.tests ?? []).map((t: Entry, i: number) => (
        <details className="test" key={i}>
          <summary>
            <span>{t.name ?? "Test " + (i + 1)}</span>
            <Status value={t.passed ? "Passed" : "Failed"} />
          </summary>
          <pre>{show(t)}</pre>
        </details>
      ))}
    </>
  );
}
export function Wave() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const draw = () => {
      const { width: w, height: h } = el.getBoundingClientRect();
      const d = Math.min(devicePixelRatio, 2);
      el.width = w * d;
      el.height = h * d;
      const ctx = el.getContext("2d");
      if (!ctx) return;
      ctx.scale(d, d);
      ctx.clearRect(0, 0, w, h);
      for (let k = 0; k < 68; k++) {
        const t = k / 67;
        const grad = ctx.createLinearGradient(0, 0, w, h);
        grad.addColorStop(0, "rgba(142,112,244,0)");
        grad.addColorStop(0.34, "rgba(145,118,251,.58)");
        grad.addColorStop(0.62, "rgba(161,153,255,.85)");
        grad.addColorStop(1, "rgba(73,213,234,.78)");
        ctx.strokeStyle = grad;
        ctx.lineWidth = 0.72;
        ctx.beginPath();
        for (let i = 0; i <= 280; i++) {
          const s = i / 280;
          const x = s * w;
          const y =
            h *
            (0.52 +
              0.25 * Math.sin(s * 8.8 - 1 + t * 3.7) +
              0.15 * Math.cos(s * 5.3 + t * 4.2) +
              (t - 0.5) * 0.42);
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    };
    const obs = new ResizeObserver(draw);
    obs.observe(el);
    draw();
    return () => obs.disconnect();
  }, []);
  return <canvas className="wave" aria-hidden="true" ref={ref} />;
}
export const correctness = [
  { key: "initial_rate", label: "Initial correctness" },
  { key: "final_rate", label: "Final correctness" },
];
export const ms = (v: unknown) =>
  typeof v === "number" ? fmt(v, 3) + " s" : "—";

/** Model picker: a dropdown of known models (e.g. installed Ollama models)
 *  with an "Other…" option for typing any identifier. */
export function ModelInput({
  value,
  options = [],
  onChange,
  required,
}: {
  value: string;
  options?: string[];
  onChange: (v: string) => void;
  required?: boolean;
}) {
  const [custom, setCustom] = useState(false);
  if (!options.length || custom || (value && !options.includes(value)))
    return (
      <div className="model-input">
        <input
          required={required}
          value={value}
          placeholder="Model identifier"
          onChange={(e) => onChange(e.target.value)}
        />
        {options.length > 0 && (
          <button
            type="button"
            onClick={() => {
              setCustom(false);
              onChange(options[0]);
            }}
          >
            List
          </button>
        )}
      </div>
    );
  return (
    <select
      value={value}
      onChange={(e) =>
        e.target.value === "__other__"
          ? (setCustom(true), onChange(""))
          : onChange(e.target.value)
      }
    >
      {!value && <option value="">Select a model</option>}
      {options.map((m) => (
        <option key={m} value={m}>
          {m}
        </option>
      ))}
      <option value="__other__">Other (type a name)…</option>
    </select>
  );
}
