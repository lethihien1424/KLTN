import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  testMatch: "sales-import-live.spec.ts",
  workers: 1,
  timeout: 60000,
  expect: {timeout: 15000},
  reporter: [["list"]],
  outputDir: "../backend/reports/sales-import-browser",
  use: {
    baseURL: "http://localhost:5173",
    channel: process.platform === "win32" ? "msedge" : undefined,
    headless: true,
    viewport: {width: 1440, height: 1000},
  },
});
