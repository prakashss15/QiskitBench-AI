import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
declare const process: { env: Record<string, string | undefined> };
// Override with QBENCH_API=http://127.0.0.1:8001 if port 8000 is busy.
const api = process.env.QBENCH_API || "http://127.0.0.1:8000";
export default defineConfig({
  plugins: [react()],
  server: {
    port: Number(process.env.QBENCH_PORT || 5173),
    strictPort: true,
    proxy: { "/api": api },
  },
  preview: { proxy: { "/api": api } },
});
