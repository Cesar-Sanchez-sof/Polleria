import { spawnSync } from "child_process";
import dotenv from "dotenv";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const envTestPath = path.resolve(__dirname, "../.env.test");

const readEnvFile = (file) => (fs.existsSync(file) ? dotenv.parse(fs.readFileSync(file)) : {});
const devEnv = readEnvFile(path.resolve(__dirname, "../.env"));
const testEnv = readEnvFile(envTestPath);

// Cargar variables de entorno de .env.test si existe
dotenv.config({ path: envTestPath, override: true });

// La base de pruebas se llama TEST_DATABASE_URL, igual que el secreto de GitHub (CI). Se acepta en
// .env.test o en .env; .env.test también puede seguir usando DATABASE_URL.
const testDatabaseUrl =
  testEnv.TEST_DATABASE_URL || testEnv.DATABASE_URL || devEnv.TEST_DATABASE_URL || "";
if (testDatabaseUrl) process.env.DATABASE_URL = testDatabaseUrl;

const databaseIdentity = (url) => {
  try {
    const parsed = new URL(url);
    return `${parsed.host}${parsed.pathname}`;
  } catch {
    return null;
  }
};

// Asegurar zona horaria de Trujillo, La Libertad (America/Lima) en DATABASE_URL
if (process.env.DATABASE_URL && !process.env.DATABASE_URL.includes("timezone=")) {
  const separator = process.env.DATABASE_URL.includes("?") ? "&" : "?";
  process.env.DATABASE_URL = `${process.env.DATABASE_URL}${separator}options=-c%20timezone=America/Lima`;
}

try {
  if (!testDatabaseUrl) {
    throw Object.assign(
      new Error(
        "No se ejecutó E2E: define TEST_DATABASE_URL (en .env o .env.test) con una base de pruebas separada para evitar usar la base de desarrollo o producción.",
      ),
      { status: 1 },
    );
  }
  const testIdentity = databaseIdentity(testDatabaseUrl);
  const protectedIdentities = [devEnv.DATABASE_URL, devEnv.DATABASE_URL_READONLY]
    .map((url) => (url ? databaseIdentity(url) : null))
    .filter(Boolean);
  if (!testIdentity || protectedIdentities.includes(testIdentity)) {
    throw Object.assign(
      new Error(
        "No se ejecutó E2E: la base de pruebas es la misma que DATABASE_URL (desarrollo) o no es una URL válida. Las E2E borran y siembran datos: usa una base separada.",
      ),
      { status: 1 },
    );
  }
  console.log("🔄 Sincronizando esquema en base de datos de pruebas (TEST_DATABASE_URL)...");
  const push = spawnSync("npx", ["prisma", "db", "push", "--skip-generate", "--accept-data-loss"], {
    stdio: "inherit",
    env: process.env,
    shell: process.platform === "win32",
  });
  if (push.status !== 0)
    throw Object.assign(new Error("Falló prisma db push."), { status: push.status ?? 1 });

  console.log("🌱 Poblando base de datos de pruebas con el seed...");
  const seed = spawnSync("npx", ["prisma", "db", "seed"], {
    stdio: "inherit",
    env: process.env,
    shell: process.platform === "win32",
  });
  if (seed.status !== 0)
    throw Object.assign(new Error("Falló prisma db seed."), { status: seed.status ?? 1 });

  console.log("🎭 Ejecutando suite de pruebas E2E con Playwright...");
  const playwright = spawnSync("npx", ["playwright", "test", ...process.argv.slice(2)], {
    stdio: "inherit",
    env: process.env,
    shell: process.platform === "win32",
  });
  if (playwright.status !== 0)
    throw Object.assign(new Error("Falló la suite de Playwright."), {
      status: playwright.status ?? 1,
    });
} catch (error) {
  console.error(error instanceof Error ? error.message : "Falló la preparación de E2E.");
  process.exitCode = error.status ?? 1;
}
