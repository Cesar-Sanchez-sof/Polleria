import fs from "node:fs";
import path from "node:path";

const outputDir = path.resolve(process.cwd(), "test", "reports", "tests");
const outputFile =
  process.env.TEST_REPORT_FILE ||
  path.join(outputDir, `${process.env.TEST_REPORT_NAME || "test"}-latest.pdf`);
const PAGE_WIDTH = 612;
const PAGE_HEIGHT = 792;
const MARGIN = 42;
const COLORS = {
  ink: [0.08, 0.12, 0.2],
  muted: [0.38, 0.43, 0.52],
  line: [0.87, 0.89, 0.93],
  pale: [0.96, 0.97, 0.99],
  navy: [0.06, 0.11, 0.2],
  red: [0.67, 0.04, 0.07],
  green: [0.02, 0.48, 0.33],
  greenPale: [0.9, 0.97, 0.94],
  redPale: [1, 0.93, 0.93],
  white: [1, 1, 1],
};

function color(rgb, stroke = false) {
  return `${rgb.map((value) => value.toFixed(3)).join(" ")} ${stroke ? "RG" : "rg"}`;
}

function safeText(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[¿¡]/g, "")
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/[—–]/g, "-")
    .replace(/→/g, "->")
    .replace(/✔/g, "[OK]")
    .replace(/✘/g, "[X]")
    .replace(/•/g, "-")
    .replace(/[^\x20-\x7e]/g, "?");
}

function escapePdf(value) {
  return safeText(value)
    .replace(/\\/g, "\\\\")
    .replace(/\(/g, "\\(")
    .replace(/\)/g, "\\)");
}

function wrap(text, maxWidth, fontSize = 10) {
  const words = safeText(text).trim().split(/\s+/).filter(Boolean);
  const lines = [];
  let line = "";
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (candidate.length * fontSize * 0.49 > maxWidth && line) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  }
  if (line) lines.push(line);
  return lines.length ? lines : [""];
}

function countFrom(text, pattern) {
  const match = text.match(pattern);
  return match?.[1] ? Number(match[1].replaceAll(",", "")) : null;
}

