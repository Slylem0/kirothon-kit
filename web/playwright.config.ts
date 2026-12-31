import { defineConfig, devices } from "@playwright/test";

// Runs against the real demo server: ./tarima demo
const port = 4399;
export default defineConfig({
  testDir: "tests",
  outputDir: "test-results",
  timeout: 20_000,
  use: { baseURL: `http://127.0.0.1:${port}`, trace: "retain-on-failure" },
  webServer: { command: `../tarima demo --skip-build --port ${port}`, url: `http://127.0.0.1:${port}/config.json` },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "phone", use: { ...devices["Pixel 7"] } },
  ],
});
