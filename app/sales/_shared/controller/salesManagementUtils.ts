import type { IssuedVoucher } from "@/lib/services/sales/tables.service";

import { validateCustomerDocument } from "@/lib/utils/sales-helpers";

export type TabType =
  | "tables"
  | "drinks"
  | "kitchen"
  | "payments"
  | "cashier"
  | "customers"
  | "invoices";

export interface SalesRestaurantConfig {
  name?: string;
  commercialName?: string;
  ruc?: string;
  address?: string;
  city?: string;
  phone?: string;
  ticketFooter?: string;
  yapePhone?: string;
  yapeName?: string;
  yapeQrImageUrl?: string;
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function isSalesRestaurantConfig(value: unknown): value is SalesRestaurantConfig {
  if (!isRecord(value)) return false;
  return [
    "name",
    "commercialName",
    "ruc",
    "address",
    "city",
    "phone",
    "ticketFooter",
    "yapePhone",
    "yapeName",
    "yapeQrImageUrl",
  ].every((key) => value[key] === undefined || typeof value[key] === "string");
}

export function getErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message) return error.message;
  if (isRecord(error) && typeof error.message === "string" && error.message) {
    return error.message;
  }
  return fallback;
}

export const SALES_TABS = new Set<TabType>([
  "tables",
  "drinks",
  "kitchen",
  "payments",
  "cashier",
  "customers",
  "invoices",
]);

export const KITCHEN_STATUS_LABELS: Record<string, string> = {
  Preparing: "Preparando",
  Served: "Servido",
};

const GATEWAY_PROVIDERS: Record<string, string> = {
  yape: "yape_directo",
  pos: "pos_fisico",
};

const GATEWAY_MODES: Record<string, "tap_to_pay" | "qr" | "manual"> = {
  pos: "tap_to_pay",
  yape: "qr",
};

export function buildPaymentGateway(method: string) {
  return {
    provider: GATEWAY_PROVIDERS[method] ?? "efectivo",
    mode: GATEWAY_MODES[method] ?? "manual",
  };
}

export function resolvePaymentTypeId(
  paymentTypes: Array<{
    id: number;
    name: string;
  }>,
  method: string,
): number {
  const found = paymentTypes.find((t) => {
    const n = t.name.toLowerCase();
    if (method === "efectivo") return n.includes("efectivo");
    if (method === "yape") return n.includes("yape");
    if (method === "pos") return n.includes("pos") || n.includes("tarjeta");
    return false;
  });
  return found?.id || (paymentTypes[0]?.id ?? 1);
}

export function validateMixedPaymentParts(
  parts: Array<{
    paymentTypeId: number;
    amount: string;
  }>,
  expectedTotal: number,
):
  | {
      ok: true;
      payments: Array<{
        paymentTypeId: number;
        amount: number;
      }>;
    }
  | {
      ok: false;
      error: string;
    } {
  const valid = parts
    .map((p) => ({
      paymentTypeId: p.paymentTypeId,
      amount: Math.round((Number(p.amount) || 0) * 100) / 100,
    }))
    .filter((p) => p.amount > 0);
  if (valid.length < 2) {
    return {
      ok: false,
      error:
        "Para pagar en partes debe ingresar al menos 2 formas de pago con montos mayores a S/ 0.",
    };
  }
  const sum = Math.round(valid.reduce((acc, p) => acc + p.amount, 0) * 100) / 100;
  if (Math.abs(sum - expectedTotal) > 0.05) {
    return {
      ok: false,
      error: `La suma de las partes (S/ ${sum.toFixed(2)}) debe coincidir con el total de la cuenta (S/ ${expectedTotal.toFixed(2)}).`,
    };
  }
  return { ok: true, payments: valid };
}

export function buildOrderSuccessMessage(
  isTakeaway: boolean,
  tableNumber: number | undefined,
  additionalCount: number,
): string {
  if (isTakeaway) return "Pedido para llevar registrado con éxito.";
  if (additionalCount > 0) {
    return `Mesa ${tableNumber} ocupada con ${additionalCount} mesa(s) unida(s). Comanda enviada a cocina.`;
  }
  return `Mesa ${tableNumber} ocupada. Comanda enviada a cocina.`;
}

export function validateWaiterCustomerInput(
  voucherType: "Boleta" | "Factura",
  doc: string,
  name: string,
): string | null {
  const docClean = doc.trim();
  if (voucherType === "Factura") {
    if (!/^\d{11}$/.test(docClean)) {
      return "Para emitir Factura en mesa debe ingresar un RUC válido de 11 dígitos.";
    }
    if (!name.trim()) {
      return "Debe ingresar la Razón Social del cliente para emitir Factura.";
    }
    return null;
  }
  if (docClean.length > 0 && !/^\d{8}$/.test(docClean)) {
    return "El DNI debe tener exactamente 8 dígitos numéricos (o déjelo en blanco para Clientes Varios).";
  }
  return null;
}

export function validateCounterCustomerInput(
  voucherType: "Boleta" | "Factura",
  doc: string,
): string | null {
  const trimmed = doc.trim();
  if (trimmed) {
    const personType = voucherType === "Factura" ? "Legal" : "Natural";
    const docValidation = validateCustomerDocument(personType, trimmed);
    if (!docValidation.isValid) {
      return docValidation.error || "Documento de cliente no válido.";
    }
    return null;
  }
  if (voucherType === "Factura") {
    return "Para emitir Factura es obligatorio ingresar un RUC válido de 11 dígitos.";
  }
  return null;
}

export function keyedVoucherItems(items: IssuedVoucher["items"]) {
  const occurrences = new Map<string, number>();
  return items.map((item) => {
    const signature = JSON.stringify([item.name, item.quantity, item.unitPrice, item.notes]);
    const occurrence = occurrences.get(signature) ?? 0;
    occurrences.set(signature, occurrence + 1);
    return { item, key: `${signature}:${occurrence}` };
  });
}
