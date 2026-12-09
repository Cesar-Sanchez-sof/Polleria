/**
 * Automatic journal posting for sales and purchases (PCGE / SUNAT academic model).
 *
 * Sale → 3 journal entries:
 *  1. Provisión de la venta: 12 (DEBE) / 40 IGV + 70 Ventas (HABER)
 *  2. Costo de ventas: 69 (DEBE) / 20 Mercaderías, 21 Productos terminados o 24 Materias primas (HABER),
 *     valorizado con el costo promedio de lo vendido (ver `buildSaleCostLines`)
 *  3. Cobro: 10 Caja/Bancos (DEBE) / 12 (HABER)
 *
 * Purchase voucher → 3 journal entries:
 *  1. Provisión de la compra: 60 Compras + 40 IGV crédito (DEBE) / 42 Cuentas por pagar (HABER)
 *  2. Destino / ingreso al almacén: 20 Inventario (DEBE) / 61 Variación de inventarios (HABER)
 *  3. Pago (solo Contado o al registrar el pago en crédito): 42 (DEBE) / 10 Caja/Bancos (HABER)
 *
 * Transformation → 1 journal entry in the general journal ("Operaciones varias"):
 *  21 Productos terminados (DEBE) / 24 Materias primas (y 20/21 si el insumo no es materia prima) (HABER)
 */
import { Prisma } from "@prisma/client";
import {
  buildClosingLines,
  CLOSING_BOOK,
  ClosedPeriodError,
  RETAINED_EARNINGS_CODE,
} from "@/lib/accounting/closing";
import { prisma } from "@/lib/prisma";

type Tx = Prisma.TransactionClient;

const ACCOUNT_CODES = {
  cash: "101",
  digitalWallet: "102",
  banks: "104",
  receivables: "121",
  igvPayable: "401",
  merchandise: "201",
  rawMaterials: "241",
  finishedProducts: "211", // Productos terminados (lo que sale de una transformación)
  purchases: "601", // Compras (Elemento 6)
  inventoryVariation: "611", // Variación de inventarios (Elemento 6 — cuenta correctora)
  payables: "421",
  igvCredit: "40111", // IGV - Cuenta propia (Elemento 4)
  sales: "701",
  costOfSales: "691",
  otherExpenses: "659", // Otros Gastos de Gestión (salidas de caja chica / emergencias / faltantes)
  otherIncomes: "701", // Ventas / Otros ingresos (sobrantes de caja)
} as const;

const BOOK_SALES = "Ventas";
const BOOK_PURCHASES = "Compras";
const BOOK_CASH = "Caja y bancos";

function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

