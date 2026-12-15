/** Estado del pedido que indica que el mozo ya lo entregó al cliente. */
export const DELIVERED_ORDER_STATUS = "Served";

/**
 * Un pedido figura como entregado si el servidor lo tiene como `Served` o si el mozo lo marcó en
 * este dispositivo. Derivarlo del estado real evita que la tarjeta siga mostrando «Recibido» tras
 * pulsar «Marcar como Entregado».
 */
export function isOrderDelivered(
  order: { id: number; status: string },
  locallyDeliveredIds: ReadonlySet<number>,
): boolean {
  return order.status === DELIVERED_ORDER_STATUS || locallyDeliveredIds.has(order.id);
}
