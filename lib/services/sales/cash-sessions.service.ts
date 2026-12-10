import type { Prisma } from "@prisma/client";
import { currentSession } from "@/lib/auth/current-session";
import { NotFoundError, ValidationError } from "@/lib/http/route-handler";
import { prisma } from "@/lib/prisma";
import {
  postCashMovementExpenseJournalEntry,
  postCashSessionClosingJournalEntries,
  postCashSessionOpeningJournalEntry,
} from "@/lib/services/accounting/accounting-posting.service";
import {
  type DrawerResult,
  notifyCashDrawer,
} from "@/lib/services/integrations/cash-drawer.service";
import {
  type CashDenominations,
  formatDenominationsSummary,
} from "@/lib/services/sales/cash-register.service";
import { logAudit } from "@/lib/services/security/audit.service";
import { isBeverage } from "@/lib/utils/product-category";

export interface CashRegisterDto {
  id: number;
  name: string;
  code: string;
  description?: string | null;
  active: boolean;
}

export interface CashMovementDto {
  id: number;
  sessionId: number;
  type: string;
  amount: number;
  reason: string;
  createdAt: string;
}

export interface ActiveCashSessionDto {
  id: number;
  cashRegisterId: number;
  openedAt: string;
  openedBy: string;
  initialAmount: number;
  salesCash: number;
  salesOther: number;
  totalSales: number;
  totalExpenses: number;
  totalIncomes: number;
  expectedAmount: number;
  notesOpening: string;
  status: string;
  movements: CashMovementDto[];
}

export interface CashSessionStateResult {
  isOpened: boolean;
  register: CashRegisterDto | null;
  activeSession: ActiveCashSessionDto | null;
  message?: string;
}

export interface OpenCashSessionInput {
  initialAmount?: number;
  notesOpening?: string;
  observations?: string;
  denominations?: CashDenominations;
  userId?: number;
}

export interface CreateCashMovementInput {
  sessionId?: number;
  type?: "INCOME" | "EXPENSE" | string;
  amount?: number;
  reason?: string;
}

export interface CloseCashSessionInput {
  countedAmount?: number;
  notesClosing?: string;
  observations?: string;
  denominations?: CashDenominations;
  userId?: number;
}

type CashSessionWithOpenedBy = Prisma.CashSessionGetPayload<{
  include: {
    openedBy: {
      select: { id: true; username: true };
    };
  };
}>;

type CashSessionWithOpenedAndClosedBy = Prisma.CashSessionGetPayload<{
  include: {
    openedBy: {
      select: { id: true; username: true };
    };
    closedBy: {
      select: { id: true; username: true };
    };
  };
}>;

interface CashSessionCloseAuditDto {
  sessionId: number;
  registerName: string;
  openedAt: string;
  closedAt: string;
  openedBy: string;
  closedBy: string;
  initialAmount: number;
  salesCash: number;
  totalExpenses: number;
  totalIncomes: number;
  expectedAmount: number;
  countedAmount: number;
  difference: number;
  notesClosing: string | null;
  movements: CashMovementDto[];
}

/**
 * Asegura la existencia de la caja principal del restaurante.
 */
export async function getOrCreateDefaultCashRegister(): Promise<CashRegisterDto> {
  let register = await prisma.cashRegister
    .findFirst({
      where: { active: true },
    })
    .catch(() => null);

  if (!register) {
    try {
      register = await prisma.cashRegister.create({
        data: {
          name: "Caja Principal - Salón",
          code: "CAJA-01",
          description: "Caja registradora principal del salón",
          active: true,
        },
      });
    } catch {
      throw new Error("No se pudo inicializar la caja registradora principal.");
    }
  }

  return register;
}

/**
 * Obtiene el estado de la sesión de caja activa actual y sus métricas.
 */