export function toPeruDateOnly(date: Date): Date {
  // Si la fecha ya está en medianoche UTC (como un campo @db.Date leído de Prisma o creado con Date.UTC),
  // ya representa el día calendario YYYY-MM-DD y NO debe restársele el offset de huso horario (-5h),
  // de lo contrario caería erróneamente a las 19:00 del día anterior.
  if (
    date.getUTCHours() === 0 &&
    date.getUTCMinutes() === 0 &&
    date.getUTCSeconds() === 0 &&
    date.getUTCMilliseconds() === 0
  ) {
    return date;
  }
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Lima",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  const [year, month, day] = formatter.format(date).split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

function toUtcDateOnly(date: Date): Date {
  return toPeruDateOnly(date);
}

function getCodePrefix(date: Date): string {
  const d = toPeruDateOnly(date);
  const year = d.getUTCFullYear();
  const month = String(d.getUTCMonth() + 1).padStart(2, "0");
  return `MISC/${year}/${month}/`;
}

async function nextJournalCode(tx: Tx, date: Date): Promise<string> {
  const prefix = getCodePrefix(date);
  const existing = await tx.journalEntry.findMany({
    where: { code: { startsWith: prefix } },
    select: { code: true },
  });
  const maxNumber = existing.reduce((highest, entry) => {
    const parsed = Number.parseInt(entry.code.slice(prefix.length), 10);
    return Number.isNaN(parsed) ? highest : Math.max(highest, parsed);
  }, 0);

  const nextNum = maxNumber + 1;
  const candidate = `${prefix}${String(nextNum).padStart(4, "0")}`;
  if (candidate.length <= 20) return candidate;

  for (let n = maxNumber + 1; n <= maxNumber + 80; n++) {
    const candidate = `${prefix}${String(n).padStart(4, "0")}`;
    if (candidate.length > 20) break;
    const clash = await tx.journalEntry.findUnique({
      where: { code: candidate },
      select: { id: true },
    });
    if (!clash) return candidate;
  }
  throw new Error("No se pudo generar un código de asiento contable.");
}

async function resolveAccountIds(tx: Tx, codes: string[]): Promise<Map<string, number>> {
  const unique = [...new Set(codes)];
  const accounts = await tx.accountingAccount.findMany({
    where: { code: { in: unique }, active: true },
    select: { id: true, code: true },
  });
  const map = new Map(accounts.map((a) => [a.code, a.id]));
  const missing = unique.filter((c) => !map.has(c));
  if (missing.length > 0) {
    for (const code of missing) {
      const defaultName =
        code === "659"
          ? "Otros Gastos de Gestión"
          : code === "101"
            ? "Caja"
            : code === "102"
              ? "Billeteras Digitales (Yape)"
              : code === "104"
                ? "Bancos - Cuentas Corrientes"
                : code === "211"
                  ? "Productos Terminados"
                  : code === "701"
                    ? "Ventas de Mercaderías"
                    : code === "141"
                      ? "Adelantos de Remuneraciones al Personal"
                      : code === "627"
                        ? "Seguridad y Previsión Social (EsSalud/SIS)"
                        : code === "4031"
                          ? "EsSalud por Pagar"
                          : code === "4032"
                            ? "ONP por Pagar"
                            : code === "407"
                              ? "Administradoras de Fondos de Pensiones por Pagar"
                              : code === "411"
                                ? "Remuneraciones por Pagar"
                                : code === "621"
                                  ? "Gastos de Personal"
                                  : code === "6214"
                                    ? "Gratificaciones y Bonificación Extraordinaria"
                                    : code === "6215"
                                      ? "Vacaciones"
                                      : code === "6251"
                                        ? "Compensación por Tiempo de Servicios (CTS)"
                                        : `Cuenta ${code}`;
      const defaultType =
        code.startsWith("1") || code.startsWith("2")
          ? "Activo"
          : code.startsWith("4")
            ? "Pasivo"
            : code.startsWith("6")
              ? "Gasto"
              : "Ingreso";
      const created = await tx.accountingAccount.upsert({
        where: { code },
        update: { active: true },
        create: { code, name: defaultName, type: defaultType, active: true },
        select: { id: true, code: true },
      });
      map.set(created.code, created.id);
    }
  }
  return map;
}

/**
 * Periodo en el que cae la fecha. Si no existe se usa el último abierto (o se crea el del mes).
 * Lanza `ClosedPeriodError` si el periodo de esa fecha está cerrado: ningún asiento entra en un mes cerrado.
 */
async function ensureOpenPeriod(tx: Tx, date: Date): Promise<number> {
  let period = await tx.accountingPeriod.findFirst({
    where: { startDate: { lte: date }, endDate: { gte: date } },
  });
  if (period && period.status === "CLOSED") {
    throw new ClosedPeriodError();
  }
  if (!period) {
    period = await tx.accountingPeriod.findFirst({
      where: { status: "OPEN" },
      orderBy: { startDate: "desc" },
    });
  }
  if (!period) {
    const d = toPeruDateOnly(date);
    const year = d.getUTCFullYear();
    const month = d.getUTCMonth();
    const start = new Date(Date.UTC(year, month, 1, 0, 0, 0));
    const end = new Date(Date.UTC(year, month + 1, 0, 23, 59, 59));
    period = await tx.accountingPeriod.create({
      data: {
        startDate: start,
        endDate: end,
        status: "OPEN",
      },
    });
  }
  return period.id;
}

async function createBalancedEntry(
  tx: Tx,
  input: {
    date: Date;
    description: string;
    book: string;
    responsible?: string;
    observation?: string;
    salesInvoiceId?: number;
    purchaseInvoiceId?: number;
    debitAccountId: number;
    creditAccountId: number;
    amount: number;
    debitLineDescription?: string;
    creditLineDescription?: string;
    periodId?: number;
  },
): Promise<number> {
  const amount = round2(input.amount);
  if (amount <= 0) {
    throw new Error(`Importe de asiento inválido para: ${input.description}`);
  }

  let createdId: number | null = null;
  const periodId = input.periodId ?? (await ensureOpenPeriod(tx, input.date));

  for (let attempt = 0; attempt < 5 && createdId === null; attempt++) {
    try {
      const entry = await tx.journalEntry.create({
        data: {
          code: await nextJournalCode(tx, input.date),
          entryDate: input.date,
          description: input.description.slice(0, 200),
          book: input.book,
          responsible: input.responsible ?? "Sistema ERP",
          observation: input.observation?.slice(0, 200) ?? null,
          status: true,
          periodId,
          salesInvoiceId: input.salesInvoiceId ?? null,
          purchaseInvoiceId: input.purchaseInvoiceId ?? null,
          entryDetails: {
            create: [
              {
                accountId: input.debitAccountId,
                description: (input.debitLineDescription ?? input.description).slice(0, 200),
                debit: amount,
                credit: 0,
              },
              {
                accountId: input.creditAccountId,
                description: (input.creditLineDescription ?? input.description).slice(0, 200),
                debit: 0,
                credit: amount,
              },
            ],
          },
        },
        select: { id: true },
      });
      createdId = entry.id;
    } catch (err) {
      const code =
        err && typeof err === "object" && "code" in err
          ? (err as { code?: string }).code
          : undefined;
      if (code !== "P2002") throw err;
    }
  }

  if (createdId === null) {
    throw new Error(`No se pudo registrar el asiento: ${input.description}`);
  }
  return createdId;
}

export interface PaymentAccountTarget {
  accountId: number;
  accountCode: string;
  label: string;
}

export function pickPaymentAccountTarget(
  accounts: Map<string, number>,
  paymentMethodName: string,
): PaymentAccountTarget {
  const name = (paymentMethodName || "").toLowerCase();
  if (name.includes("yape") || name.includes("billetera")) {
    const accountId =
      accounts.get(ACCOUNT_CODES.digitalWallet) ?? accounts.get(ACCOUNT_CODES.banks)!;
    return {
      accountId,
      accountCode: ACCOUNT_CODES.digitalWallet,
      label: "Billetera Digital (Yape)",
    };
  }
  if (
    name.includes("tarjeta") ||
    name.includes("pos") ||
    name.includes("visa") ||
    name.includes("mastercard") ||
    name.includes("tap")
  ) {
    const accountId = accounts.get(ACCOUNT_CODES.banks)!;
    return {
      accountId,
      accountCode: ACCOUNT_CODES.banks,
      label: "Bancos / POS Tarjetas",
    };
  }
  if (name.includes("efectivo") || name.includes("cash")) {
    const accountId = accounts.get(ACCOUNT_CODES.cash)!;
    return {
      accountId,
      accountCode: ACCOUNT_CODES.cash,
      label: "Caja Efectivo",
    };
  }
  const accountId = accounts.get(ACCOUNT_CODES.banks) ?? accounts.get(ACCOUNT_CODES.cash)!;
  return {
    accountId,
    accountCode: ACCOUNT_CODES.banks,
    label: "Caja y Bancos",
  };
}

export function pickCashOrBankAccountId(
  accounts: Map<string, number>,
  paymentMethodName: string,
): number {
  return pickPaymentAccountTarget(accounts, paymentMethodName).accountId;
}

export interface PostSaleJournalInput {
  salesInvoiceId: number;
  /** Pedido vendido. Con él se calcula el costo de ventas real; sin él no se registra costo. */
  orderId?: number;
  voucherCode: string;
  entryDate?: Date;
  /** Net taxable base (without IGV). */
  subtotal: number;
  igv: number;
  total: number;
  paymentMethodName: string;
  payments?: Array<{ name: string; amount: number }>;
  responsible?: string;
}

/**
 * Posts the 5 academic journal entries for a registered sale.
 * Must run inside the same Prisma transaction as the sale voucher.
 */
export async function postSaleJournalEntries(
  tx: Tx,
  input: PostSaleJournalInput,
): Promise<number[]> {
  const subtotal = round2(input.subtotal);
  const igv = round2(input.igv);
  const total = round2(input.total);
  if (subtotal <= 0 || total <= 0) {
    throw new Error("No se pueden generar asientos de venta con totales en cero.");
  }

  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.cash,
    ACCOUNT_CODES.digitalWallet,
    ACCOUNT_CODES.banks,
    ACCOUNT_CODES.receivables,
    ACCOUNT_CODES.igvPayable,
    ACCOUNT_CODES.sales,
    ACCOUNT_CODES.costOfSales,
    ACCOUNT_CODES.merchandise,
    ACCOUNT_CODES.finishedProducts,
    ACCOUNT_CODES.rawMaterials,
  ]);

  const date = toUtcDateOnly(input.entryDate ?? new Date());
  const ref = input.voucherCode;
  const isInvoice = ref.startsWith("F");
  const docTypeLabel = isInvoice ? "Factura" : "Boleta";
  const ids: number[] = [];
  const periodId = await ensureOpenPeriod(tx, date);

  // 1) Provisión de la venta (Facturación) – registra derecho de cobro, IGV y venta neta
  const provisionEntry = await tx.journalEntry.create({
    data: {
      code: await nextJournalCode(tx, date),
      entryDate: date,
      periodId,
      description: `Provisión de ${docTypeLabel} ${ref}`,
      book: BOOK_SALES,
      responsible: input.responsible,
      salesInvoiceId: input.salesInvoiceId,
      observation: `Asiento 1/5 — Provisión de ${docTypeLabel} (incluye IGV y venta neta)`,
      status: true,
      entryDetails: {
        create: [
          {
            accountId: accounts.get(ACCOUNT_CODES.receivables)!,
            description: `Cuentas por cobrar comerciales – ${docTypeLabel} ${ref}`,
            debit: total,
            credit: 0,
          },
          {
            accountId: accounts.get(ACCOUNT_CODES.igvPayable)!,
            description: "IGV por pagar",
            debit: 0,
            credit: igv,
          },
          {
            accountId: accounts.get(ACCOUNT_CODES.sales)!,
            description: "Ventas netas",
            debit: 0,
            credit: subtotal,
          },
        ],
      },
    },
    select: { id: true },
  });
  ids.push(provisionEntry.id);

  // 2) Cobro: ingresa a cuenta diferenciada según método de pago (Tarjeta POS: 104, Yape: 102, Efectivo: 101)
  if (input.payments && input.payments.length > 1) {
    for (const [idx, part] of input.payments.entries()) {
      const target = pickPaymentAccountTarget(accounts, part.name);
      ids.push(
        await createBalancedEntry(tx, {
          date,
          periodId,
          description: `Cobro parcial (${part.name}) ${ref}`,
          book: BOOK_CASH,
          responsible: input.responsible,
          salesInvoiceId: input.salesInvoiceId,
          observation: `Asiento 2/5 — Cobro ${docTypeLabel} parte ${idx + 1}/${input.payments.length} (${part.name}) [Cuenta ${target.accountCode}]`,
          debitAccountId: target.accountId,
          creditAccountId: accounts.get(ACCOUNT_CODES.receivables)!,
          amount: part.amount,
          debitLineDescription: `Ingreso a ${target.label}`,
          creditLineDescription: "Cancelación de cuenta por cobrar",
        }),
      );
    }
  } else {
    const target = pickPaymentAccountTarget(accounts, input.paymentMethodName);
    ids.push(
      await createBalancedEntry(tx, {
        date,
        periodId,
        description: `Cobro ${docTypeLabel} ${ref} (${target.label})`,
        book: BOOK_CASH,
        responsible: input.responsible,
        salesInvoiceId: input.salesInvoiceId,
        observation: `Asiento 2/5 — Cobro ${docTypeLabel} (${input.paymentMethodName || "pago"}) [Cuenta ${target.accountCode}]`,
        debitAccountId: target.accountId,
        creditAccountId: accounts.get(ACCOUNT_CODES.receivables)!,
        amount: total,
        debitLineDescription: `Ingreso a ${target.label}`,
        creditLineDescription: "Cancelación de cuenta por cobrar",
      }),
    );
  }

  // 3) Costo de ventas: lo que costó lo vendido, una baja por cada cuenta de inventario de origen
  const costLines = input.orderId
    ? buildSaleCostLines(await loadSaleCostItems(tx, input.orderId))
    : [];
  for (const cost of costLines) {
    const label = SALE_COST_LABELS[cost.accountCode] ?? "inventario";
    ids.push(
      await createBalancedEntry(tx, {
        date,
        periodId,
        description: `Costo de ventas (${label}) ${ref}`,
        book: BOOK_SALES,
        responsible: input.responsible,
        salesInvoiceId: input.salesInvoiceId,
        observation: `Costo de ventas y baja de ${label} [Cuenta ${cost.accountCode}]`,
        debitAccountId: accounts.get(ACCOUNT_CODES.costOfSales)!,
        creditAccountId: accounts.get(cost.accountCode)!,
        amount: cost.amount,
        debitLineDescription: `Costo de ventas — ${label}`,
        creditLineDescription: `Salida de inventario de ${label}`,
      }),
    );
  }

  return ids;
}

