import { defineConfig, devices } from "@playwright/test";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const backendDir = path.resolve(__dirname, "../backend");
const localPython = path.join(backendDir, ".venv", "bin", "python");
const pythonExecutable =
  process.env.E2E_PYTHON ?? (existsSync(localPython) ? localPython : "python3");
const e2eDatabase = path.join(backendDir, "e2e.sqlite3");
const e2ePolicy = path.join(backendDir, "e2e-policy.csv");
const sourcePolicy = path.join(backendDir, "app", "authz", "policy.csv");
const e2eEnv =
  `SQLITE_PATH="${e2eDatabase}" ` + `CASBIN_POLICY_PATH="${e2ePolicy}"`;

const backendCommand = [
  `cd "${backendDir}"`,
  `rm -f "${e2eDatabase}" "${e2ePolicy}"`,
  `cp "${sourcePolicy}" "${e2ePolicy}"`,
  `${e2eEnv} "${pythonExecutable}" manage.py migrate --noinput`,
  `${e2eEnv} "${pythonExecutable}" manage.py seed_demo`,
  `${e2eEnv} "${pythonExecutable}" manage.py seed_authz`,
  `${e2eEnv} "${pythonExecutable}" manage.py runserver 127.0.0.1:8000 --noreload`,
].join(" && ");

const localChrome = "/usr/bin/google-chrome";
const browserChannel =
  process.env.PLAYWRIGHT_CHANNEL ??
  (!process.env.CI && existsSync(localChrome) ? "chrome" : undefined);

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    channel: browserChannel,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command: backendCommand,
      url: "http://127.0.0.1:8000/admin/login/",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5173",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