export async function getCashSessionState(): Promise<CashSessionStateResult> {
  let register: CashRegisterDto;
  try {
    register = await getOrCreateDefaultCashRegister();
  } catch {
    return {
      isOpened: false,
      activeSession: null,
      register: null,
      message: "Módulo de caja en preparación o migración pendiente.",
    };
  }

  const activeSession = await prisma.cashSession
    .findFirst({
      where: {
        cashRegisterId: register.id,
        status: "OPEN",
      },
      include: {
        openedBy: {
          select: { id: true, username: true },
        },
        movements: {
          orderBy: { createdAt: "desc" },
        },
      },
      orderBy: { id: "desc" },
    })
    .catch(() => null);

  if (!activeSession) {
    return {
      activeSession: null,
      register,
      isOpened: false,
    };
  }

  const initialAmount = Number(activeSession.initialAmount) || 0;
  const salesCash = Number(activeSession.salesCash) || 0;
  const salesOther = Number(activeSession.salesOther) || 0;
  const totalSales = Number(activeSession.totalSales) || salesCash + salesOther;

  const rawMovements = activeSession.movements || [];
  const totalExpenses = rawMovements
    .filter((movement) => movement.type === "EXPENSE")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);
  const totalIncomes = rawMovements
    .filter((movement) => movement.type === "INCOME")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);

  const expectedAmount =
    Math.round((initialAmount + salesCash + totalIncomes - totalExpenses) * 100) / 100;

  const formattedMovements: CashMovementDto[] = rawMovements.map((movement) => ({
    id: movement.id,
    sessionId: movement.sessionId,
    type: movement.type,
    amount: Number(movement.amount),
    reason: movement.reason,
    createdAt: movement.createdAt.toISOString(),
  }));

  return {
    isOpened: true,
    register,
    activeSession: {
      id: activeSession.id,
      cashRegisterId: activeSession.cashRegisterId,
      openedAt: activeSession.openedAt.toISOString(),
      openedBy: activeSession.openedBy?.username || "Cajero",
      initialAmount,
      salesCash,
      salesOther,
      totalSales,
      totalExpenses: Math.round(totalExpenses * 100) / 100,
      totalIncomes: Math.round(totalIncomes * 100) / 100,
      expectedAmount,
      notesOpening: activeSession.notesOpening || "",
      status: activeSession.status,
      movements: formattedMovements,
    },
  };
}

/**
 * Resuelve el ID de usuario activo o de respaldo para registrar operaciones de caja.
 */
async function resolveCashSessionUserId(providedUserId?: number): Promise<number> {
  let userId = providedUserId;

  if (!userId) {
    const session = await currentSession().catch(() => null);
    userId = session?.userId;
  }

  if (userId) {
    const userExists = await prisma.user.findUnique({
      where: { id: userId },
      select: { id: true },
    });
    if (!userExists) {
      userId = undefined;
    }
  }

  if (!userId) {
    const fallbackUser =
      (await prisma.user.findFirst({
        where: { active: true },
        select: { id: true },
      })) ||
      (await prisma.user.findFirst({
        select: { id: true },
      }));
    userId = fallbackUser?.id;
  }

  if (!userId) {
    throw new ValidationError(
      "No se encontró ningún usuario registrado en el sistema para asociar la operación de caja.",
    );
  }

  return userId;
}

/**
 * Registra la apertura de una nueva sesión de caja física y su asiento contable.
 */
