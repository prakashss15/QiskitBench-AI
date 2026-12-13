import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const executablePath =
  process.env.BROWSER_PATH ||
  [
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "/usr/bin/chromium",
    "/usr/bin/google-chrome",
  ].find(existsSync);
let browser, server, base;
before(async () => {
  if (!executablePath)
    throw Error("Set BROWSER_PATH to a Chromium browser to run the UI tests.");
  browser = await chromium.launch({ executablePath, headless: true });
  server = await createServer({
    server: { port: 0, host: "127.0.0.1", strictPort: false },
  });
  await server.listen();
  base = server.resolvedUrls.local[0];
});
after(async () => {
  await browser?.close();
  await server?.close();
});
const task = {
  id: "bell",
  title: "Bell state",
  difficulty: "Easy",
  category: "Entanglement",
  description: "Prepare a Bell pair.",
  expected: "Coherent equal amplitudes.",
  signature: "build_circuit()",
  qubits: 2,
  public_tests: ["Bell state fidelity"],
};
async function workspace(width = 1280) {
  const page = await browser.newPage({ viewport: { width, height: 860 } });
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const data = {
      "/api/health": { status: "ok", version: "1.0.0" },
      "/api/tasks": [task],
      "/api/providers": [{ name: "mock", model: "demo-v1", configured: true }],
      "/api/analytics/summary": {
        metrics: { generated: 0 },
        models: [],
        failures: [],
      },
      "/api/analytics/failures": [],
      "/api/benchmarks": [],
    };
    await route.fulfill({ json: data[path] ?? {} });
  });
  return page;
}
test("desktop overview exposes dataset size and measured-data empty states", async () => {
  const p = await workspace();
  try {
    await p.goto(base);
    await p.getByText("Backend online").waitFor();
    await p.getByText("No measured results yet").first().waitFor();
    assert.equal(
      await p.locator(".metrics article").first().locator("strong").innerText(),
      "1",
    );
    await p.getByLabel("Repair mode").selectOption("B");
    await p.getByLabel("Result source").selectOption("live");
    assert.equal(
      await p
        .getByText("Offline demonstration — simulated LLM responses")
        .count(),
      0,
    );
  } finally {
    await p.close();
  }
});
test("mobile navigation reaches the task specification and playground", async () => {
  const p = await workspace(390);
  try {
    await p.goto(base);
    await p.getByRole("button", { name: "Open navigation" }).click();
    await p.getByRole("link", { name: "Task library", exact: true }).click();
    await p.getByRole("link", { name: /Bell state/ }).click();
    await p.getByText("Bell state fidelity").waitFor();
    await p.getByRole("button", { name: "Generate code" }).click();
    await p
      .getByRole("heading", { name: "Code generation playground" })
      .waitFor();
    assert.equal(await p.getByLabel("Quantum task").inputValue(), "bell");
    assert.equal(
      await p.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth,
      ),
      false,
    );
  } finally {
    await p.close();
  }
});
test(
  "real one-click demo, all routes and simulation",
  { skip: !process.env.QBENCH_LIVE_URL, timeout: 180000 },
  async () => {
    const p = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    try {
      await p.goto(process.env.QBENCH_LIVE_URL);
      await p.getByText("Backend online").waitFor();
      await p.getByRole("button", { name: "Run offline demo" }).click();
      await p.getByRole("heading", { name: "Experiment detail" }).waitFor();
      await p
        .locator(".page-title .status.completed")
        .waitFor({ timeout: 100000 });
      await p.getByText("Final measurement counts").waitFor();
      for (const [name, heading] of [
        ["Experiment history", "Experiment history"],
        ["Model comparison", "Model comparison"],
        ["Reports & settings", "Reports & settings"],
        ["Benchmark runner", "Benchmark runner"],
        ["Repair lab", "Automated repair lab"],
        ["Circuit simulator", "Quantum circuit simulator"],
      ]) {
        await p
          .getByRole("navigation")
          .getByRole("link", { name, exact: true })
          .click();
        await p
          .getByRole("heading", { name: heading, exact: true })
          .first()
          .waitFor();
      }
      await p.getByRole("button", { name: "Generate code" }).click();
      await p.getByRole("button", { name: "Execute and test" }).click();
      await p.getByRole("heading", { name: "Measurement histogram" }).waitFor();
      await p
        .getByRole("navigation")
        .getByRole("link", { name: "Repair lab" })
        .click();
      await p.getByRole("button", { name: "Start repair" }).click();
      await p
        .getByRole("heading", { name: "Original and final programs" })
        .waitFor();
      await p.locator(".monaco-diff-editor").waitFor();
      assert.deepEqual(errors, []);
    } finally {
      await p.close();
    }
  },
);
