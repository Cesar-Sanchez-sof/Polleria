import fs from "node:fs";
import path from "node:path";

const outputDir = path.resolve(process.cwd(), "reports", "tests");
const outputFile = process.env.TEST_REPORT_FILE || path.join(outputDir, `${process.env.TEST_REPORT_NAME || "test"}-latest.pdf`);

function escapePdf(value) {
  const printable = value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/[—–]/g, "-")
    .replace(/→/g, "->")
    .replace(/✔/g, "[OK]")
    .replace(/✘/g, "[X]")
    .replace(/[^\x20-\x7e\xa0-\xff]/g, "?");
  return printable.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
}

function wrap(text, max = 92) {
  const words = String(text).replace(/\s+/g, " ").trim().split(" ");
  const lines = [];
  let line = "";
  for (const word of words) {
    if (!word) continue;
    if (`${line} ${word}`.trim().length > max && line) {
      lines.push(line);
      line = word;
    } else line = `${line} ${word}`.trim();
  }
  if (line) lines.push(line);
  return lines;
}

function makePdf(lines) {
  const pages = [];
  for (let i = 0; i < lines.length; i += 48) pages.push(lines.slice(i, i + 48));
  if (!pages.length) pages.push(["No se recibieron resultados del comando de pruebas."]);
  const objects = ["<< /Type /Catalog /Pages 2 0 R >>"];
  const pageIds = pages.map((_, index) => 3 + index * 2);
  objects.push(`<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pages.length} >>`);
  pages.forEach((pageLines, index) => {
    const pageId = pageIds[index];
    const contentId = pageId + 1;
    const commands = ["BT", "/F1 10 Tf", "48 790 Td", "14 TL"];
    pageLines.forEach((line, lineIndex) => {
      if (lineIndex) commands.push("T*");
      commands.push(`(${escapePdf(line)}) Tj`);
    });
    commands.push("ET");
    const stream = commands.join("\n");
    objects.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> /Contents ${contentId} 0 R >>`);
    objects.push(`<< /Length ${Buffer.byteLength(stream, "latin1")} >>\nstream\n${stream}\nendstream`);
  });
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  objects.forEach((object, index) => {
    offsets.push(Buffer.byteLength(pdf, "latin1"));
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  });
  const xrefOffset = Buffer.byteLength(pdf, "latin1");
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  offsets.slice(1).forEach((offset) => { pdf += `${String(offset).padStart(10, "0")} 00000 n \n`; });
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF\n`;
  return Buffer.from(pdf, "latin1");
}

const [reportPath, title = "Informe de pruebas"] = process.argv.slice(2);
fs.mkdirSync(outputDir, { recursive: true });
let source = "";
if (reportPath && fs.existsSync(reportPath)) source = fs.readFileSync(reportPath, "utf8");
const lines = [title, `Fecha: ${new Date().toLocaleString("es-PE", { timeZone: "America/Lima" })}`, ""];
if (source.trim()) {
  source.split(/\r?\n/).forEach((line) => lines.push(...wrap(line.replace(/[\u0000-\u001f]/g, " "))));
} else {
  lines.push("El proceso terminó sin archivo de resultados.", "Revisa la salida del comando para más detalles.");
}
fs.writeFileSync(outputFile, makePdf(lines));
console.log(`PDF generado: ${outputFile}`);
