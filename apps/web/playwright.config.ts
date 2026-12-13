import { defineConfig } from "@playwright/test";
const port=Number(process.env.LI_E2E_PORT ?? "5173");
const browserChannel=process.env.LI_E2E_BROWSER_CHANNEL;
if (browserChannel && !["chrome","msedge"].includes(browserChannel)) throw new Error("Invalid browser channel");
if (!Number.isInteger(port) || port<1024 || port>65535) throw new Error("Invalid E2E port");

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: { baseURL: `http://127.0.0.1:${port}`, channel: browserChannel, headless: true, trace: "off", screenshot: "off" },
  webServer: { command: `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port ${port} --strictPort`, url: `http://127.0.0.1:${port}`, reuseExistingServer: false, timeout: 60_000 },
});