const SALE_COST_LABELS: Record<string, string> = {
  [ACCOUNT_CODES.merchandise]: "mercadería",
  [ACCOUNT_CODES.finishedProducts]: "productos terminados",
  [ACCOUNT_CODES.rawMaterials]: "materias primas",
};

/** Orden fijo de los asientos de costo, para que no dependan del orden de los platos en el pedido. */
const SALE_COST_ACCOUNT_ORDER = [
  ACCOUNT_CODES.merchandise,
  ACCOUNT_CODES.finishedProducts,
  ACCOUNT_CODES.rawMaterials,
];

export interface SaleCostItem {
  quantity: number;
  /** Costo unitario que quedó anotado al descontar el stock de la venta (promedio de ese momento). */
  recordedUnitCost: number | null;
  product: {
    type: "RawMaterial" | "FinishedProduct";
    averageCost: number;
    /** Ingredientes por unidad, con su costo unitario. Vacío si el producto no tiene receta. */
    recipe: Array<{ quantityRequired: number; unitCost: number }>;
  };
}

function unitCostOf(item: SaleCostItem): number {
  if (item.recordedUnitCost && item.recordedUnitCost > 0) return item.recordedUnitCost;
  if (item.product.averageCost > 0) return item.product.averageCost;
  return item.product.recipe.reduce((sum, r) => sum + r.quantityRequired * r.unitCost, 0);
}

/**
 * Costo de lo vendido agrupado por la cuenta de inventario de la que sale (201, 211 o 241).
 * Cada línea se valoriza con el costo registrado en la venta; si no hay, con el costo promedio del producto
 * y, en último caso, con el costo de su receta. Un producto sin ningún costo conocido aporta cero.
 */
export function buildSaleCostLines(
  items: readonly SaleCostItem[],
): Array<{ accountCode: string; amount: number }> {
  const byAccount = new Map<string, number>();
  for (const item of items) {
    const amount = item.quantity * unitCostOf(item);
    if (!(amount > 0)) continue;
    const accountCode = inventoryAccountCode({
      type: item.product.type,
      hasRecipe: item.product.recipe.length > 0,
    });
    byAccount.set(accountCode, (byAccount.get(accountCode) ?? 0) + amount);
  }
  return SALE_COST_ACCOUNT_ORDER.flatMap((accountCode) => {
    const amount = round2(byAccount.get(accountCode) ?? 0);
    return amount > 0 ? [{ accountCode, amount }] : [];
  });
}

async function loadSaleCostItems(tx: Tx, orderId: number): Promise<SaleCostItem[]> {
  const rows = await tx.orderItem.findMany({
    where: { orderId },
    select: {
      quantity: true,
      product: {
        select: {
          type: true,
          averageCost: true,
          recipe: {
            where: { active: true },
            select: {
              quantityRequired: true,
              ingredient: { select: { averageCost: true, lastCost: true } },
            },
          },
        },
      },
      inventoryMovements: {
        where: { movementType: "Sale" },
        select: { quantity: true, unitCost: true },
      },
    },
  });

  return rows.map((row) => {
    const moved = row.inventoryMovements.reduce((sum, m) => sum + Number(m.quantity), 0);
    const movedCost = row.inventoryMovements.reduce(
      (sum, m) => sum + Number(m.quantity) * Number(m.unitCost ?? 0),
      0,
    );
    return {
      quantity: row.quantity,
      recordedUnitCost: moved > 0 ? movedCost / moved : null,
      product: {
        type: row.product.type,
        averageCost: Number(row.product.averageCost),
        recipe: row.product.recipe.map((r) => ({
          quantityRequired: Number(r.quantityRequired),
          unitCost: Number(r.ingredient.averageCost) || Number(r.ingredient.lastCost) || 0,
        })),
      },
    };
  });
}