export async function openCashSession(data: OpenCashSessionInput): Promise<{
  message: string;
  session: CashSessionWithOpenedBy;
  journalEntryId: number | null;
  device: DrawerResult;
}> {
  const userId = await resolveCashSessionUserId(data.userId);
  const initialAmount = Math.max(0, Number(data.initialAmount ?? 0));
  let notesOpening = (data.notesOpening ?? data.observations ?? "").trim();
  const denominations = data.denominations;

  if (denominations && typeof denominations === "object") {
    const denominationsSummary = formatDenominationsSummary(denominations);
    if (denominationsSummary && denominationsSummary !== "Sin desglose") {
      notesOpening = notesOpening
        ? `${notesOpening} | Arqueo: ${denominationsSummary}`
        : `Arqueo Inicial: ${denominationsSummary}`;
    }
  }

  const register = await getOrCreateDefaultCashRegister();

  const existingOpenSession = await prisma.cashSession.findFirst({
    where: {
      cashRegisterId: register.id,
      status: "OPEN",
    },
  });

  if (existingOpenSession) {
    throw new ValidationError(
      `La caja '${register.name}' ya tiene una sesión abierta activa (Sesión #${existingOpenSession.id}). Debe cerrarse antes de iniciar una nueva.`,
    );
  }

  const newSession = await prisma.cashSession.create({
    data: {
      cashRegisterId: register.id,
      openedById: userId,
      initialAmount,
      salesCash: 0,
      salesOther: 0,
      totalSales: 0,
      status: "OPEN",
      notesOpening: notesOpening || null,
      openedAt: new Date(),
    },
    include: {
      openedBy: {
        select: { id: true, username: true },
      },
    },
  });

  let journalEntryId: number | null = null;
  try {
    if (initialAmount > 0) {
      journalEntryId = await postCashSessionOpeningJournalEntry(prisma, {
        sessionId: newSession.id,
        initialAmount,
        entryDate: newSession.openedAt,
        responsible: newSession.openedBy?.username || "Cajero",
        denominationsSummary: notesOpening || undefined,
      });
    }
  } catch (journalErr) {
    console.warn(
      "[cash-sessions.service] Aviso al generar asiento contable de apertura:",
      journalErr,
    );
  }

  // Caja física: abre la gaveta para colocar el fondo inicial e imprime el ticket de apertura.
  const device = await notifyCashDrawer("OPEN_SESSION", {
    registerName: register.name,
    sessionId: newSession.id,
    cashier: newSession.openedBy?.username || "Cajero",
    at: newSession.openedAt,
    initialAmount,
  });

  return {
    message: "Caja abierta exitosamente y comunicada a contabilidad.",
    session: newSession,
    journalEntryId,
    device,
  };
}

/**
 * Consulta los movimientos registrados en una sesión de caja.
 */
export async function listCashMovements(sessionId: number): Promise<CashMovementDto[]> {
  if (!sessionId || Number.isNaN(sessionId)) {
    throw new ValidationError("sessionId inválido.");
  }

  const movements = await prisma.cashMovement.findMany({
    where: { sessionId },
    orderBy: { createdAt: "desc" },
  });

  return movements.map((movement) => ({
    id: movement.id,
    sessionId: movement.sessionId,
    type: movement.type,
    amount: Number(movement.amount),
    reason: movement.reason,
    createdAt: movement.createdAt.toISOString(),
  }));
}

/**
 * Registra un egreso o ingreso extraordinario de caja menor.
 */