function getReportData(source, title) {
  const exitCode = countFrom(source, /Código de salida del comando:\s*(\d+)/i);
  const passed =
    countFrom(source, /Tests\s+([\d,]+) passed/i) ??
    countFrom(source, /Resultados Vitest:\s*([\d,]+) correctas/i) ??
    countFrom(source, /Resultados E2E:\s*([\d,]+) correctas/i) ??
    countFrom(source, /Resumen smoke:\s*([\d,]+)\s*\//i);
  const failed =
    countFrom(source, /Tests\s+[\d,]+ passed(?:,\s*([\d,]+) failed)?/i) ??
    countFrom(
      source,
      /Resultados Vitest:\s*[\d,]+ correctas,\s*([\d,]+) fallidas/i,
    ) ??
    countFrom(
      source,
      /Resultados E2E:\s*[\d,]+ correctas,\s*([\d,]+) fallidas/i,
    ) ??
    countFrom(
      source,
      /Resumen smoke:\s*[\d,]+\s*\/\s*[\d,]+ correctas,\s*([\d,]+) fallidas/i,
    ) ??
    0;
  const skipped =
    countFrom(
      source,
      /Resultados (?:Vitest|E2E):\s*[\d,]+ correctas,\s*[\d,]+ fallidas,\s*([\d,]+) omitidas/i,
    ) ?? 0;
  const testFiles = [];
  const filePattern = /^\s*✓\s+(.+?)\s+\((\d+) tests?\)\s+([\d.]+ms)\s*$/gm;
  for (const match of source.matchAll(filePattern)) {
    testFiles.push({
      name: match[1],
      cases: Number(match[2]),
      duration: match[3],
      result: "APROBADO",
    });
  }
  const testCases = [...source.matchAll(/^\s*- (?:OK|PASSED):\s+(.+)$/gm)].map(
    (match) => match[1],
  );
  const failures = [...source.matchAll(/^\s*- FALLÓ:\s+(.+)$/gm)].map(
    (match) => match[1],
  );
  const duration = source.match(/Duration\s+([\d.]+s)/)?.[1] ?? null;
  const mode =
    source.match(/\*\*Modo:\*\*\s*`?([^`\r\n]+)`?/)?.[1]?.trim() ?? null;
  const capacity = source.match(
    /Capacidad máxima saludable[^\n]*?\*\*(\d+)\s+usuarios? concurrentes/i,
  )?.[1];
  const reportName = title.replace(/^Informe\s+/i, "").toLowerCase();
  const titleByName = {
    all: "Informe de pruebas completo",
    unit: "Informe de pruebas unitarias",
    "black-box": "Informe de pruebas black-box",
    "white-box": "Informe de pruebas white-box",
    integration: "Informe de integracion",
    concurrency: "Informe de concurrencia",
    smoke: "Informe Smoke",
    "smoke-hr": "Informe Smoke de RR.HH.",
    e2e: "Informe de pruebas E2E",
    load: "Informe de pruebas de carga",
    "load-stress": "Informe de carga y estres",
  };
  const status =
    exitCode === null
      ? failures.length || failed > 0
        ? "REVISAR"
        : "COMPLETADO"
      : exitCode === 0
        ? "APROBADO"
        : "FALLIDO";
  return {
    title:
      titleByName[reportName] ??
      `Informe de ${reportName.replaceAll("-", " ")}`,
    status,
    passed,
    failed,
    skipped,
    duration,
    testFiles,
    testCases,
    failures,
    mode,
    capacity,
    source,
  };
}

function createPdf(report) {
  const pages = [];
  let commands = [];
  let cursorY = 0;
  let pageNumber = 0;

  function text(value, x, y, size = 10, font = "F1", fill = COLORS.ink) {
    commands.push(color(fill));
    commands.push(
      `BT /${font} ${size} Tf 1 0 0 1 ${x.toFixed(1)} ${(PAGE_HEIGHT - y).toFixed(1)} Tm (${escapePdf(value)}) Tj ET`,
    );
  }

  function rect(x, y, width, height, fill, stroke) {
    commands.push(color(fill));
    if (stroke) commands.push(color(stroke, true));
    commands.push(
      `${x} ${(PAGE_HEIGHT - y - height).toFixed(1)} ${width} ${height} re ${stroke ? "B" : "f"}`,
    );
  }

  function line(x1, y1, x2, y2, stroke = COLORS.line, thickness = 1) {
    commands.push(color(stroke, true));
    commands.push(
      `${thickness} w ${x1} ${(PAGE_HEIGHT - y1).toFixed(1)} m ${x2} ${(PAGE_HEIGHT - y2).toFixed(1)} l S`,
    );
  }

  function beginPage(isCover = false) {
    if (commands.length) pages.push(commands.join("\n"));
    commands = [];
    pageNumber += 1;
    rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, COLORS.white);
    if (isCover) {
      rect(0, 0, PAGE_WIDTH, 198, COLORS.navy);
      rect(0, 0, 8, 198, COLORS.red);
      text(
        "POLLERIA  /  CALIDAD DE SOFTWARE",
        MARGIN,
        40,
        9,
        "F2",
        [0.85, 0.89, 0.96],
      );
      text(report.title, MARGIN, 86, 25, "F2", COLORS.white);
      text(
        "Informe automatizado de ejecucion",
        MARGIN,
        109,
        11,
        "F1",
        [0.8, 0.84, 0.9],
      );
      text(
        `Generado: ${new Date().toLocaleString("es-PE", { timeZone: "America/Lima" })}`,
        MARGIN,
        145,
        9,
        "F1",
        [0.8, 0.84, 0.9],
      );
      const badgeColor =
        report.status === "APROBADO"
          ? COLORS.green
          : report.status === "FALLIDO"
            ? COLORS.red
            : COLORS.muted;
      const badgeWidth = report.status === "COMPLETADO" ? 112 : 82;
      rect(
        PAGE_WIDTH - MARGIN - badgeWidth,
        57,
        badgeWidth,
        28,
        badgeColor,
        null,
      );
      text(
        report.status,
        PAGE_WIDTH - MARGIN - badgeWidth + 14,
        75,
        10,
        "F2",
        COLORS.white,
      );
      cursorY = 226;
    } else {
      rect(0, 0, PAGE_WIDTH, 8, COLORS.red);
      text(report.title, MARGIN, 39, 10, "F2", COLORS.navy);
      text(
        `DETALLE DE EJECUCION  /  ${report.status}`,
        PAGE_WIDTH - 203,
        39,
        8,
        "F2",
        COLORS.muted,
      );
      line(MARGIN, 52, PAGE_WIDTH - MARGIN, 52);
      cursorY = 76;
    }
  }

  function footer() {
    line(MARGIN, PAGE_HEIGHT - 42, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 42);
    text(
      "Informe generado automaticamente por el conjunto de pruebas.",
      MARGIN,
      PAGE_HEIGHT - 25,
      8,
      "F1",
      COLORS.muted,
    );
    text(
      `Pagina ${pageNumber}`,
      PAGE_WIDTH - MARGIN - 50,
      PAGE_HEIGHT - 25,
      8,
      "F2",
      COLORS.muted,
    );
  }

  function ensureSpace(height) {
    if (cursorY + height > PAGE_HEIGHT - 58) {
      footer();
      beginPage();
    }
  }

  function sectionHeading(label, description = "") {
    ensureSpace(description ? 48 : 32);
    text(label.toUpperCase(), MARGIN, cursorY, 10, "F2", COLORS.navy);
    cursorY += 11;
    rect(MARGIN, cursorY, 32, 3, COLORS.red);
    cursorY += 14;
    if (description) {
      text(description, MARGIN, cursorY, 9, "F1", COLORS.muted);
      cursorY += 18;
    }
  }

  function drawMetricCards() {
    const metrics = [];
    if (report.passed !== null)
      metrics.push(["CORRECTAS", String(report.passed), COLORS.green]);
    if (report.failed !== null)
      metrics.push([
        "FALLIDAS",
        String(report.failed),
        report.failed ? COLORS.red : COLORS.green,
      ]);
    if (report.skipped !== null && (report.skipped > 0 || metrics.length < 3))
      metrics.push(["OMITIDAS", String(report.skipped), COLORS.muted]);
    if (report.testFiles.length)
      metrics.push(["ARCHIVOS", String(report.testFiles.length), COLORS.navy]);
    if (report.duration)
      metrics.push(["DURACION", report.duration, COLORS.navy]);
    if (report.capacity)
      metrics.push([
        "CAPACIDAD SALUDABLE",
        `${report.capacity} usuarios`,
        COLORS.navy,
      ]);
    if (report.mode)
      metrics.push(["MODO", report.mode.toUpperCase(), COLORS.navy]);
    if (!metrics.length)
      metrics.push([
        "ESTADO",
        report.status,
        report.status === "APROBADO" ? COLORS.green : COLORS.red,
      ]);

    const gap = 10;
    const columns = Math.min(metrics.length, 4);
    const width = (PAGE_WIDTH - MARGIN * 2 - gap * (columns - 1)) / columns;
    metrics.forEach(([label, value, accent], index) => {
      const row = Math.floor(index / columns);
      const column = index % columns;
      const x = MARGIN + column * (width + gap);
      const y = 211 + row * 70;
      rect(x, y, width, 58, COLORS.pale, COLORS.line);
      rect(x, y, 3, 58, accent);
      text(label, x + 12, y + 20, 7.5, "F2", COLORS.muted);
      text(value, x + 12, y + 42, 16, "F2", accent);
    });
    cursorY = 211 + Math.ceil(metrics.length / columns) * 70;
  }

  function drawTable(headers, rows, widths) {
    if (!rows.length) return;
    const rowHeight = 27;
    const headerLines = headers.map((header, index) =>
      wrap(header, widths[index] - 16, 7.2),
    );
    const headerHeight = Math.max(
      28,
      Math.min(
        42,
        Math.max(...headerLines.map((lines) => lines.length)) * 9 + 10,
      ),
    );
    const drawHeader = () => {
      rect(
        MARGIN,
        cursorY,
        widths.reduce((a, b) => a + b, 0),
        headerHeight,
        COLORS.navy,
      );
      let x = MARGIN;
      headerLines.forEach((lines, index) => {
        lines.forEach((header, lineIndex) => {
          text(
            header,
            x + 8,
            cursorY + 12 + lineIndex * 9,
            7.2,
            "F2",
            COLORS.white,
          );
        });
        x += widths[index];
      });
      cursorY += headerHeight;
    };
    ensureSpace(headerHeight + rowHeight);
    drawHeader();
    rows.forEach((row, rowIndex) => {
      if (cursorY + rowHeight > PAGE_HEIGHT - 58) {
        footer();
        beginPage();
        drawHeader();
      }
      rect(
        MARGIN,
        cursorY,
        widths.reduce((a, b) => a + b, 0),
        rowHeight,
        rowIndex % 2 ? COLORS.white : COLORS.pale,
        COLORS.line,
      );
      let x = MARGIN;
      row.forEach((cell, column) => {
        const lines = wrap(cell, widths[column] - 16, 8.2);
        text(
          lines[0] || "",
          x + 8,
          cursorY + 17,
          8.2,
          column === row.length - 1 ? "F2" : "F1",
          column === row.length - 1 && cell === "APROBADO"
            ? COLORS.green
            : column === row.length - 1 && cell === "FALLIDO"
              ? COLORS.red
            : COLORS.ink,
        );
        x += widths[column];
      });
      cursorY += rowHeight;
    });
    cursorY += 15;
  }

  function drawParagraph(value, opts = {}) {
    const { size = 9.3, fill = COLORS.ink, indent = 0, font = "F1" } = opts;
    const lines = wrap(value, PAGE_WIDTH - MARGIN * 2 - indent, size);
    ensureSpace(lines.length * 13 + 3);
    for (const lineText of lines) {
      text(lineText, MARGIN + indent, cursorY, size, font, fill);
      cursorY += 13;
    }
    cursorY += 3;
  }

  function addExecutionDetails() {
    if (report.testFiles.length) {
      sectionHeading(
        "Resultados por archivo",
        "Estado, cantidad de casos y duracion reportados por Vitest.",
      );
      const rows = report.testFiles.map((file) => [
        file.name.replace(/^.*?test[\\/]/, "test/"),
        String(file.cases),
        file.duration,
        file.result,
      ]);
      drawTable(
        ["ARCHIVO DE PRUEBA", "CASOS", "TIEMPO", "ESTADO"],
        rows,
        [326, 54, 72, 76],
      );
    }

    if (report.testCases.length) {
      sectionHeading("Escenarios E2E", "Flujos recorridos por Playwright.");
      drawTable(
        ["ESCENARIO", "ESTADO"],
        report.testCases.map((test) => [test, "APROBADO"]),
        [450, 78],
      );
    }

    if (report.failures.length) {
      sectionHeading("Errores que requieren atencion");
      report.failures.forEach((failure) =>
        drawParagraph(failure, { fill: COLORS.red, indent: 8 }),
      );
    }

    const markdownStart = report.source.indexOf("# Reporte de");
    if (markdownStart >= 0)
      addMarkdownDetails(
        report.source
          .slice(markdownStart)
          .split(/Código de salida del comando:/i)[0],
      );

    if (
      !report.testFiles.length &&
      !report.testCases.length &&
      markdownStart < 0
    ) {
      sectionHeading("Resumen de ejecucion");
      const summaryLine = report.source.match(
        /(?:Resultados Vitest|Resultados E2E|Resumen smoke):[^\n]*/,
      )?.[0];
      if (summaryLine) drawParagraph(summaryLine, { font: "F2", size: 11 });
      const smokeChecks = [...report.source.matchAll(/^\s*([✔✘])\s+(.+)$/gm)].map(
        (match) => [match[2], match[1] === "✔" ? "APROBADO" : "FALLIDO"],
      );
      if (smokeChecks.length)
        drawTable(
          ["COMPROBACION", "ESTADO"],
          smokeChecks,
          [450, 78],
        );
      if (!summaryLine && !smokeChecks.length)
        drawParagraph(
          "El comando finalizo. Consulta la salida de la terminal para revisar mensajes de diagnostico.",
        );
    }
  }

  function addMarkdownDetails(markdown) {
    const lines = markdown.split(/\r?\n/);
    let index = 0;
    while (index < lines.length) {
      const lineText = lines[index].trim();
      if (!lineText) {
        index += 1;
        continue;
      }
      if (lineText.startsWith("### ") || lineText.startsWith("## ")) {
        sectionHeading(lineText.replace(/^#{2,3}\s+/, ""));
        index += 1;
        continue;
      }
      if (lineText.startsWith("# ")) {
        index += 1;
        continue;
      }
      if (lineText.startsWith("|")) {
        const tableLines = [];
        while (index < lines.length && lines[index].trim().startsWith("|")) {
          const current = lines[index].trim();
          if (!/^\|[\s:|+-]+\|$/.test(current)) {
            tableLines.push(
              current
                .split("|")
                .slice(1, -1)
                .map((cell) =>
                  cell.trim().replace(/\*\*/g, "").replace(/`/g, ""),
                ),
            );
          }
          index += 1;
        }
        if (tableLines.length > 1) {
          const headers = tableLines[0].map((cell) =>
            cell.toUpperCase().slice(0, 22),
          );
          const columnWidth = (PAGE_WIDTH - MARGIN * 2) / headers.length;
          drawTable(
            headers,
            tableLines.slice(1),
            headers.map(() => columnWidth),
          );
        }
        continue;
      }
      if (lineText.startsWith("> **")) {
        drawParagraph(lineText.replace(/^>\s*/, "").replace(/\*\*/g, ""), {
          font: "F2",
          fill: COLORS.green,
          indent: 6,
        });
        index += 1;
        continue;
      }
      drawParagraph(
        lineText
          .replace(/^[-*]\s+/, "- ")
          .replace(/\*\*/g, "")
          .replace(/`/g, ""),
        {
          indent: lineText.startsWith("-") ? 8 : 0,
          fill: lineText.startsWith("-") ? COLORS.muted : COLORS.ink,
        },
      );
      index += 1;
    }
  }

  beginPage(true);
  drawMetricCards();
  sectionHeading(
    "Resumen de ejecucion",
    "Indicadores consolidados y resultado del comando.",
  );
  if (report.passed !== null) {
    const noun = report.title.toLowerCase().includes("e2e")
      ? "escenarios"
      : "pruebas";
    drawParagraph(
      `${report.passed} ${noun} correctas, ${report.failed ?? 0} fallidas y ${report.skipped ?? 0} omitidas.`,
      { font: "F2", size: 11 },
    );
  } else {
    drawParagraph(
      `Estado: ${report.status}. El comando se ejecuto y sus resultados se recopilaron para este informe.`,
      { font: "F2", size: 11 },
    );
  }
  addExecutionDetails();
  footer();
  pages.push(commands.join("\n"));

  const objects = [];
  const pageIds = pages.map((_, index) => 5 + index * 2);
  objects.push("<< /Type /Catalog /Pages 2 0 R >>");
  objects.push(
    `<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pages.length} >>`,
  );
  objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
  objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>");
  pages.forEach((stream, index) => {
    const pageId = pageIds[index];
    const contentId = pageId + 1;
    objects.push(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PAGE_WIDTH} ${PAGE_HEIGHT}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${contentId} 0 R >>`,
    );
    objects.push(
      `<< /Length ${Buffer.byteLength(stream, "latin1")} >>\nstream\n${stream}\nendstream`,
    );
  });
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((object, index) => {
    offsets.push(Buffer.byteLength(pdf, "latin1"));
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  });
  const xrefOffset = Buffer.byteLength(pdf, "latin1");
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  offsets.slice(1).forEach((offset) => {
    pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
  });
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF\n`;
  return Buffer.from(pdf, "latin1");
}

const [reportPath, title = "Informe de pruebas"] = process.argv.slice(2);
fs.mkdirSync(outputDir, { recursive: true });
const source =
  reportPath && fs.existsSync(reportPath)
    ? fs.readFileSync(reportPath, "utf8")
    : "";
fs.writeFileSync(outputFile, createPdf(getReportData(source, title)));
console.log(`PDF generado: ${outputFile}`);