export interface PostPurchaseJournalInput {
  purchaseInvoiceId: number;
  voucherLabel: string;
  entryDate?: Date;
  subtotal: number;
  igv: number;
  total: number;
  /** Contado posts payment immediately; Credito only posts purchase + IGV. */
  paymentCondition: "Contado" | "Credito";
  paymentMethodName?: string;
  responsible?: string;
  items?: Array<{
    productType: "RawMaterial" | "FinishedProduct";
    subtotalLine: number; // valor neto sin IGV de esa línea
  }>;
}

/**
 * Posts purchase journal entries when a supplier voucher is registered.
 * Contado → compra + IGV + pago (+ split inventario if needed to mirror 5-step teaching).
 * Crédito → compra + IGV (pago al registrar el pago).
 */
export async function postPurchaseJournalEntries(
  tx: Tx,
  input: PostPurchaseJournalInput,
): Promise<number[]> {
  const subtotal = round2(input.subtotal);
  const igv = round2(input.igv);
  const total = round2(input.total);
  if (subtotal <= 0 || total <= 0) {
    throw new Error("No se pueden generar asientos de compra con totales en cero.");
  }

  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.cash,
    ACCOUNT_CODES.banks,
    ACCOUNT_CODES.purchases,
    ACCOUNT_CODES.igvCredit,
    ACCOUNT_CODES.merchandise,
    ACCOUNT_CODES.rawMaterials,
    ACCOUNT_CODES.inventoryVariation,
    ACCOUNT_CODES.payables,
  ]);

  const date = toUtcDateOnly(input.entryDate ?? new Date());
  const ref = input.voucherLabel;
  const ids: number[] = [];
  const periodId = await ensureOpenPeriod(tx, date);

  // -----------------------------------------------------------------------
  // 1) Provisión de la compra (Factura del proveedor)
  //    DEBE: 60 Compras (valor neto) + 40 IGV crédito fiscal
  //    HABER: 42 Cuentas por pagar comerciales (precio total)
  // -----------------------------------------------------------------------
  const provisionPurchaseEntry = await tx.journalEntry.create({
    data: {
      code: await nextJournalCode(tx, date),
      entryDate: date,
      periodId,
      description: `Provisión de la compra ${ref}`,
      book: BOOK_PURCHASES,
      responsible: input.responsible ?? "Sistema ERP",
      purchaseInvoiceId: input.purchaseInvoiceId,
      observation: "Asiento 1/3 — Provisión de la compra (incluye IGV crédito fiscal)",
      status: true,
      entryDetails: {
        create: [
          {
            accountId: accounts.get(ACCOUNT_CODES.purchases)!,
            description: "Compras — valor neto sin impuestos",
            debit: subtotal,
            credit: 0,
          },
          {
            accountId: accounts.get(ACCOUNT_CODES.igvCredit)!,
            description: "IGV crédito fiscal (18%)",
            debit: igv,
            credit: 0,
          },
          {
            accountId: accounts.get(ACCOUNT_CODES.payables)!,
            description: "Cuentas por pagar comerciales — precio total al proveedor",
            debit: 0,
            credit: total,
          },
        ],
      },
    },
    select: { id: true },
  });
  ids.push(provisionPurchaseEntry.id);

  // -----------------------------------------------------------------------
  // 2) Destino / Ingreso al almacén
  //    Diferenciado por productType:
  //    - RawMaterial: DEBE 241 (Materias Primas) / HABER 611 (Variación de inventarios)
  //    - FinishedProduct: DEBE 201 (Mercaderías) / HABER 611 (Variación de inventarios)
  // -----------------------------------------------------------------------
  if (input.items && input.items.length > 0) {
    let rawMaterialsTotal = 0;
    let finishedProductsTotal = 0;

    for (const item of input.items) {
      const lineVal = round2(item.subtotalLine);
      if (item.productType === "RawMaterial") {
        rawMaterialsTotal += lineVal;
      } else {
        finishedProductsTotal += lineVal;
      }
    }

    rawMaterialsTotal = round2(rawMaterialsTotal);
    finishedProductsTotal = round2(finishedProductsTotal);

    const hasBoth = rawMaterialsTotal > 0 && finishedProductsTotal > 0;

    if (rawMaterialsTotal > 0) {
      ids.push(
        await createBalancedEntry(tx, {
          date,
          description: `Ingreso al almacén (materias primas) ${ref}`,
          book: BOOK_PURCHASES,
          responsible: input.responsible,
          purchaseInvoiceId: input.purchaseInvoiceId,
          observation: hasBoth
            ? "Asiento 2/N — Destino mixto: materias primas y mercaderías"
            : "Asiento 2/3 — Destino: ingreso de materias primas al inventario",
          debitAccountId: accounts.get(ACCOUNT_CODES.rawMaterials)!,
          creditAccountId: accounts.get(ACCOUNT_CODES.inventoryVariation)!,
          amount: rawMaterialsTotal,
          debitLineDescription: "Ingreso de materias primas / insumos al inventario",
          creditLineDescription: "Variación de inventarios (cuenta correctora)",
        }),
      );
    }

    if (finishedProductsTotal > 0) {
      ids.push(
        await createBalancedEntry(tx, {
          date,
          description: `Ingreso al almacén (mercaderías) ${ref}`,
          book: BOOK_PURCHASES,
          responsible: input.responsible,
          purchaseInvoiceId: input.purchaseInvoiceId,
          observation: hasBoth
            ? "Asiento 2/N — Destino mixto: materias primas y mercaderías"
            : "Asiento 2/3 — Destino: ingreso de mercaderías al inventario",
          debitAccountId: accounts.get(ACCOUNT_CODES.merchandise)!,
          creditAccountId: accounts.get(ACCOUNT_CODES.inventoryVariation)!,
          amount: finishedProductsTotal,
          debitLineDescription: "Ingreso de mercaderías al inventario",
          creditLineDescription: "Variación de inventarios (cuenta correctora)",
        }),
      );
    }

    // Si ambos son 0 (por ejemplo todos con subtotalLine <= 0), usamos el fallback
    if (rawMaterialsTotal === 0 && finishedProductsTotal === 0) {
      ids.push(
        await createBalancedEntry(tx, {
          date,
          description: `Ingreso al almacén ${ref}`,
          book: BOOK_PURCHASES,
          responsible: input.responsible,
          purchaseInvoiceId: input.purchaseInvoiceId,
          observation: "Asiento 2/3 — Destino: ingreso físico de bienes al inventario",
          debitAccountId: accounts.get(ACCOUNT_CODES.merchandise)!,
          creditAccountId: accounts.get(ACCOUNT_CODES.inventoryVariation)!,
          amount: subtotal,
          debitLineDescription: "Ingreso de mercaderías / insumos al inventario",
          creditLineDescription: "Variación de inventarios (cuenta correctora)",
        }),
      );
    }
  } else {
    // Fallback para compatibilidad
    ids.push(
      await createBalancedEntry(tx, {
        date,
        description: `Ingreso al almacén ${ref}`,
        book: BOOK_PURCHASES,
        responsible: input.responsible,
        purchaseInvoiceId: input.purchaseInvoiceId,
        observation: "Asiento 2/3 — Destino: ingreso de mercaderías al inventario",
        debitAccountId: accounts.get(ACCOUNT_CODES.merchandise)!,
        creditAccountId: accounts.get(ACCOUNT_CODES.inventoryVariation)!,
        amount: subtotal,
        debitLineDescription: "Ingreso de mercaderías / insumos al inventario",
        creditLineDescription: "Variación de inventarios (cuenta correctora)",
      }),
    );
  }

  // -----------------------------------------------------------------------
  // 3) Pago al contado (cancela la obligación con el proveedor)
  //    DEBE: 42 Cuentas por pagar
  //    HABER: 10 Caja/Bancos
  // -----------------------------------------------------------------------
  if (input.paymentCondition === "Contado") {
    const cashAccountId = pickCashOrBankAccountId(accounts, input.paymentMethodName || "Efectivo");
    ids.push(
      await createBalancedEntry(tx, {
        date,
        description: `Pago compra ${ref}`,
        book: BOOK_CASH,
        responsible: input.responsible,
        purchaseInvoiceId: input.purchaseInvoiceId,
        observation: "Asiento 3/3 — Cancelación de cuenta por pagar (contado)",
        debitAccountId: accounts.get(ACCOUNT_CODES.payables)!,
        creditAccountId: cashAccountId,
        amount: total,
        debitLineDescription: "Cancelación de cuentas por pagar al proveedor",
        creditLineDescription: "Salida de efectivo / bancos",
      }),
    );
  }

  return ids;
}