export async function createCashMovement(data: CreateCashMovementInput): Promise<{
  message: string;
  movement: CashMovementDto;
  journalEntryId: number | null;
}> {
  const sessionId = Number(data.sessionId);
  const amount = Math.round(Number(data.amount ?? 0) * 100) / 100;
  const reason = (data.reason ?? "").trim();
  const type = data.type === "INCOME" ? "INCOME" : "EXPENSE";

  if (!sessionId || Number.isNaN(sessionId)) {
    throw new ValidationError("ID de sesión de caja requerido.");
  }

  if (amount <= 0) {
    throw new ValidationError("El importe debe ser un monto mayor a S/ 0.00.");
  }

  if (!reason || reason.length < 3) {
    throw new ValidationError(
      "Debe especificar el motivo o justificación de la salida de caja (mínimo 3 caracteres).",
    );
  }

  const cashSession = await prisma.cashSession.findUnique({
    where: { id: sessionId },
    include: { movements: true },
  });

  if (!cashSession) {
    throw new NotFoundError("Sesión de caja no encontrada.");
  }

  if (cashSession.status !== "OPEN") {
    throw new ValidationError("No se pueden registrar salidas en una sesión de caja cerrada.");
  }

  const initialAmount = Number(cashSession.initialAmount) || 0;
  const salesCash = Number(cashSession.salesCash) || 0;
  const previousMovements = cashSession.movements || [];
  const prevExpenses = previousMovements
    .filter((movement) => movement.type === "EXPENSE")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);
  const prevIncomes = previousMovements
    .filter((movement) => movement.type === "INCOME")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);

  const currentCashInDrawer =
    Math.round((initialAmount + salesCash + prevIncomes - prevExpenses) * 100) / 100;

  if (type === "EXPENSE" && amount > currentCashInDrawer) {
    throw new ValidationError(
      `No hay suficiente efectivo en caja para retirar S/ ${amount.toFixed(2)}. Saldo actual en gaveta: S/ ${currentCashInDrawer.toFixed(2)}.`,
    );
  }

  const createdMovement = await prisma.cashMovement.create({
    data: {
      sessionId,
      type,
      amount,
      reason: reason.slice(0, 150),
      createdAt: new Date(),
    },
  });

  let journalEntryId: number | null = null;
  try {
    if (type === "EXPENSE") {
      journalEntryId = await postCashMovementExpenseJournalEntry(prisma, {
        sessionId,
        amount,
        reason,
        entryDate: createdMovement.createdAt,
      });
    }
  } catch (journalErr) {
    console.warn("[cash-sessions.service] Aviso al generar asiento contable de gasto:", journalErr);
  }

  return {
    message:
      type === "EXPENSE"
        ? "Egreso de caja registrado exitosamente."
        : "Ingreso de caja registrado exitosamente.",
    movement: {
      id: createdMovement.id,
      sessionId: createdMovement.sessionId,
      type: createdMovement.type,
      amount: Number(createdMovement.amount),
      reason: createdMovement.reason,
      createdAt: createdMovement.createdAt.toISOString(),
    },
    journalEntryId,
  };
}

const INACTIVE_ORDER_STATUSES = ["Closed", "Cancelled"];
// Un plato sigue pendiente hasta que se sirve: en cocina (Pending/Preparing) o listo sin entregar (Ready).
const KITCHEN_PENDING_ITEM_STATUSES = ["Pending", "Preparing", "Ready"];
const BEVERAGE_DONE_ITEM_STATUSES = ["Delivered", "Served", "Cancelled"];
const MAX_CODES_IN_MESSAGE = 5;

function summarizeCodes(codes: string[]): string {
  const unique = Array.from(new Set(codes));
  const shown = unique.slice(0, MAX_CODES_IN_MESSAGE).join(", ");
  const rest = unique.length - MAX_CODES_IN_MESSAGE;
  return rest > 0 ? `${shown} y ${rest} más` : shown;
}

/**
 * Impide cerrar la caja mientras existan pedidos activos (mesa o llevar),
 * bebidas pendientes de entrega o productos en preparación.
 * Los ítems pendientes se acotan a los pedidos realizados desde la apertura de la sesión.
 */
