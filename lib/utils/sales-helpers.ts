/**
 * Utilidades y reglas de negocio para el módulo de Ventas, Gestión de Mesas y Facturación.
 */

export {
  BOLETA_SERIES_REGEX,
  FACTURA_SERIES_REGEX,
  formatVoucherCode,
  isValidVoucherSeries,
  TICKET_SERIES_REGEX,
} from "./series-validation";

export interface CalculationItem {
  quantity: number;
  unitPrice: number;
}

export interface CalculatedTotals {
  total: number;
  subtotal: number;
  igv: number;
}

/**
 * Calcula el importe total, subtotal gravado y el IGV (18%) conforme a la normativa SUNAT.
 * En gastronomía en Perú, los precios de carta ya incluyen el 18% de IGV.
 */
export function calculateTotals(items: CalculationItem[]): CalculatedTotals {
  if (!items || items.length === 0) {
    return { total: 0, subtotal: 0, igv: 0 };
  }

  const sum = items.reduce((acc, it) => {
    const qty = Math.max(0, it.quantity || 0);
    const price = Math.max(0, it.unitPrice || 0);
    return acc + qty * price;
  }, 0);

  const total = Math.round(sum * 100) / 100;
  // Subtotal base imponible (desglosando el 18% de IGV)
  const subtotal = Math.round((total / 1.18) * 100) / 100;
  const igv = Math.round((total - subtotal) * 100) / 100;

  return { total, subtotal, igv };
}

/**
 * Calcula el vuelto al pagar en efectivo.
 * Valida que el monto recibido cubra el total de la cuenta.
 */
export function calculateChangeAmount(
  total: number,
  amountReceived: number,
): { changeGiven: number; isValid: boolean; error?: string } {
  const totalAmount = Math.round((total || 0) * 100) / 100;
  const received = Math.round((amountReceived || 0) * 100) / 100;

  if (received < totalAmount) {
    const shortage = Math.round((totalAmount - received) * 100) / 100;
    return {
      changeGiven: 0,
      isValid: false,
      error: `El monto entregado (S/ ${received.toFixed(2)}) es menor al total a pagar (S/ ${totalAmount.toFixed(2)}). Faltan S/ ${shortage.toFixed(2)}.`,
    };
  }

  const changeGiven = Math.round((received - totalAmount) * 100) / 100;
  return { changeGiven, isValid: true };
}

/**
 * Valida los números de documento peruanos (DNI 8 dígitos, RUC 11 dígitos).
 */
export function validateCustomerDocument(
  personType: "Natural" | "Legal" | "Juridico",
  documentNumber: string,
): { isValid: boolean; error?: string } {
  const document = (documentNumber || "").trim();
  const normalizedType = personType === "Juridico" ? "Legal" : personType;

  // Cliente general sin documento
  if (document === "00000000" || document === "") {
    return { isValid: true };
  }

  if (normalizedType === "Natural") {
    // DNI debe tener 8 dígitos numéricos
    if (!/^\d{8}$/.test(document)) {
      return {
        isValid: false,
        error: "El DNI debe contener exactamente 8 dígitos numéricos.",
      };
    }
    return { isValid: true };
  }

  if (normalizedType === "Legal") {
    // RUC debe tener 11 dígitos numéricos y comenzar con 10, 15, 17 o 20
    if (!/^\d{11}$/.test(document)) {
      return {
        isValid: false,
        error: "El RUC debe contener exactamente 11 dígitos numéricos.",
      };
    }
    if (!/^(10|15|17|20)/.test(document)) {
      return {
        isValid: false,
        error: "El RUC debe comenzar con los dígitos 10, 15, 17 o 20.",
      };
    }
    return { isValid: true };
  }

  return { isValid: false, error: "Tipo de persona inválido." };
}

/**
 * Regla de negocio para edición de pedidos:
 * - Un pedido activo en mesa o ventanilla se puede editar y recibir platos adicionales
 *   en todo momento mientras no esté cerrado (cobrado) o cancelado.
 */
export function canEditOrder(statusValue: string): boolean {
  const status = (statusValue || "").trim().toLowerCase();
  if (!status) return true;
  return (
    status !== "closed" &&
    status !== "cancelled" &&
    status !== "cerrado" &&
    status !== "cancelado" &&
    status !== "anulado"
  );
}

/**
 * Calcula el resumen de ocupación de mesas en sala.
 */
export function calculateTablesSummary(tables: Array<{ occupied: boolean }>): {
  total: number;
  available: number;
  occupied: number;
} {
  const total = tables.length;
  const occupied = tables.filter((m) => m.occupied).length;
  const available = total - occupied;
  return { total, available, occupied };
}

export interface SaleRecordSummary {
  total: number;
  paymentMethod?: string;
  voucherType?: string;
  issuedAt?: string | Date;
}

/**
 * Calcula los totales y desgloses de ventas diarias para el arqueo de caja y facturación.
 */
export function calculateDailySalesSummary(sales: SaleRecordSummary[]) {
  let totalCollected = 0;
  let totalCash = 0;
  let totalYape = 0;
  let cardTotal = 0;
  let otherTotal = 0;

  let receiptsCount = 0;
  let invoicesCount = 0;
  let ticketsCount = 0;

  for (const v of sales) {
    const amount = Number(v.total) || 0;
    totalCollected += amount;

    const paymentMethod = (v.paymentMethod || "").toLowerCase();
    if (paymentMethod.includes("efectivo")) {
      totalCash += amount;
    } else if (paymentMethod.includes("yape")) {
      totalYape += amount;
    } else if (paymentMethod.includes("tarjeta") || paymentMethod.includes("pos")) {
      cardTotal += amount;
    } else {
      otherTotal += amount;
    }

    const voucherType = (v.voucherType || "").toLowerCase();
    if (voucherType.includes("factura")) {
      invoicesCount++;
    } else if (voucherType.includes("ticket")) {
      ticketsCount++;
    } else {
      receiptsCount++;
    }
  }

  return {
    totalCollected: Math.round(totalCollected * 100) / 100,
    salesCount: sales.length,
    methodsBreakdown: {
      cash: Math.round(totalCash * 100) / 100,
      yape: Math.round(totalYape * 100) / 100,
      card: Math.round(cardTotal * 100) / 100,
      others: Math.round(otherTotal * 100) / 100,
    },
    vouchersBreakdown: {
      receipts: receiptsCount,
      invoices: invoicesCount,
      tickets: ticketsCount,
    },
  };
}