export interface PostPurchasePaymentJournalInput {
  purchaseInvoiceId: number;
  voucherLabel: string;
  amount: number;
  paymentMethodName: string;
  entryDate?: Date;
  responsible?: string;
}

/** Posts payment journal entry for a credit purchase. */
export async function postPurchasePaymentJournalEntry(
  tx: Tx,
  input: PostPurchasePaymentJournalInput,
): Promise<number> {
  const amount = round2(input.amount);
  if (amount <= 0) throw new Error("Monto de pago inválido para asiento contable.");

  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.cash,
    ACCOUNT_CODES.banks,
    ACCOUNT_CODES.payables,
  ]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());
  const cashAccountId = pickCashOrBankAccountId(accounts, input.paymentMethodName);

  return createBalancedEntry(tx, {
    date,
    description: `Pago compra a crédito ${input.voucherLabel}`,
    book: BOOK_CASH,
    responsible: input.responsible,
    purchaseInvoiceId: input.purchaseInvoiceId,
    observation: "Pago de comprobante de compra (crédito)",
    debitAccountId: accounts.get(ACCOUNT_CODES.payables)!,
    creditAccountId: cashAccountId,
    amount,
    debitLineDescription: "Cancelación parcial/total de cuentas por pagar",
    creditLineDescription: "Salida de caja / bancos",
  });
}

export interface PostInformalPurchaseJournalInput {
  informalPurchaseId: number;
  entryDate: Date;
  purchaseType: "InventoryItem" | "OperatingExpense";
  amount: number;
  description: string;
  responsible?: string;
}

/**
 * Posts a single direct journal entry for informal purchases (without voucher).
 * - InventoryItem: DEBE 241 (Materias Primas) / HABER 101 (Caja)
 * - OperatingExpense: DEBE 659 (Otros Gastos de Gestión) / HABER 101 (Caja)
 * Book: "Caja y bancos"
 */
export async function postInformalPurchaseJournalEntry(
  tx: Tx,
  input: PostInformalPurchaseJournalInput,
): Promise<number> {
  const amount = round2(input.amount);
  if (amount <= 0) {
    throw new Error("Monto de compra menor inválido para asiento contable.");
  }

  const debitCode =
    input.purchaseType === "InventoryItem"
      ? ACCOUNT_CODES.rawMaterials
      : ACCOUNT_CODES.otherExpenses;

  const accounts = await resolveAccountIds(tx, [ACCOUNT_CODES.cash, debitCode]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());

  const debitLineDesc =
    input.purchaseType === "InventoryItem"
      ? `Ingreso de materias primas / insumos (${input.description})`
      : `Gasto operativo (${input.description})`;

  return createBalancedEntry(tx, {
    date,
    description: `Compra menor #${input.informalPurchaseId} - ${input.description}`,
    book: BOOK_CASH,
    responsible: input.responsible ?? "Compras",
    observation: `Compra menor sin comprobante #${input.informalPurchaseId}`,
    debitAccountId: accounts.get(debitCode)!,
    creditAccountId: accounts.get(ACCOUNT_CODES.cash)!,
    amount,
    debitLineDescription: debitLineDesc,
    creditLineDescription: "Salida de caja (efectivo)",
  });
}

export interface AnnulInformalPurchaseJournalInput {
  informalPurchaseId: number;
  entryDate: Date;
  purchaseType: "InventoryItem" | "OperatingExpense";
  amount: number;
  reason: string;
  responsible?: string;
}

/**
 * Posts an inverse journal entry when an informal purchase is annulled.
 * - InventoryItem: DEBE 101 (Caja) / HABER 241 (Materias Primas)
 * - OperatingExpense: DEBE 101 (Caja) / HABER 659 (Otros Gastos de Gestión)
 * Book: "Caja y bancos"
 */
export async function annulInformalPurchaseJournalEntry(
  tx: Tx,
  input: AnnulInformalPurchaseJournalInput,
): Promise<number> {
  const amount = round2(input.amount);
  if (amount <= 0) {
    throw new Error("Monto de anulación inválido para asiento contable.");
  }

  const creditCode =
    input.purchaseType === "InventoryItem"
      ? ACCOUNT_CODES.rawMaterials
      : ACCOUNT_CODES.otherExpenses;

  const accounts = await resolveAccountIds(tx, [ACCOUNT_CODES.cash, creditCode]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());

  const creditLineDesc =
    input.purchaseType === "InventoryItem"
      ? `Reversión materias primas / insumos (Anulación #${input.informalPurchaseId})`
      : `Reversión gasto operativo (Anulación #${input.informalPurchaseId})`;

  return createBalancedEntry(tx, {
    date,
    description: `Anulación compra menor #${input.informalPurchaseId} - Motivo: ${input.reason}`,
    book: BOOK_CASH,
    responsible: input.responsible ?? "Compras",
    observation: `Anulación de compra menor sin comprobante #${input.informalPurchaseId}`,
    debitAccountId: accounts.get(ACCOUNT_CODES.cash)!,
    creditAccountId: accounts.get(creditCode)!,
    amount,
    debitLineDescription: "Reintegro / ingreso a caja (efectivo)",
    creditLineDescription: creditLineDesc,
  });
}

