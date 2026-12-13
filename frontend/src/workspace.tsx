import {
  createContext,
  useContext,
  useState,
  useEffect,
  type ReactNode,
} from "react";
import { useData, type Entry, type Task, type Provider } from "./api";
type Defaults = {
  provider: string;
  model: string;
  shots: number;
  seed: number;
  noise: boolean;
};
const initial: Defaults = {
  provider: "mock",
  model: "demo-v1",
  shots: 1024,
  seed: 42,
  noise: false,
};
function defaults(): Defaults {
  try {
    return {
      ...initial,
      ...JSON.parse(localStorage.getItem("qbench.defaults") || "{}"),
    };
  } catch {
    return initial;
  }
}
function useWorkspaceValue() {
  const [tick, refresh] = useState(0);
  const [healthTick, ping] = useState(0);
  const [source, setSource] = useState<"mock" | "live">("mock");
  const [mode, setMode] = useState("C");
  const filter = "source=" + source + "&mode=" + mode;
  const tasks = useData<Task[]>("tasks", tick),
    providers = useData<Provider[]>("providers", tick),
    health = useData<Entry>("health", healthTick);
  const [prefs, setPrefs] = useState(defaults);
  useEffect(() => {
    localStorage.setItem("qbench.defaults", JSON.stringify(prefs));
  }, [prefs]);
  useEffect(() => {
    const id = setInterval(() => ping((v) => v + 1), 15000);
    return () => clearInterval(id);
  }, []);
  const [draft, setDraft] = useState<{
    task_id: string;
    code: string;
    provider: string;
    model: string;
    generation?: Entry;
    result?: Entry;
  }>({ task_id: "", code: "", provider: prefs.provider, model: prefs.model });
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (!message) return;
    const id = setTimeout(() => setMessage(""), 4000);
    return () => clearTimeout(id);
  }, [message]);
  return {
    tasks: tasks.data ?? [],
    providers: providers.data ?? [],
    health: health.data,
    healthError: health.error,
    taskError: tasks.error,
    loading: tasks.loading,
    prefs,
    setPrefs,
    draft,
    setDraft,
    source,
    setSource,
    mode,
    setMode,
    filter,
    tick,
    reload: () => refresh((v) => v + 1),
    message,
    toast: setMessage,
  };
}
const Context = createContext<ReturnType<typeof useWorkspaceValue> | null>(
  null,
);
export function Workspace({ children }: { children: ReactNode }) {
  const v = useWorkspaceValue();
  return <Context.Provider value={v}>{children}</Context.Provider>;
}
export function useWorkspace() {
  const v = useContext(Context);
  if (!v) throw Error("Workspace is unavailable");
  return v;
}
export function Source() {
  const { source, setSource, mode, setMode } = useWorkspace();
  return (
    <div className="analytics-filters">
      <select
        aria-label="Repair mode"
        value={mode}
        onChange={(e) => setMode(e.target.value)}
      >
        <option value="A">A - No repair</option>
        <option value="B">B - Runtime repair</option>
        <option value="C">C - Test-driven repair</option>
      </select>
      <select
        className="source"
        aria-label="Result source"
        value={source}
        onChange={(e) => setSource(e.target.value as "mock" | "live")}
      >
        <option value="mock">Offline demonstration</option>
        <option value="live">Live providers</option>
      </select>
    </div>
  );
}
export const demoLabel = "Offline demonstration — simulated LLM responses";
