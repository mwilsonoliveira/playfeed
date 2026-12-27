import { defineConfig } from "@playwright/test";
import path from "node:path";

const webDir = __dirname;
const apiDir = path.resolve(webDir, "../api");
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 35_000,
  use: {
    baseURL: "http://127.0.0.1:3100",
    browserName: "chromium",
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH } : {},
  },
  webServer: [
    { command: "python -m tests.seed_e2e && python -m uvicorn playfeed.main:app --host 127.0.0.1 --port 8100",
      cwd: apiDir, url: "http://127.0.0.1:8100/health", reuseExistingServer: false,
      env: { PLAYFEED_DB_PATH: path.join(apiDir, ".e2e-data/test.sqlite"), PLAYFEED_SOURCES_PATH: path.join(apiDir, ".e2e-data/sources.json"), PLAYFEED_SCHEDULER_ENABLED: "false" } },
    { command: "pnpm exec next dev --port 3100 --hostname 127.0.0.1",
      cwd: webDir, url: "http://127.0.0.1:3100", reuseExistingServer: false,
      timeout: 120_000, env: { API_URL: "http://127.0.0.1:8100", PLAYFEED_OPERATOR_NAME: "Operador de Teste", PLAYFEED_CONTACT_EMAIL: "privacidade@example.test" } },
  ],
});
