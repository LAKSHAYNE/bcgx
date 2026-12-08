// End-to-end smoke test: React UI -> generated Graft package -> Graftcode Gateway -> Python service.
// Prereqs: `docker compose up -d --build` + seed (see README "Reproducible smoke test").
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  reporter: [["list"]],
  outputDir: "./e2e/.results",
  use: {
    baseURL: "http://localhost:5173",
    // Uses the locally installed Google Chrome; set PW_CHANNEL=chromium to use Playwright's own build.
    channel: process.env.PW_CHANNEL || "chrome",
    viewport: { width: 1280, height: 720 },
    video: process.env.RECORD ? { mode: "on", size: { width: 1280, height: 720 } } : "off",
    launchOptions: { slowMo: process.env.RECORD ? 350 : 0 },
  },
  webServer: {
    command: "npm run dev -- --port 5173 --strictPort",
    url: "http://localhost:5173",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
