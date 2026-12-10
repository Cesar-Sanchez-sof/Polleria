import { isBeverage } from "@/lib/utils/product-category";

/**
 * Avisos del mozo: solo suenan en el dispositivo que creó el pedido.
 * Cada dispositivo recuerda (localStorage) los pedidos que registró y descarta los antiguos.
 */

export const OWN_ORDERS_STORAGE_KEY = "polleria:own-orders";
const OWN_ORDER_TTL_MS = 24 * 60 * 60 * 1000;

/** Tiempo sin entregar una bebida antes del primer recordatorio, y entre recordatorios. */
export const DRINK_REMINDER_AFTER_MS = 3 * 60 * 1000;
export const DRINK_REMINDER_REPEAT_MS = 3 * 60 * 1000;

const DRINK_DONE_STATUSES = ["Delivered", "Served", "Cancelled"];
const ORDER_FINISHED_STATUSES = ["Closed", "Cancelled"];

type StorageLike = Pick<Storage, "getItem" | "setItem">;
type OwnOrders = Readonly<Record<string, number>>;

function readOwnOrders(storage: StorageLike, now: number): OwnOrders {
  try {
    const parsed: unknown = JSON.parse(storage.getItem(OWN_ORDERS_STORAGE_KEY) ?? "{}");
    if (!parsed || typeof parsed !== "object") return {};
    return Object.fromEntries(
      Object.entries(parsed as Record<string, unknown>).filter(
        ([, at]) => typeof at === "number" && now - at < OWN_ORDER_TTL_MS,
      ) as Array<[string, number]>,
    );
  } catch {
    return {};
  }
}

export function rememberOwnOrder(storage: StorageLike, orderId: number, now = Date.now()): void {
  const next = { ...readOwnOrders(storage, now), [String(orderId)]: now };
  try {
    storage.setItem(OWN_ORDERS_STORAGE_KEY, JSON.stringify(next));
  } catch {
    // Almacenamiento lleno o bloqueado: el aviso sonoro es opcional, no debe romper el pedido.
  }
}

export function isOwnOrder(storage: StorageLike, orderId: number, now = Date.now()): boolean {
  return String(orderId) in readOwnOrders(storage, now);
}

export interface ReminderOrder {
  id: number;
  status: string;
  orderedAt: string;
  items: Array<{ id: number; name: string; itemStatus: string }>;
}

/**
 * Devuelve los ids de bebidas propias que llevan demasiado sin entregarse
 * y toca recordar (primer aviso a los 3 min, luego cada 3 min).
 * `lastReminded` mapea itemId -> instante del último recordatorio.
 */
export function findDrinkReminders(
  orders: ReminderOrder[],
  isOwn: (orderId: number) => boolean,
  now: number,
  lastReminded: ReadonlyMap<number, number>,
): number[] {
  const due: number[] = [];
  for (const order of orders) {
    if (ORDER_FINISHED_STATUSES.includes(order.status) || !isOwn(order.id)) continue;
    const orderedAtMs = new Date(order.orderedAt).getTime();
    if (Number.isNaN(orderedAtMs) || now - orderedAtMs < DRINK_REMINDER_AFTER_MS) continue;

    for (const item of order.items) {
      if (DRINK_DONE_STATUSES.includes(item.itemStatus) || !isBeverage(item.name)) continue;
      const last = lastReminded.get(item.id);
      if (last === undefined || now - last >= DRINK_REMINDER_REPEAT_MS) due.push(item.id);
    }
  }
  return due;
}
