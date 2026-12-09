import { PDFDocument } from "pdf-lib";
import { describe, expect, it } from "vitest";
import { createVoucherPdf } from "@/lib/services/sales/voucher-pdf";

describe("PDF del comprobante", () => {
  it("crea un PDF válido para una comanda con 32 líneas y total S/ 1,379.70", async () => {
    const pdf = await createVoucherPdf({
      restaurant: {
        name: "El Buen Sabor",
        ruc: "20608976543",
        address: "Lima, Perú",
        footer: "Gracias por su visita",
      },
      voucherType: "Boleta",
      code: "B001-000001",
      issuedAt: new Date("2026-12-07T23:13:00-05:00"),
      customer: { name: "Cliente General", documentNumber: "00000000" },
      items: [
        { name: "1/4 Pollo a la Brasa", quantity: 1, subtotal: 21.9 },
        ...Array.from({ length: 31 }, () => ({
          name: "1/4 Pollo a la Brasa",
          quantity: 2,
          subtotal: 43.8,
        })),
      ],
      subtotal: 1169.24,
      igv: 210.46,
      total: 1379.7,
      paymentMethod: "Efectivo",
    });

    expect(Buffer.from(pdf).subarray(0, 5).toString()).toBe("%PDF-");
    const document = await PDFDocument.load(pdf);
    expect(document.getPageCount()).toBe(1);
    expect(document.getTitle()).toBe("Boleta B001-000001");
    expect(document.getPage(0).getHeight()).toBeGreaterThan(700);
  });
});