/** Convenience helper outside an existing transaction (tests / rare callers). */
export async function postSaleJournalEntriesStandalone(
  input: PostSaleJournalInput,
): Promise<number[]> {
  return prisma.$transaction((tx) => postSaleJournalEntries(tx, input), {
    maxWait: 15000,
    timeout: 45000,
  });
}

export interface PostCashSessionOpeningInput {
  sessionId: number;
  initialAmount: number;
  entryDate?: Date;
  responsible?: string;
  denominationsSummary?: string;
}

/**
 * Registra asiento contable de apertura de caja (habilitación de fondo fijo).
 * Libro: Caja y bancos
 * DEBE: 101 Caja (ingreso de efectivo a gaveta)
 * HABER: 104 Bancos / Fondos (salida de cuenta central)
 */
export async function postCashSessionOpeningJournalEntry(
  tx: Tx,
  input: PostCashSessionOpeningInput,
): Promise<number | null> {
  const amount = round2(input.initialAmount);
  if (amount <= 0) return null;

  const accounts = await resolveAccountIds(tx, [ACCOUNT_CODES.cash, ACCOUNT_CODES.banks]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());

  const observation = input.denominationsSummary
    ? `Apertura de turno de caja #${input.sessionId}. Arqueo inicial: ${input.denominationsSummary}`
    : `Apertura de turno de caja #${input.sessionId}.`;

  return createBalancedEntry(tx, {
    date,
    description: `Apertura de caja - Fondo inicial S/ ${amount.toFixed(2)} (Turno #${input.sessionId})`,
    book: BOOK_CASH,
    responsible: input.responsible ?? "Cajero",
    observation,
    debitAccountId: accounts.get(ACCOUNT_CODES.cash)!,
    creditAccountId: accounts.get(ACCOUNT_CODES.banks)!,
    amount,
    debitLineDescription: "Ingreso de efectivo a caja de salón (Fondo inicial)",
    creditLineDescription: "Habilitación de fondos para caja",
  });
}

export interface PostCashMovementExpenseInput {
  sessionId: number;
  amount: number;
  reason: string;
  entryDate?: Date;
  responsible?: string;
}

/**
 * Registra asiento contable por salida de caja por emergencia o gasto menor.
 * Libro: Caja y bancos
 * DEBE: 659 Otros Gastos de Gestión
 * HABER: 101 Caja
 */
export async function postCashMovementExpenseJournalEntry(
  tx: Tx,
  input: PostCashMovementExpenseInput,
): Promise<number> {
  const amount = round2(input.amount);
  if (amount <= 0) throw new Error("El monto de la salida de caja debe ser mayor a 0.");

  const accounts = await resolveAccountIds(tx, [ACCOUNT_CODES.otherExpenses, ACCOUNT_CODES.cash]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());

  return createBalancedEntry(tx, {
    date,
    description: `Salida de caja por emergencia: ${input.reason.slice(0, 100)} (Turno #${input.sessionId})`,
    book: BOOK_CASH,
    responsible: input.responsible ?? "Cajero",
    observation: `Egreso de caja chica - Motivo: ${input.reason}`,
    debitAccountId: accounts.get(ACCOUNT_CODES.otherExpenses)!,
    creditAccountId: accounts.get(ACCOUNT_CODES.cash)!,
    amount,
    debitLineDescription: `Gasto de emergencia: ${input.reason.slice(0, 150)}`,
    creditLineDescription: "Salida de efectivo de gaveta",
  });
}

export interface PostCashSessionClosingInput {
  sessionId: number;
  countedAmount: number;
  expectedAmount: number;
  difference: number;
  entryDate?: Date;
  responsible?: string;
  denominationsSummary?: string;
}

/**
 * Registra asiento contable por cierre y arqueo de caja registradora.
 * 1. Depósito / traslado de recaudación a Banco (104 Debe / 101 Haber).
 * 2. Si hay faltante (difference < 0): 659 Debe / 101 Haber.
 * 3. Si hay sobrante (difference > 0): 101 Debe / 701 Haber.
 */
export async function postCashSessionClosingJournalEntries(
  tx: Tx,
  input: PostCashSessionClosingInput,
): Promise<number[]> {
  const entryIds: number[] = [];
  const counted = round2(input.countedAmount);
  const diff = round2(input.difference);
  const date = toUtcDateOnly(input.entryDate ?? new Date());

  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.cash,
    ACCOUNT_CODES.banks,
    ACCOUNT_CODES.otherExpenses,
    ACCOUNT_CODES.otherIncomes,
  ]);

  // 1. Depósito o arqueo de cierre a Banco/Custodia
  if (counted > 0) {
    const depositEntryId = await createBalancedEntry(tx, {
      date,
      description: `Cierre y arqueo de caja - Recaudación depositada/custodia S/ ${counted.toFixed(2)} (Turno #${input.sessionId})`,
      book: BOOK_CASH,
      responsible: input.responsible ?? "Cajero",
      observation: input.denominationsSummary
        ? `Arqueo físico de cierre: ${input.denominationsSummary}`
        : `Cierre de turno #${input.sessionId}`,
      debitAccountId: accounts.get(ACCOUNT_CODES.banks)!,
      creditAccountId: accounts.get(ACCOUNT_CODES.cash)!,
      amount: counted,
      debitLineDescription: "Traslado / Depósito de efectivo recaudado",
      creditLineDescription: "Liquidación y descarga de efectivo de caja",
    });
    entryIds.push(depositEntryId);
  }

  // 2. Registro de Faltante
  if (diff < -0.01) {
    const absDiff = Math.abs(diff);
    const missingId = await createBalancedEntry(tx, {
      date,
      description: `Ajuste por Faltante de caja en arqueo S/ ${absDiff.toFixed(2)} (Turno #${input.sessionId})`,
      book: BOOK_CASH,
      responsible: input.responsible ?? "Cajero",
      observation: `Descuadre en arqueo de cierre: Faltante de S/ ${absDiff.toFixed(2)}`,
      debitAccountId: accounts.get(ACCOUNT_CODES.otherExpenses)!,
      creditAccountId: accounts.get(ACCOUNT_CODES.cash)!,
      amount: absDiff,
      debitLineDescription: "Faltante de caja registrado en arqueo",
      creditLineDescription: "Ajuste de faltante en caja",
    });
    entryIds.push(missingId);
  } else if (diff > 0.01) {
    // 3. Registro de Sobrante
    const surplusId = await createBalancedEntry(tx, {
      date,
      description: `Ajuste por Sobrante de caja en arqueo S/ ${diff.toFixed(2)} (Turno #${input.sessionId})`,
      book: BOOK_CASH,
      responsible: input.responsible ?? "Cajero",
      observation: `Descuadre en arqueo de cierre: Sobrante de S/ ${diff.toFixed(2)}`,
      debitAccountId: accounts.get(ACCOUNT_CODES.cash)!,
      creditAccountId: accounts.get(ACCOUNT_CODES.otherIncomes)!,
      amount: diff,
      debitLineDescription: "Ajuste de sobrante en caja",
      creditLineDescription: "Sobrante de caja registrado en arqueo",
    });
    entryIds.push(surplusId);
  }

  return entryIds;
}

