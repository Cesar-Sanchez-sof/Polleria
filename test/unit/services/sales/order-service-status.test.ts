import { describe, expect, it } from "vitest";
import { assertItemsServed } from "@/lib/services/sales/order-service-status";

const item = (name: string, itemStatus: string, quantity = 1) => ({
  itemStatus,
  quantity,
  product: { name },
});

describe("assertItemsServed (bloqueo de cobro sin servir)", () => {
  it("permite cobrar cuando todos los ítems están servidos o entregados", () => {
    expect(() =>
      assertItemsServed("P-001", [
        item("Pollo a la brasa", "Served"),
        item("Inca Kola", "Delivered"),
      ]),
    ).not.toThrow();
  });

  it("permite cobrar un pedido marcado Served aunque sus ítems sigan en Pending (datos anteriores)", () => {
    expect(() =>
      assertItemsServed(
        "PED-25617399",
        [item("1/4 Pollo a la Brasa", "Pending", 4), item("Mostrito Especial", "Pending")],
        "Served",
      ),
    ).not.toThrow();
  });

  it("sigue bloqueando si el pedido no está Served y hay ítems pendientes", () => {
    expect(() => assertItemsServed("P-004", [item("Pollo", "Pending")], "Ready")).toThrow(
      /aún no se ha servido Pollo x1/,
    );
  });

  it("ignora los ítems cancelados", () => {
    expect(() =>
      assertItemsServed("P-001", [item("Chicha", "Cancelled"), item("Pollo", "Served")]),
    ).not.toThrow();
  });

  it.each(["Pending", "Preparing", "Ready"])(
    "rechaza un ítem en estado %s nombrando el plato",
    (status) => {
      expect(() => assertItemsServed("P-002", [item("Pollo a la brasa", status, 2)])).toThrow(
        /No se puede cobrar el pedido P-002: aún no se ha servido Pollo a la brasa x2/,
      );
    },
  );

  it("lista todos los ítems pendientes y no los ya servidos", () => {
    let message = "";
    try {
      assertItemsServed("P-003", [
        item("Pollo", "Ready"),
        item("Chicha", "Pending", 3),
        item("Ensalada", "Served"),
      ]);
    } catch (e) {
      message = (e as Error).message;
    }
    expect(message).toContain("Pollo x1, Chicha x3");
    expect(message).not.toContain("Ensalada");
  });
});
