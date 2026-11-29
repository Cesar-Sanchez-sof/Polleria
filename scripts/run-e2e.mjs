import dotenv from "dotenv";
import { spawnSync } from "child_process";
import path from "path";
import { fileURLToPath } from "url";
import fs from "fs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const envTestPath = path.resolve(__dirname, "../.env.test");

// Cargar variables de entorno de .env.test si existe
dotenv.config({ path: envTestPath, override: true });

// Asegurar zona horaria de Trujillo, La Libertad (America/Lima) en DATABASE_URL
if (process.env.DATABASE_URL && !process.env.DATABASE_URL.includes("timezone=")) {
  const separator = process.env.DATABASE_URL.includes("?") ? "&" : "?";
  process.env.DATABASE_URL = `${process.env.DATABASE_URL}${separator}options=-c%20timezone=America/Lima`;
}

try {
  if (!fs.existsSync(envTestPath) || !process.env.DATABASE_URL) {
    throw Object.assign(new Error("No se ejecutó E2E: configura .env.test con DATABASE_URL para evitar usar la base de desarrollo o producción."), { status: 1 });
  }
  console.log("🔄 Sincronizando esquema en base de datos de pruebas (.env.test)...");
  const push = spawnSync("npx", ["prisma", "db", "push", "--skip-generate", "--accept-data-loss"], { stdio: "inherit", env: process.env, shell: process.platform === "win32" });
  if (push.status !== 0) throw Object.assign(new Error("Falló prisma db push."), { status: push.status ?? 1 });

  console.log("🌱 Poblando base de datos de pruebas con el seed...");
  const seed = spawnSync("npx", ["prisma", "db", "seed"], { stdio: "inherit", env: process.env, shell: process.platform === "win32" });
  if (seed.status !== 0) throw Object.assign(new Error("Falló prisma db seed."), { status: seed.status ?? 1 });

  console.log("🎭 Ejecutando suite de pruebas E2E con Playwright...");
  const playwright = spawnSync("npx", ["playwright", "test", ...process.argv.slice(2)], { stdio: "inherit", env: process.env, shell: process.platform === "win32" });
  if (playwright.status !== 0) throw Object.assign(new Error("Falló la suite de Playwright."), { status: playwright.status ?? 1 });
} catch (error) {
  console.error(error instanceof Error ? error.message : "Falló la preparación de E2E.");
  process.exitCode = error.status ?? 1;
} finally {
  const source = path.resolve(process.cwd(), ".reports-playwright.json");
  const destination = process.env.PLAYWRIGHT_JSON_OUTPUT_NAME || source;
  if (fs.existsSync(source) && source !== destination) {
    fs.copyFileSync(source, destination);
  }
}
