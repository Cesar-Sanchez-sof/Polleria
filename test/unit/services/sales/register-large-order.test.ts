import { describe, expect, it, vi } from "vitest";

const m = vi.hoisted(() => ({
  order: vi.fn(),
  paymentType: vi.fn(),
  invoiceFindFirst: vi.fn(),
  transaction: vi.fn(),
  updateMany: vi.fn(),
  orderUpdate: vi.fn(),
  invoiceCreate: vi.fn(),
  invoiceItemsCreate: vi.fn(),
  paymentCreate: vi.fn(),
  uploadVoucher: vi.fn().mockResolvedValue(null),
}));

vi.mock("@/lib/prisma", () => ({
  prisma: {
    paymentType: { findUnique: m.paymentType },
    salesOrder: { findUnique: m.order },
    salesInvoice: { findFirst: m.invoiceFindFirst },
    cashSession: { findFirst: vi.fn().mockResolvedValue(null) },
    $transaction: m.transaction,
  },
}));
vi.mock("@/lib/services/sales/customers.service", () => ({
  findOrCreateCustomerForSale: vi.fn().mockResolvedValue({
    id: 1,
    name: "CLIENTES VARIOS",
    document: "00000000",
    personType: "Natural",
  }),
}));
vi.mock("@/lib/services/settings/restaurant-config.service", () => ({
  getPrinterConfig: vi.fn().mockResolvedValue({ series: { boleta: "B001" } }),
  getRestaurantInfo: vi.fn().mockResolvedValue({
    commercialName: "El Buen Sabor",
    ruc: "20608976543",
    address: "Lima",
    ticketFooter: "Gracias",
  }),
}));
vi.mock("@/lib/services/integrations/s3-storage.service", () => ({
  buildVoucherS3Key: vi.fn().mockReturnValue("boleta.pdf"),
  getS3Config: vi.fn().mockReturnValue({ endpoint: "", bucket: "" }),
  uploadVoucherToS3: m.uploadVoucher,
  getVoucherPresignedUrl: vi.fn(),
}));
vi.mock("@/lib/services/accounting/accounting-posting.service", () => ({
  postSaleJournalEntries: vi.fn().mockResolvedValue([]),
}));
vi.mock("@/lib/realtime/event-emitter", () => ({ broadcastRealtimeEvent: vi.fn() }));

import { registerSale } from "@/lib/services/sales/sales.service";

describe("cobro de PED-23029459", () => {
  it("acepta el monto exacto aunque el total de 32 líneas llegue con residuo decimal", async () => {
    const items = [1, ...Array.from({ length: 31 }, () => 2)].map((quantity, index) => ({
      id: index + 1,
      orderId: 23029459,
      productId: 7,
      quantity,
      billedQuantity: 0,
      itemStatus: "Served",
      unitPrice: 21.9,
      subtotal: quantity * 21.9,
      notes: null,
      product: { name: "1/4 Pollo a la Brasa" },
    }));
    const order = { id: 23029459, code: "PED-23029459", status: "Received", items, tables: [] };
    m.paymentType.mockResolvedValue({ id: 1, name: "Efectivo", active: true });
    m.order.mockResolvedValue(order);
    m.invoiceFindFirst.mockResolvedValue(null);
    m.updateMany.mockResolvedValue({ count: 1 });
    m.invoiceItemsCreate.mockResolvedValue({ count: 32 });
    m.paymentCreate.mockResolvedValue({ id: 1 });
    m.orderUpdate.mockResolvedValue({ ...order, status: "Closed" });
    m.invoiceCreate.mockImplementation(async ({ data }) => ({ ...data, id: 1 }));
    m.transaction.mockImplementation(async (callback) =>
      callback({
        $queryRaw: vi.fn().mockResolvedValue([{ id: order.id }]),
        salesOrder: {
          findUnique: vi.fn().mockResolvedValue({ status: "Received" }),
          update: m.orderUpdate,
        },
        orderItem: {
          findMany: vi
            .fn()
            .mockResolvedValue(
              items.map(({ id, quantity }) => ({ id, quantity, billedQuantity: 0 })),
            ),
          updateMany: m.updateMany,
        },
        salesInvoice: { create: m.invoiceCreate },
        salesInvoiceItem: { createMany: m.invoiceItemsCreate },
        salesPayment: { create: m.paymentCreate },
      }),
    );

    const result = await registerSale({
      orderId: order.id,
      paymentTypeId: 1,
      voucherType: "Boleta",
      amountReceived: 1379.6999999999991,
    });

    expect(result.invoice.total).toBe(1379.7);
    expect(result.invoice.amountReceived).toBe(1379.7);
    expect(result.invoice.change).toBe(0);
    expect(result.remainingItems).toEqual([]);
    expect(m.updateMany).toHaveBeenCalledTimes(32);
    expect(m.orderUpdate).toHaveBeenCalledWith({
      where: { id: order.id },
      data: { status: "Closed" },
    });
    expect(m.uploadVoucher).toHaveBeenCalledOnce();
    expect(Buffer.from(m.uploadVoucher.mock.calls[0][1]).subarray(0, 5).toString()).toBe("%PDF-");
  });
});
