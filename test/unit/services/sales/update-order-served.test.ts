import { beforeEach, describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({
  orderFindUnique: vi.fn(),
  orderUpdate: vi.fn(),
  itemUpdateMany: vi.fn(),
  itemCreate: vi.fn(),
  productFindMany: vi.fn(),
}));

vi.mock("@/lib/prisma", () => {
  const tx = {
    salesOrder: { update: m.orderUpdate },
    orderItem: { updateMany: m.itemUpdateMany, create: m.itemCreate },
  };
  return {
    prisma: {
      salesOrder: { findUnique: m.orderFindUnique },
      product: { findMany: m.productFindMany },
      $transaction: async (cb: (t: typeof tx) => unknown) => cb(tx),
    },
  };
});
vi.mock("@/lib/realtime/event-emitter", () => ({ broadcastRealtimeEvent: vi.fn() }));
vi.mock("@/lib/services/security/audit.service", () => ({ logAudit: vi.fn() }));
vi.mock("@/lib/services/inventory/product-stock.service", () => ({
  deductProductStock: vi.fn(),
  deductOrderItemStock: vi.fn(),
  restoreProductStock: vi.fn(),
  totalsByProduct: vi.fn(),
}));

import { updateOrder } from "@/lib/services/sales/orders.service";

const baseOrder = (status: string) => ({
  id: 145,
  code: "PED-25617399",
  orderType: "Llevar",
  orderedAt: new Date("2026-11-28T22:00:00Z"),
  status,
  tables: [],
  items: [],
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("updateOrder: coherencia entre estado del pedido e ítems", () => {
  it("al pasar a Served marca como servidos los ítems no cancelados", async () => {
    m.orderFindUnique.mockResolvedValue(baseOrder("Ready"));
    await updateOrder(145, { status: "Served" });
    expect(m.orderUpdate).toHaveBeenCalledWith({ where: { id: 145 }, data: { status: "Served" } });
    expect(m.itemUpdateMany).toHaveBeenCalledWith({
      where: { orderId: 145, itemStatus: { not: "Cancelled" } },
      data: { itemStatus: "Served" },
    });
  });

  it("al revertir desde Served devuelve a pendiente los ítems servidos", async () => {
    m.orderFindUnique.mockResolvedValue(baseOrder("Served"));
    await updateOrder(145, { status: "Ready" });
    expect(m.itemUpdateMany).toHaveBeenCalledWith({
      where: { orderId: 145, itemStatus: "Served" },
      data: { itemStatus: "Pending" },
    });
  });

  it("no toca los ítems en transiciones que no involucran Served", async () => {
    m.orderFindUnique.mockResolvedValue(baseOrder("Received"));
    await updateOrder(145, { status: "Preparing" });
    expect(m.itemUpdateMany).not.toHaveBeenCalled();
  });

  it("reabre el pedido (Received) si se agregan platos a uno ya servido", async () => {
    m.orderFindUnique.mockResolvedValue(baseOrder("Served"));
    m.productFindMany.mockResolvedValue([{ id: 7, price: 20, name: "Chicha" }]);
    m.itemCreate.mockResolvedValue({ id: 900 });
    await updateOrder(145, { items: [{ productId: 7, quantity: 1 }] });
    expect(m.orderUpdate).toHaveBeenCalledWith({
      where: { id: 145 },
      data: { status: "Received" },
    });
  });
});
