import { ValidationError } from "@/lib/http/errors";

/** Estados de ítem que se consideran ya entregados al cliente. */
export const SERVED_ITEM_STATUSES = ["Served", "Delivered"] as const;

/** Estado de ítem anulado: no requiere servirse ni cobrarse. */
const CANCELLED_ITEM_STATUS = "Cancelled";

interface ServableItem {
  itemStatus: string;
  quantity: number;
  product: { name: string };
}

function isPendingService(item: ServableItem): boolean {
  return (
    item.itemStatus !== CANCELLED_ITEM_STATUS &&
    !(SERVED_ITEM_STATUSES as readonly string[]).includes(item.itemStatus)
  );
}

/**
 * Lanza ValidationError si algún ítem aún no fue servido.
 * El mensaje nombra cada plato/bebida pendiente para que el cajero sepa qué falta.
 */
export function assertItemsServed(
  orderCode: string,
  items: ServableItem[],
  orderStatus?: string,
): void {
  // Un pedido marcado "Served" ya fue entregado completo (incluye pedidos anteriores a la sincronización de ítems).
  if (orderStatus === "Served") return;

  const pending = items.filter(isPendingService);
  if (pending.length === 0) return;

  const detail = pending.map((it) => `${it.product.name} x${it.quantity}`).join(", ");
  throw new ValidationError(
    `No se puede cobrar el pedido ${orderCode}: aún no se ha servido ${detail}. Marque el pedido como servido antes de cobrar.`,
  );
}
