import { describe, expect, it } from "vitest";
import { isOrderDelivered } from "@/lib/utils/order-delivery";

describe("isOrderDelivered", () => {
  it("es true cuando el servidor ya tiene el pedido como servido", () => {
    expect(isOrderDelivered({ id: 7, status: "Served" }, new Set())).toBe(true);
  });

  it("es false mientras el pedido sigue en cocina o listo para servir", () => {
    for (const status of ["Received", "Preparing", "Ready"]) {
      expect(isOrderDelivered({ id: 7, status }, new Set())).toBe(false);
    }
  });

  it("respeta una entrega marcada localmente aunque el estado aún no se haya recargado", () => {
    expect(isOrderDelivered({ id: 7, status: "Ready" }, new Set([7]))).toBe(true);
    expect(isOrderDelivered({ id: 8, status: "Ready" }, new Set([7]))).toBe(false);
  });

  it("al deshacer la entrega (vuelve a Ready) deja de figurar como entregado", () => {
    expect(isOrderDelivered({ id: 7, status: "Served" }, new Set())).toBe(true);
    expect(isOrderDelivered({ id: 7, status: "Ready" }, new Set())).toBe(false);
  });
});