async function assertNoPendingOperations(sessionOpenedAt: Date): Promise<void> {
  const [activeOrders, pendingItems] = await Promise.all([
    prisma.salesOrder.findMany({
      where: { status: { notIn: INACTIVE_ORDER_STATUSES } },
      select: { code: true },
    }),
    prisma.orderItem.findMany({
      where: {
        // Un pedido ya servido o cobrado no tiene ítems por entregar (los activos se informan aparte).
        order: {
          status: { notIn: ["Cancelled", "Served", "Closed"] },
          orderedAt: { gte: sessionOpenedAt },
        },
        itemStatus: { notIn: BEVERAGE_DONE_ITEM_STATUSES },
      },
      select: {
        itemStatus: true,
        order: { select: { code: true } },
        product: { select: { name: true, description: true } },
      },
    }),
  ]);

  const pendingDrinks = pendingItems.filter((it) =>
    isBeverage(it.product.name, it.product.description),
  );
  const inPreparation = pendingItems.filter(
    (it) =>
      !isBeverage(it.product.name, it.product.description) &&
      KITCHEN_PENDING_ITEM_STATUSES.includes(it.itemStatus),
  );

  const problems: string[] = [];
  if (activeOrders.length > 0) {
    problems.push(
      `${activeOrders.length} pedido(s) activo(s) (${summarizeCodes(activeOrders.map((o) => o.code))})`,
    );
  }
  if (pendingDrinks.length > 0) {
    problems.push(
      `${pendingDrinks.length} bebida(s) en espera de entrega (${summarizeCodes(pendingDrinks.map((i) => i.order.code))})`,
    );
  }
  if (inPreparation.length > 0) {
    problems.push(
      `${inPreparation.length} producto(s) en preparación (${summarizeCodes(inPreparation.map((i) => i.order.code))})`,
    );
  }

  if (problems.length > 0) {
    throw new ValidationError(
      `No se puede cerrar la caja: hay ${problems.join("; ")}. Finalice, cobre o cancele estos pedidos antes de cerrar.`,
    );
  }
}

/**
 * Cierra y arquea una sesión de caja calculando diferencias y disparando asientos de cierre.
 */
