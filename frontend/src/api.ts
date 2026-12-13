import { useEffect, useState } from "react";
export type Entry = Record<string, any>;
export type Task = {
  id: string;
  title: string;
  difficulty: string;
  category: string;
  description: string;
  signature: string;
  expected: string;
  qubits: number;
  concept?: string;
  public_tests?: unknown;
};
export type Provider = {
  name: string;
  model: string;
  configured: boolean;
  models?: string[];
};
export type Run = {
  id: string;
  status: string;
  completed: number;
  total: number;
  created: string;
  settings: Entry;
  rows?: Entry[];
};
export async function api<T = Entry>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (!res.ok) {
    const details = await res.json().catch(() => ({}));
    throw Error(
      typeof details.detail === "string"
        ? details.detail
        : JSON.stringify(details.detail ?? res.statusText),
    );
  }
  return res.json();
}
export function useData<T>(path: string, tick = 0) {
  const [state, set] = useState<{
    path: string;
    data: T | null;
    error: string;
    loading: boolean;
  }>({ path, data: null, error: "", loading: true });
  useEffect(() => {
    let active = true;
    set((s) => ({ ...s, loading: true, error: "" }));
    api<T>(path)
      .then((data) => active && set({ path, data, loading: false, error: "" }))
      .catch(
        (e) =>
          active &&
          set({ path, data: null, loading: false, error: String(e.message) }),
      );
    return () => {
      active = false;
    };
  }, [path, tick]);
  return state.path === path
    ? state
    : { path, data: null, error: "", loading: true };
}
export function fmt(v: unknown, d = 1) {
  return typeof v === "number" && Number.isFinite(v)
    ? v.toLocaleString(undefined, { maximumFractionDigits: d })
    : "—";
}
export function pct(v: unknown) {
  return typeof v === "number" ? fmt(v) + "%" : "—";
}
export function show(v: unknown): string {
  return typeof v === "string" ? v : (JSON.stringify(v, null, 2) ?? "—");
}
export function date(v: string) {
  return new Date(v).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
export const isActive = (s: string) =>
  ["queued", "running", "cancelling", "pending"].includes(s);
