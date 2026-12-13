import React, { Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
  Link,
  useLocation,
} from "react-router-dom";
import {
  Atom,
  Blocks,
  BookOpen,
  ChevronRight,
  CircleCheck,
  Code2,
  Cpu,
  FlaskConical,
  History,
  Layers3,
  Menu,
  Moon,
  PanelsTopLeft,
  Play,
  Settings2,
  Sun,
  Wrench,
  X,
} from "lucide-react";
import { Workspace, useWorkspace } from "./workspace";
import { Dashboard, Analysis, Library } from "./overview";
import { Benchmark, HistoryPage, Reports } from "./runs";
import { Loading, Notice } from "./components";
import "./style.css";
const Lab = React.lazy(() => import("./lab"));
const links = [
  {
    group: "Workspace",
    items: [
      { path: "/", name: "Overview", icon: PanelsTopLeft },
      { path: "/tasks", name: "Task library", icon: BookOpen },
      { path: "/playground", name: "Code playground", icon: Code2 },
      { path: "/simulator", name: "Circuit simulator", icon: Cpu },
      { path: "/repair", name: "Repair lab", icon: Wrench },
    ],
  },
  {
    group: "Experiments",
    items: [
      { path: "/benchmarks", name: "Benchmark runner", icon: Play },
      { path: "/models", name: "Model comparison", icon: Layers3 },
      { path: "/history", name: "Experiment history", icon: History },
    ],
  },
  {
    group: "Configuration",
    items: [{ path: "/settings", name: "Reports & settings", icon: Settings2 }],
  },
];
function Shell() {
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("qbench.theme") || "dark",
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("qbench.theme", theme);
  }, [theme]);
  const loc = useLocation();
  const { health, healthError, message } = useWorkspace();
  const current =
    links
      .flatMap((g) => g.items)
      .find((l) =>
        l.path === "/" ? loc.pathname === "/" : loc.pathname.startsWith(l.path),
      )?.name ?? "Workspace";
  return (
    <div className="shell">
      {open && (
        <button
          aria-label="Close navigation"
          className="scrim"
          onClick={() => setOpen(false)}
        />
      )}
      <aside className={"sidebar " + (open ? "open" : "")}>
        <Link to="/" className="brand" onClick={() => setOpen(false)}>
          <span className="logobox">
            <Atom size={25} />
          </span>
          QiskitBench <em>AI</em>
        </Link>
        <button
          className="mobile close"
          aria-label="Close menu"
          onClick={() => setOpen(false)}
        >
          <X />
        </button>
        <nav>
          {links.map((g) => (
            <section key={g.group}>
              <div className="nav-group">{g.group}</div>
              {g.items.map((l) => (
                <NavLink
                  key={l.path}
                  to={l.path}
                  end={l.path === "/"}
                  onClick={() => setOpen(false)}
                >
                  <l.icon size={17} />
                  {l.name}
                </NavLink>
              ))}
            </section>
          ))}
        </nav>
        <div className="side-foot">
          <FlaskConical size={18} />
          <div>
            Research workspace<small>Local environment</small>
          </div>
        </div>
      </aside>
      <div className="app-body">
        <header className="topbar">
          <div className="crumb">
            <button
              className="mobile"
              aria-label="Open navigation"
              onClick={() => setOpen(true)}
            >
              <Menu />
            </button>
            <Blocks size={16} />
            <span>Workspace</span>
            <ChevronRight size={14} />
            <b>{current}</b>
          </div>
          <div className="topbar-actions">
            <button
              className="theme-toggle"
              aria-label={
                "Switch to " + (theme === "dark" ? "light" : "dark") + " mode"
              }
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            >
              {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
              {theme === "dark" ? "Light" : "Dark"}
            </button>
            <Link className="connect" to="/settings">
              <i className={health ? "green" : healthError ? "red" : ""} />
              {health
                ? "Backend online"
                : healthError
                  ? "Backend offline"
                  : "Connecting"}
            </Link>
          </div>
        </header>
        <main>
          <Notice
            message={
              healthError
                ? "Backend connection failed. Start FastAPI on port 8000 to access the workspace."
                : ""
            }
          />
          <Suspense fallback={<Loading />}>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/tasks/:id?" element={<Library />} />
              {["playground", "simulator", "repair"].map((p) => (
                <Route key={p} path={"/" + p} element={<Lab page={p} />} />
              ))}
              <Route path="/benchmarks" element={<Benchmark />} />
              <Route
                path="/failures"
                element={<Navigate to="/models" replace />}
              />
              <Route path="/models" element={<Analysis />} />
              <Route path="/history/:id?" element={<HistoryPage />} />
              <Route path="/settings" element={<Reports />} />
              <Route
                path="*"
                element={
                  <p>
                    Page unavailable. <Link to="/">Return to overview</Link>
                  </p>
                }
              />
            </Routes>
          </Suspense>
        </main>
      </div>
      {message && (
        <div role="status" className="toast">
          <CircleCheck size={17} />
          {message}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <Workspace>
      <Shell />
    </Workspace>
  </BrowserRouter>,
);