const BOOK_GENERAL_JOURNAL = "Operaciones varias";

/** Cuenta de inventario de un producto: materia prima (241), producto transformado (211) o mercadería (201). */
export function inventoryAccountCode(product: {
  type: "RawMaterial" | "FinishedProduct";
  hasRecipe: boolean;
}): string {
  if (product.type === "RawMaterial") return ACCOUNT_CODES.rawMaterials;
  return product.hasRecipe ? ACCOUNT_CODES.finishedProducts : ACCOUNT_CODES.merchandise;
}

export interface PostTransformationJournalInput {
  transformationId: number;
  /** Lote visible en el asiento, por ejemplo `TR-12`. */
  label: string;
  entryDate?: Date;
  /** Valor consumido (cantidad × costo promedio), agrupado por la cuenta de inventario de origen. */
  consumed: Array<{ accountCode: string; amount: number }>;
  responsible?: string;
}

const TRANSFORMATION_ENTRY_PREFIX = "Transformación de insumos";

/**
 * Asiento de una transformación en el diario general: el valor de los insumos consumidos pasa de sus cuentas
 * de inventario (241/201) a productos terminados (211). Devuelve `[]` cuando no hay costo que trasladar.
 */
export async function postTransformationJournalEntries(
  tx: Tx,
  input: PostTransformationJournalInput,
): Promise<number[]> {
  const byAccount = new Map<string, number>();
  for (const line of input.consumed) {
    const amount = round2(line.amount);
    if (amount <= 0) continue;
    byAccount.set(line.accountCode, round2((byAccount.get(line.accountCode) ?? 0) + amount));
  }
  const total = round2([...byAccount.values()].reduce((sum, v) => sum + v, 0));
  if (total <= 0) return [];

  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.finishedProducts,
    ...byAccount.keys(),
  ]);
  const date = toUtcDateOnly(input.entryDate ?? new Date());
  const periodId = await ensureOpenPeriod(tx, date);

  const entry = await tx.journalEntry.create({
    data: {
      code: await nextJournalCode(tx, date),
      entryDate: date,
      periodId,
      description: `${TRANSFORMATION_ENTRY_PREFIX} ${input.label}`,
      book: BOOK_GENERAL_JOURNAL,
      responsible: input.responsible ?? "Sistema ERP",
      transformationId: input.transformationId,
      observation: `Traslado de insumos a productos terminados — lote ${input.label}`,
      status: true,
      entryDetails: {
        create: [
          {
            accountId: accounts.get(ACCOUNT_CODES.finishedProducts)!,
            description: "Ingreso de productos terminados",
            debit: total,
            credit: 0,
          },
          ...[...byAccount.entries()].map(([code, amount]) => ({
            accountId: accounts.get(code)!,
            description: `Consumo de insumos de la cuenta ${code}`,
            debit: 0,
            credit: amount,
          })),
        ],
      },
    },
    select: { id: true },
  });
  return [entry.id];
}

/**
 * Anulación de una transformación: genera el asiento inverso de los que se registraron para ese lote
 * (los lotes anteriores a este asiento no tienen ninguno y devuelven `[]`).
 */
export async function reverseTransformationJournalEntries(
  tx: Tx,
  input: {
    transformationId: number;
    label: string;
    reason: string;
    entryDate?: Date;
    responsible?: string;
  },
): Promise<number[]> {
  const originals = await tx.journalEntry.findMany({
    where: {
      transformationId: input.transformationId,
      status: true,
      description: { startsWith: TRANSFORMATION_ENTRY_PREFIX },
    },
    include: { entryDetails: true },
  });
  if (originals.length === 0) return [];

  const date = toUtcDateOnly(input.entryDate ?? new Date());
  const periodId = await ensureOpenPeriod(tx, date);
  const ids: number[] = [];
  for (const original of originals) {
    const entry = await tx.journalEntry.create({
      data: {
        code: await nextJournalCode(tx, date),
        entryDate: date,
        periodId,
        description: `Anulación de transformación ${input.label}`,
        book: BOOK_GENERAL_JOURNAL,
        responsible: input.responsible ?? "Sistema ERP",
        transformationId: input.transformationId,
        observation: `Reversión del asiento ${original.code}: ${input.reason}`.slice(0, 200),
        status: true,
        entryDetails: {
          create: original.entryDetails.map((d) => ({
            accountId: d.accountId,
            description: `Reversión: ${d.description ?? ""}`.slice(0, 200),
            debit: Number(d.credit),
            credit: Number(d.debit),
          })),
        },
      },
      select: { id: true },
    });
    ids.push(entry.id);
  }
  return ids;
}

/**
 * Asiento de cierre del ejercicio: lleva a cero las cuentas de ingresos, gastos y costos del año (1 de enero
 * hasta el fin del periodo) y deja la utilidad o pérdida en Resultados acumulados. Devuelve `null` si el año
 * no tuvo movimientos de resultados. Va fechado el último día del periodo y no se cuenta como actividad
 * del mes en los reportes de resultados.
 */
export async function postYearEndClosingEntry(
  tx: Tx,
  input: { periodId: number; endDate: Date; responsible?: string },
): Promise<{ id: number; code: string; result: number } | null> {
  const date = toUtcDateOnly(input.endDate);
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));

  const grouped = await tx.journalEntryDetail.groupBy({
    by: ["accountId"],
    where: {
      entry: {
        status: true,
        book: { not: CLOSING_BOOK },
        entryDate: { gte: yearStart, lte: date },
      },
      account: { type: { in: ["Ingreso", "Gasto", "Costo"] } },
    },
    _sum: { debit: true, credit: true },
  });
  if (grouped.length === 0) return null;

  const accounts = await tx.accountingAccount.findMany({
    where: { id: { in: grouped.map((g) => g.accountId) } },
    select: { id: true, type: true },
  });
  const typeById = new Map(accounts.map((a) => [a.id, a.type]));
  const retained = await resolveAccountIds(tx, [RETAINED_EARNINGS_CODE]);

  const closing = buildClosingLines(
    grouped.map((g) => ({
      accountId: g.accountId,
      type: typeById.get(g.accountId) ?? "",
      debit: Number(g._sum.debit ?? 0),
      credit: Number(g._sum.credit ?? 0),
    })),
    retained.get(RETAINED_EARNINGS_CODE)!,
  );
  if (!closing) return null;

  const code = await nextJournalCode(tx, date);
  const entry = await tx.journalEntry.create({
    data: {
      code,
      entryDate: date,
      periodId: input.periodId,
      description: `Cierre del ejercicio ${date.getUTCFullYear()}`,
      book: CLOSING_BOOK,
      responsible: input.responsible ?? "Sistema ERP",
      observation: `${closing.result >= 0 ? "Utilidad" : "Pérdida"} del ejercicio trasladada a Resultados acumulados`,
      status: true,
      entryDetails: {
        create: closing.lines.map((line) => ({
          accountId: line.accountId,
          description: line.description,
          debit: line.debit,
          credit: line.credit,
        })),
      },
    },
    select: { id: true },
  });
  return { id: entry.id, code, result: closing.result };
}

