import { describe, expect, it } from "vitest";
import {
  calculateChangeAmount,
  calculateDailySalesSummary,
  calculateTotals,
  canEditOrder,
  validateCustomerDocument,
} from "@/lib/utils/sales-helpers";

describe("Ventas: límites monetarios y estados de negocio", () => {
  it("desglosa IGV incluido sin perder centavos", () => {
    expect(calculateTotals([{ quantity: 3, unitPrice: 19.9 }])).toEqual({
      total: 59.7,
      subtotal: 50.59,
      igv: 9.11,
    });
  });
  it("acumula precios decimales sin arrastrar error binario", () => {
    expect(
      calculateTotals([
        { quantity: 1, unitPrice: 0.1 },
        { quantity: 1, unitPrice: 0.2 },
      ]).total,
    ).toBe(0.3);
  });
  it("pedido vacío no genera deuda ni IGV", () => {
    expect(calculateTotals([])).toEqual({ total: 0, subtotal: 0, igv: 0 });
  });
  it.each(["Closed", "Cancelled", "cerrado", "cancelado", "anulado", " CLOSED "])(
    "bloquea edición en estado %s",
    (state) => {
      expect(canEditOrder(state)).toBe(false);
    },
  );
  it.each(["Pending", "Preparing", "Ready"])("permite añadir platos en %s", (state) => {
    expect(canEditOrder(state)).toBe(true);
  });
  it("pago insuficiente por un centavo no produce vuelto", () => {
    expect(calculateChangeAmount(20, 19.99)).toMatchObject({ isValid: false, changeGiven: 0 });
  });
  it("pago exacto no genera vuelto", () => {
    expect(calculateChangeAmount(19.9, 19.9)).toEqual({ isValid: true, changeGiven: 0 });
  });
  it("pago exacto de 32 líneas admite el residuo decimal del total previo", () => {
    expect(calculateChangeAmount(1379.6999999999991, 1379.7)).toEqual({
      isValid: true,
      changeGiven: 0,
    });
  });
  it("vuelto conserva dos decimales", () => {
    expect(calculateChangeAmount(59.7, 100)).toEqual({ isValid: true, changeGiven: 40.3 });
  });
  it.each(["1234567", "123456789", "1234567A"])("rechaza DNI inválido %s", (dni) => {
    expect(validateCustomerDocument("Natural", dni).isValid).toBe(false);
  });
  it("rechaza RUC con prefijo inválido", () => {
    expect(validateCustomerDocument("Legal", "99123456789").isValid).toBe(false);
  });
  it("arqueo separa efectivo, Yape, POS y otros sin mezclar comprobantes", () => {
    const result = calculateDailySalesSummary([
      { total: 10.1, paymentMethod: "Efectivo", voucherType: "Boleta" },
      { total: 20.2, paymentMethod: "YAPE", voucherType: "Factura" },
      { total: 30.3, paymentMethod: "POS Visa", voucherType: "Ticket" },
      { total: 4.4, paymentMethod: "Transferencia", voucherType: "Boleta" },
    ]);
    expect(result).toEqual({
      totalCollected: 65,
      salesCount: 4,
      methodsBreakdown: { cash: 10.1, yape: 20.2, card: 30.3, others: 4.4 },
      vouchersBreakdown: { receipts: 2, invoices: 1, tickets: 1 },
    });
  });
});
