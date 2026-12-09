import { defineConfig, devices } from "@playwright/test";
import dotenv from "dotenv";
import fs from "fs";
import path from "path";

// Cargar las variables de entorno del archivo .env.test si existe localmente
const envTestPath = path.resolve(__dirname, ".env.test");
if (fs.existsSync(envTestPath)) {
  dotenv.config({ path: envTestPath, override: true });
}

// La BD de pruebas es remota (Neon): ampliar timeouts de transacciones interactivas de Prisma
// para el servidor dev que levanta Playwright (el valor por defecto de 5s genera P2028).
process.env.PRISMA_TX_TIMEOUT_MS ||= "45000";
process.env.PRISMA_TX_MAX_WAIT_MS ||= "15000";

const authFile = path.resolve(__dirname, "test/functional/.auth/admin.json");
const videoMode = process.env.PLAYWRIGHT_VIDEO === "on" ? "on" : "retain-on-failure";

export default defineConfig({
  testDir: "./test/functional",
  outputDir: "./test/playwright-results",
  timeout: 120000,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 1,
  workers: 1,
  reporter: [
    ["list"],
    [
      "json",
      { outputFile: process.env.PLAYWRIGHT_JSON_OUTPUT_NAME || "test/playwright-latest.json" },
    ],
  ],
  use: {
    baseURL: "http://localhost:3001",
    actionTimeout: 15000,
    navigationTimeout: 40000,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: videoMode,
  },
  projects: [
    {
      name: "setup",
      testMatch: /.*\.setup\.ts/,
    },
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        storageState: authFile,
      },
      dependencies: ["setup"],
    },
  ],
  webServer: {
    command: "npm run dev -- -p 3001",
    url: "http://localhost:3001",
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});