/** Anula el asiento de cierre de un periodo (al reabrirlo) para que se vuelva a calcular al cerrar de nuevo. */
export async function annulYearEndClosingEntry(tx: Tx, periodId: number): Promise<number> {
  const { count } = await tx.journalEntry.updateMany({
    where: { periodId, book: CLOSING_BOOK, status: true },
    data: { status: false, observation: "Anulado: el período se reabrió" },
  });
  return count;
}

// =====================================================================
// RECURSOS HUMANOS: adelantos de sueldo y planilla
// =====================================================================

const BOOK_PAYROLL = "Planillas";

export const PAYROLL_ACCOUNTS = {
  salaries: "6211", // Sueldos y salarios
  essaludExpense: "6271", // Régimen de prestaciones de salud
  sctrExpense: "6273", // Seguro complementario de trabajo de riesgo
  lifeInsuranceExpense: "6274", // Vida Ley y otros seguros
  incomeTax: "4017", // Renta de 5.ª categoría por pagar
  essalud: "4031", // EsSalud por pagar
  onp: "4032", // ONP por pagar
  afp: "407", // AFP por pagar
  salariesPayable: "411", // Remuneraciones por pagar
  insurersPayable: "461", // Primas por pagar a aseguradoras
  advances: "141", // Adelantos de remuneraciones al personal
  gratifications: "6214", // Gratificaciones (Ley 27735) y bonificación extraordinaria 9 %
  vacations: "6215", // Vacaciones (gozadas, truncas y no gozadas)
  cts: "6251", // Compensación por tiempo de servicios
  severance: "659", // Indemnización por despido arbitrario (Otros gastos de gestión)
} as const;

export interface JournalLineInput {
  accountCode: string;
  debit?: number;
  credit?: number;
  description: string;
}

/**
 * Asiento de varias líneas. Agrupa por cuenta y lado, omite importes en cero y exige que
 * cuadre (Debe = Haber). El periodo contable de la fecha no debe estar cerrado.
 */
export async function postJournalEntryLines(
  tx: Tx,
  input: {
    date: Date;
    description: string;
    book: string;
    responsible?: string;
    observation?: string;
    payrollPeriodId?: number;
    lines: JournalLineInput[];
  },
): Promise<number> {
  const lines = input.lines
    .map((l) => ({ ...l, debit: round2(l.debit ?? 0), credit: round2(l.credit ?? 0) }))
    .filter((l) => l.debit > 0 || l.credit > 0);
  const debit = round2(lines.reduce((s, l) => s + l.debit, 0));
  const credit = round2(lines.reduce((s, l) => s + l.credit, 0));
  if (lines.length < 2 || debit <= 0) throw new Error(`Asiento sin importes: ${input.description}`);
  if (Math.abs(debit - credit) > 0.009) {
    throw new Error(
      `El asiento "${input.description}" no cuadra (Debe ${debit.toFixed(2)} ≠ Haber ${credit.toFixed(2)})`,
    );
  }

  const date = toUtcDateOnly(input.date);
  const period = await tx.accountingPeriod.findFirst({
    where: { startDate: { lte: date }, endDate: { gte: date } },
  });
  if (period?.status === "CLOSED") {
    throw new Error(
      "El periodo contable de esa fecha está cerrado: no se pueden registrar asientos",
    );
  }
  const periodId = period?.id ?? (await ensureOpenPeriod(tx, date));
  const accounts = await resolveAccountIds(
    tx,
    lines.map((l) => l.accountCode),
  );

  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      const entry = await tx.journalEntry.create({
        data: {
          code: await nextJournalCode(tx, date),
          entryDate: date,
          description: input.description.slice(0, 200),
          book: input.book,
          responsible: input.responsible ?? "Sistema ERP",
          observation: input.observation?.slice(0, 200) ?? null,
          status: true,
          periodId,
          payrollPeriodId: input.payrollPeriodId ?? null,
          entryDetails: {
            create: lines.map((l) => ({
              accountId: accounts.get(l.accountCode)!,
              description: l.description.slice(0, 200),
              debit: l.debit,
              credit: l.credit,
            })),
          },
        },
        select: { id: true },
      });
      return entry.id;
    } catch (err) {
      const code =
        err && typeof err === "object" && "code" in err
          ? (err as { code?: string }).code
          : undefined;
      if (code !== "P2002") throw err;
    }
  }
  throw new Error(`No se pudo registrar el asiento: ${input.description}`);
}

/** Entrega de un adelanto: 141 Adelantos al personal (DEBE) / 10 Caja, billetera o bancos (HABER). */
export async function postSalaryAdvanceJournalEntry(
  tx: Tx,
  input: {
    advanceId: number;
    employeeName: string;
    amount: number;
    paymentMethodName: string;
    date?: Date;
    responsible?: string;
  },
): Promise<number> {
  const accounts = await resolveAccountIds(tx, [
    ACCOUNT_CODES.cash,
    ACCOUNT_CODES.digitalWallet,
    ACCOUNT_CODES.banks,
  ]);
  const target = pickPaymentAccountTarget(accounts, input.paymentMethodName);
  return postJournalEntryLines(tx, {
    date: input.date ?? new Date(),
    description: `Adelanto de sueldo #${input.advanceId} - ${input.employeeName}`,
    book: BOOK_CASH,
    responsible: input.responsible ?? "Recursos Humanos",
    observation: `Adelanto de sueldo #${input.advanceId}`,
    lines: [
      {
        accountCode: PAYROLL_ACCOUNTS.advances,
        debit: input.amount,
        description: `Adelanto de remuneraciones a ${input.employeeName}`,
      },
      {
        accountCode: target.accountCode,
        credit: input.amount,
        description: `Salida de ${target.label}`,
      },
    ],
  });
}

/** Cuenta de caja/bancos según el medio de pago (para el pago de la planilla). */
export function paymentAccountCode(paymentMethodName: string): string {
  const name = (paymentMethodName || "").toLowerCase();
  if (name.includes("yape") || name.includes("plin") || name.includes("billetera"))
    return ACCOUNT_CODES.digitalWallet;
  if (name.includes("efectivo")) return ACCOUNT_CODES.cash;
  return ACCOUNT_CODES.banks;
}

export { BOOK_PAYROLL };

/** Anula asientos (quedan con estado inactivo y la observación del motivo; no se borran). */
export async function voidJournalEntries(tx: Tx, ids: number[], reason: string): Promise<number> {
  if (ids.length === 0) return 0;
  const res = await tx.journalEntry.updateMany({
    where: { id: { in: ids }, status: true },
    data: { status: false, observation: `ANULADO: ${reason}`.slice(0, 200), updatedAt: new Date() },
  });
  return res.count;
}
