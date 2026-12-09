import { afterEach, describe, expect, it, vi } from "vitest";
import { cancelOrder } from "@/lib/services/sales/tables.service";

describe("cancelación desde el modal", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("envía DELETE con el motivo y el responsable a la ruta de cancelación", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ message: "Pedido cancelado" }) });
    vi.stubGlobal("fetch", fetchMock);

    await expect(cancelOrder(71, "Cliente desistió de esperar", "Mozo Salón")).resolves.toEqual({
      message: "Pedido cancelado",
    });
    expect(fetchMock).toHaveBeenCalledWith("/api/orders/71", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason: "Cliente desistió de esperar", user: "Mozo Salón" }),
    });
  });
});
