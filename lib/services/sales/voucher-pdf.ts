import { PDFDocument, rgb, StandardFonts } from "pdf-lib";

export interface VoucherPdfData {
  restaurant: { name: string; ruc: string; address: string; footer: string };
  voucherType: string;
  code: string;
  issuedAt: Date;
  customer: { name: string; documentNumber: string };
  items: Array<{ name: string; quantity: number; subtotal: number }>;
  subtotal: number;
  igv: number;
  total: number;
  paymentMethod: string;
}

const paperWidth = 226.77; // 80 mm
const margin = 14;

export async function createVoucherPdf(data: VoucherPdfData): Promise<Uint8Array> {
  const pdf = await PDFDocument.create();
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const bold = await pdf.embedFont(StandardFonts.HelveticaBold);
  const usableWidth = paperWidth - margin * 2;
  const rows: Array<{ text: string; bold?: boolean; align?: "center" | "right"; gap?: number }> =
    [];

  const clean = (value: string) => value.replace(/[^\x20-\x7e\u00a1-\u00ff]/g, " ");
  const addWrapped = (
    value: string,
    options: { bold?: boolean; align?: "center" | "right"; gap?: number } = {},
  ) => {
    const selectedFont = options.bold ? bold : font;
    const words = clean(value).split(/\s+/).filter(Boolean);
    let line = "";
    for (const word of words) {
      const candidate = line ? `${line} ${word}` : word;
      if (line && selectedFont.widthOfTextAtSize(candidate, 9) > usableWidth) {
        rows.push({ text: line, ...options });
        line = word;
      } else {
        line = candidate;
      }
    }
    if (line) rows.push({ text: line, ...options });
  };

  addWrapped(data.restaurant.name, { bold: true, align: "center" });
  addWrapped(`RUC: ${data.restaurant.ruc}`, { align: "center" });
  addWrapped(data.restaurant.address, { align: "center", gap: 7 });
  addWrapped(`${data.voucherType.toUpperCase()} ${data.code}`, {
    bold: true,
    align: "center",
    gap: 7,
  });
  addWrapped(`Fecha: ${data.issuedAt.toLocaleString("es-PE", { timeZone: "America/Lima" })}`);
  addWrapped(`Cliente: ${data.customer.name}`);
  addWrapped(`Documento: ${data.customer.documentNumber}`, { gap: 7 });
  for (const item of data.items) {
    addWrapped(`${item.quantity}x ${item.name}`);
    addWrapped(`S/ ${item.subtotal.toFixed(2)}`, { align: "right", gap: 3 });
  }
  addWrapped(`Op. gravada: S/ ${data.subtotal.toFixed(2)}`, { gap: 7 });
  addWrapped(`IGV (18%): S/ ${data.igv.toFixed(2)}`);
  addWrapped(`TOTAL: S/ ${data.total.toFixed(2)}`, { bold: true });
  addWrapped(`Pago: ${data.paymentMethod}`, { gap: 7 });
  addWrapped(data.restaurant.footer, { align: "center", gap: 7 });

  const height = Math.max(
    180,
    margin * 2 + rows.reduce((sum, row) => sum + 12 + (row.gap || 0), 0),
  );
  const page = pdf.addPage([paperWidth, height]);
  let y = height - margin - 9;
  for (const row of rows) {
    y -= row.gap || 0;
    const selectedFont = row.bold ? bold : font;
    const width = selectedFont.widthOfTextAtSize(row.text, 9);
    page.drawText(row.text, {
      x:
        row.align === "center"
          ? (paperWidth - width) / 2
          : row.align === "right"
            ? paperWidth - margin - width
            : margin,
      y,
      size: 9,
      font: selectedFont,
      color: rgb(0.08, 0.1, 0.14),
    });
    y -= 12;
  }

  pdf.setTitle(`${data.voucherType} ${data.code}`);
  return pdf.save();
}