export async function closeCashSession(
  sessionId: number,
  data: CloseCashSessionInput,
): Promise<{
  message: string;
  journalEntryIds: number[];
  session: CashSessionWithOpenedAndClosedBy;
  audit: CashSessionCloseAuditDto;
  device: DrawerResult;
}> {
  if (!sessionId || Number.isNaN(sessionId)) {
    throw new ValidationError("ID de sesión inválido.");
  }

  const userId = await resolveCashSessionUserId(data.userId);
  const countedAmount = Math.max(0, Number(data.countedAmount ?? 0));
  let notesClosing = (data.notesClosing ?? data.observations ?? "").trim();
  const denominations = data.denominations;

  let denominationsSummary = "";
  if (denominations && typeof denominations === "object") {
    denominationsSummary = formatDenominationsSummary(denominations);
    if (denominationsSummary && denominationsSummary !== "Sin desglose") {
      notesClosing = notesClosing
        ? `${notesClosing} | Arqueo Final: ${denominationsSummary}`
        : `Arqueo Final: ${denominationsSummary}`;
    }
  }

  const existingSession = await prisma.cashSession.findUnique({
    where: { id: sessionId },
    include: {
      cashRegister: true,
      openedBy: { select: { id: true, username: true } },
      movements: true,
    },
  });

  if (!existingSession) {
    throw new NotFoundError("Sesión de caja no encontrada.");
  }

  if (existingSession.status === "CLOSED") {
    throw new ValidationError(
      `La sesión de caja #${sessionId} ya fue cerrada previamente el ${existingSession.closedAt?.toLocaleString("es-PE") ?? "fecha no disponible"}.`,
    );
  }

  await assertNoPendingOperations(existingSession.openedAt);

  const initialAmount = Number(existingSession.initialAmount) || 0;
  const salesCash = Number(existingSession.salesCash) || 0;
  const movements = existingSession.movements || [];

  const totalExpenses = movements
    .filter((movement) => movement.type === "EXPENSE")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);
  const totalIncomes = movements
    .filter((movement) => movement.type === "INCOME")
    .reduce((sum, movement) => sum + (Number(movement.amount) || 0), 0);

  const expectedAmount =
    Math.round((initialAmount + salesCash + totalIncomes - totalExpenses) * 100) / 100;
  const difference = Math.round((countedAmount - expectedAmount) * 100) / 100;

  const closedAt = new Date();

  const closedSession = await prisma.cashSession.update({
    where: { id: sessionId },
    data: {
      status: "CLOSED",
      closedAt,
      closedById: userId,
      expectedAmount,
      countedAmount,
      difference,
      notesClosing: notesClosing || null,
    },
    include: {
      openedBy: { select: { id: true, username: true } },
      closedBy: { select: { id: true, username: true } },
    },
  });

  let journalEntryIds: number[] = [];
  try {
    journalEntryIds = await postCashSessionClosingJournalEntries(prisma, {
      sessionId: closedSession.id,
      expectedAmount,
      countedAmount,
      difference,
      entryDate: closedAt,
      responsible: closedSession.closedBy?.username || "Cajero",
      denominationsSummary: denominationsSummary || undefined,
    });
  } catch (journalErr) {
    console.warn("[cash-sessions.service] Aviso al generar asientos de cierre:", journalErr);
  }

  const formattedMovements: CashMovementDto[] = movements.map((movement) => ({
    id: movement.id,
    sessionId: movement.sessionId,
    type: movement.type,
    amount: Number(movement.amount),
    reason: movement.reason,
    createdAt: movement.createdAt.toISOString(),
  }));

  // Caja física: abre la gaveta para el arqueo físico e imprime el ticket de cierre.
  const device = await notifyCashDrawer("CLOSE_SESSION", {
    registerName: existingSession.cashRegister?.name || "Caja Principal",
    sessionId: closedSession.id,
    cashier: closedSession.closedBy?.username || "Cajero",
    at: closedAt,
    initialAmount,
    salesCash,
    incomes: totalIncomes,
    expenses: totalExpenses,
    expectedAmount,
    countedAmount,
    difference,
  });

  return {
    message: "Cierre y arqueo de caja registrado y enviado a contabilidad exitosamente.",
    journalEntryIds,
    device,
    session: closedSession,
    audit: {
      sessionId: closedSession.id,
      registerName: existingSession.cashRegister?.name || "Caja Principal",
      openedAt: existingSession.openedAt.toISOString(),
      closedAt: closedSession.closedAt?.toISOString() ?? closedAt.toISOString(),
      openedBy: existingSession.openedBy?.username || "Cajero",
      closedBy: closedSession.closedBy?.username || "Cajero",
      initialAmount,
      salesCash,
      totalExpenses,
      totalIncomes,
      expectedAmount,
      countedAmount,
      difference,
      notesClosing: closedSession.notesClosing,
      movements: formattedMovements,
    },
  };
}

/**
 * Abre la gaveta sin venta (dar vuelto, cambiar billetes). Exige caja abierta y un motivo, y
 * queda en la bitácora de auditoría porque es un punto clásico de control interno.
 */
export async function openDrawerNoSale(
  data: { reason?: string },
  actor: { userId: number | null; username: string },
): Promise<{ message: string; device: DrawerResult }> {
  const reason = (data.reason ?? "").trim();
  if (reason.length < 3)
    throw new ValidationError("Indica el motivo para abrir la gaveta sin venta.");
  const register = await getOrCreateDefaultCashRegister();
  const open = await prisma.cashSession.findFirst({
    where: { cashRegisterId: register.id, status: "OPEN" },
  });
  if (!open)
    throw new ValidationError(
      "No hay una sesión de caja abierta: abre la caja antes de usar la gaveta.",
    );

  const device = await notifyCashDrawer("NO_SALE", {
    registerName: register.name,
    sessionId: open.id,
    cashier: actor.username,
    at: new Date(),
    reason,
  });
  await logAudit({
    actor,
    action: "UPDATE",
    module: "Caja",
    entity: "Gaveta",
    entityId: open.id,
    description: `Abrió la gaveta sin venta: ${reason}`.slice(0, 255),
    details: { reason, device: { mode: device.mode, ok: device.ok } },
  });
  return { message: device.message, device };
}
