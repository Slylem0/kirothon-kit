import { defineConfig, devices } from "@playwright/test";

// Runs against the real demo server. One for each project, so scores saved in one never reach the other.
const url = (port: number) => `http://127.0.0.1:${port}`;
const demo = (port: number) => ({ command: `../kirothon demo --skip-build --port ${port}`, url: `${url(port)}/config.json` });

export default defineConfig({
  testDir: "tests",
  outputDir: "test-results",
  fullyParallel: true,
  timeout: 20_000,
  use: { trace: "retain-on-failure" },
  webServer: [demo(4398), demo(4399)],
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], baseURL: url(4398) } },
    { name: "phone", use: { ...devices["Pixel 7"], baseURL: url(4399) } },
  ],
});
