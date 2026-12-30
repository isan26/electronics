import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// The app under test runs on its own port, with a stub Crew, in a new temporary repository
// (scripts/e2e_server.py): never the user's Projects. The workers inherit E2E_ROOT from the runner.
process.env.E2E_ROOT ??= join(mkdtempSync(join(tmpdir(), "engineering-team-e2e-")), "repo");
const PORT = 8793;

export default defineConfig({
  testDir: "e2e",
  workers: 1, // one app, one repository
  timeout: 60_000,
  expect: { timeout: 15_000 },
  use: { baseURL: `http://127.0.0.1:${PORT}`, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `uv run python ../scripts/e2e_server.py --port ${PORT} --root ${process.env.E2E_ROOT} --slow 4`,
    url: `http://127.0.0.1:${PORT}/api/projects`,
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
