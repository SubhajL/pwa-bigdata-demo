import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import path from "node:path";

const outputDir =
  process.env.GIS_ACCEPTANCE_ARTIFACT_DIR ??
  path.join(tmpdir(), `pwa-gis-acceptance-${process.pid}`);

export default defineConfig({
  testDir: "./gis-acceptance",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 420_000,
  expect: { timeout: 30_000 },
  outputDir,
  reporter: [["list"]],
  use: {
    baseURL: process.env.WEB_BASE ?? "http://localhost:5173",
    trace: "on",
    video: "on",
    screenshot: "only-on-failure",
    actionTimeout: 20_000,
  },
  projects: [
    { name: "chromium", use: { viewport: { width: 1280, height: 720 } } },
  ],
});
