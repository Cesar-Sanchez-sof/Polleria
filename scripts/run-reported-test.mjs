import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const [name, ...command] = process.argv.slice(2);
if (!name || !command.length) {
  console.error("Uso: node scripts/run-reported-test.mjs <nombre> <comando> [argumentos...]");
  process.exit(2);
}

const reportPath = path.resolve(process.cwd(), "test", "reports", `.${name}-test-output.txt`);
const reportPdfPath = path.resolve(process.cwd(), "test", "reports", "tests", `${name}-latest.pdf`);
const vitestJsonPath = path.resolve(
  process.cwd(),
  "test",
  "reports",
  "tests",
  `.${name}-${process.pid}-vitest.json`,
);
const playwrightJsonPath = path.resolve(
  process.cwd(),
  "test",
  "reports",
  "tests",
  `.${name}-${process.pid}-playwright.json`,
);
const runStartedAt = Date.now();
fs.mkdirSync(path.dirname(reportPdfPath), { recursive: true });
try {
  fs.rmSync(reportPath, { force: true });
} catch {}
const output = fs.createWriteStream(reportPath, { flags: "w" });
const child = spawn(command[0], command.slice(1), {
  stdio: ["inherit", "pipe", "pipe"],
  env: {
    ...process.env,
    TEST_REPORT_NAME: name,
    TEST_REPORT_FILE: reportPdfPath,
    ...(name === "e2e" ? { PLAYWRIGHT_JSON_OUTPUT_NAME: playwrightJsonPath } : {}),
    ...(command.includes("vitest") ? { VITEST_JSON_OUTPUT_FILE: vitestJsonPath } : {}),
  },
  shell: process.platform === "win32",
  timeout: Number(process.env.TEST_COMMAND_TIMEOUT_MS || 30 * 60 * 1000),
});

let commandError;
child.on("error", (error) => {
  commandError = error;
  console.error(error);
});
for (const [stream, terminal] of [
  [child.stdout, process.stdout],
  [child.stderr, process.stderr],
]) {
  stream.on("data", (chunk) => {
    terminal.write(chunk);
    output.write(chunk);
  });
}
const [exitCode, signal] = await new Promise((resolve) => {
  child.once("close", (code, closeSignal) => resolve([code, closeSignal]));
});
output.end();
await new Promise((resolve) => output.once("finish", resolve));
const childStatus = {
  status: exitCode,
  signal,
  error: commandError,
};

let details = "";
const consoleOutput = fs.readFileSync(reportPath, "utf8");
if (name === "e2e") {
  const jsonPath = playwrightJsonPath;
  if (fs.existsSync(jsonPath)) {
    try {
      const report = JSON.parse(fs.readFileSync(jsonPath, "utf8"));
      const tests = [];
      const visit = (suite) => {
        for (const spec of suite.specs || [])
          for (const test of spec.tests || [])
            tests.push({ title: `${suite.title ? `${suite.title} › ` : ""}${spec.title}`, test });
        for (const childSuite of suite.suites || []) visit(childSuite);
      };
      for (const suite of report.suites || []) visit(suite);
      details =
        `\nResultados E2E: ${report.stats?.expected ?? 0} correctas, ${report.stats?.unexpected ?? 0} fallidas, ${report.stats?.skipped ?? 0} omitidas.\n` +
        tests
          .map(
            ({ title, test }) =>
              `- ${test.status === "expected" ? "OK" : test.status.toUpperCase()}: ${title}`,
          )
          .join("\n");
    } catch {
      /* Conserva el registro de consola si el reporter produce JSON inválido. */
    }
  }
} else if (["all", "unit", "black-box", "white-box", "integration", "concurrency"].includes(name)) {
  const jsonPath = vitestJsonPath;
  if (fs.existsSync(jsonPath)) {
    try {
      const report = JSON.parse(fs.readFileSync(jsonPath, "utf8"));
      details =
        `\nResultados Vitest: ${report.numPassedTests ?? 0} correctas, ${report.numFailedTests ?? 0} fallidas, ${report.numPendingTests ?? 0} omitidas.\n` +
        (report.testResults || [])
          .flatMap((file) =>
            (file.assertionResults || [])
              .filter((test) => test.status === "failed")
              .map(
                (test) =>
                  `- FALLÓ: ${file.name}: ${test.fullName}\n  ${test.failureMessages?.join(" ") || "Sin detalle"}`,
              ),
          )
          .join("\n");
    } catch {
      /* Reporte de consola sigue disponible. */
    }
  }
} else if (name.startsWith("smoke")) {
  const summary = consoleOutput.match(/RESULTADOS SMOKE TEST:\s*(\d+)\/(\d+) consultas exitosas/i);
  const checks = [...consoleOutput.matchAll(/^\s*[✔✘]\s+(.+)$/gm)].map((match) => match[1]);
  const failed = [...consoleOutput.matchAll(/^\s*✘\s+(.+)$/gm)].map((match) => match[1]);
  const smokePassed = summary ? Number(summary[1]) : checks.length - failed.length;
  const smokeTotal = summary ? Number(summary[2]) : checks.length;
  const smokeFailures = summary ? smokeTotal - smokePassed : failed.length;
  details =
    `\nResumen smoke: ${smokePassed}/${smokeTotal} correctas, ${smokeFailures} fallidas.\n` +
    (failed.length ? failed.map((item) => `- FALLÓ: ${item}`).join("\n") : "") +
    (!checks.length && /ECONNREFUSED|fetch failed|ECONNRESET/i.test(consoleOutput)
      ? "\nNo se pudieron ejecutar comprobaciones porque no respondió el servidor configurado. Inicia la app y vuelve a ejecutar el smoke."
      : "");
}

const reportTextPath = path.resolve(process.cwd(), "test", "reports", `.${name}-report.txt`);
let reportBody = fs.readFileSync(reportPath, "utf8");
if (name === "load" || name === "load-stress") {
  const loadReportPath = path.resolve(
    process.cwd(),
    "test",
    "load",
    "reports",
    "load-evaluation-latest.md",
  );
  if (fs.existsSync(loadReportPath) && fs.statSync(loadReportPath).mtimeMs >= runStartedAt) {
    reportBody += `\n\n${fs.readFileSync(loadReportPath, "utf8")}`;
  } else if (/--dry-run/.test(command.join(" "))) {
    details +=
      "\nLa ejecución fue dry-run: no se generaron métricas de carga ni informe de capacidad.\n";
  }
}
if (childStatus.error)
  details += `\nEl comando no pudo completarse: ${childStatus.error.message}\n`;
details += `\nCódigo de salida del comando: ${childStatus.status ?? childStatus.error?.code ?? "desconocido"}\n`;
fs.writeFileSync(reportTextPath, `${reportBody}${details}\n`, "utf8");
const generator = spawnSync(
  process.execPath,
  ["scripts/test-report.mjs", reportTextPath, `Informe ${name}`],
  {
    stdio: "inherit",
    env: { ...process.env, TEST_REPORT_FILE: reportPdfPath, TEST_REPORT_NAME: name },
  },
);
for (const temporaryPath of [reportPath, reportTextPath]) {
  try {
    fs.rmSync(temporaryPath, { force: true });
  } catch {}
}
for (const temporaryJsonPath of [playwrightJsonPath, vitestJsonPath]) {
  try {
    fs.rmSync(temporaryJsonPath, { force: true });
  } catch {}
}
if (childStatus.error) console.error(childStatus.error);
if (generator.status !== 0) process.exit(generator.status ?? 1);
process.exit(childStatus.status ?? 1);
