import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const db = vi.hoisted(() => ({
  findMany: vi.fn(),
  create: vi.fn(),
  recipe: vi.fn(),
  transaction: vi.fn(),
}));
vi.mock("@/lib/prisma", () => ({
  prisma: { product: { findMany: db.findMany }, $transaction: db.transaction },
}));

import { GET, POST } from "@/app/api/products/route";

// Integración HTTP -> handler -> servicio real. Solo se sustituye la persistencia.
// No demuestra rollback ni restricciones de PostgreSQL.
describe("Productos: contrato HTTP integrado con servicio de dominio", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    db.findMany.mockResolvedValue([]);
    db.transaction.mockImplementation(async (work) =>
      work({ product: { create: db.create }, productRecipe: { create: db.recipe } }),
    );
  });
  const post = (data: unknown) =>
    POST(
      new NextRequest("http://localhost/api/products", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(data),
      }),
    );
  it.each([0, -1, null, "abc"])(
    "rechaza precio inválido %s sin iniciar escritura",
    async (price) => {
      const response = await post({ name: "Pollo", price });
      expect(response.status).toBe(400);
      expect(db.transaction).not.toHaveBeenCalled();
    },
  );
  it("rechaza nombre vacío aunque haya precio", async () => {
    expect((await post({ name: "   ", price: 20 })).status).toBe(400);
    expect(db.create).not.toHaveBeenCalled();
  });
  it("crea producto con receta y devuelve identificador persistido", async () => {
    db.create.mockResolvedValue({ id: 22, name: "Pollo", price: 25 });
    const response = await post({
      name: " Pollo ",
      price: 25,
      recipe: [{ ingredientId: 7, quantityRequired: 0.25 }],
    });
    expect(response.status).toBe(201);
    expect((await response.json()).data.id).toBe(22);
    expect(db.create).toHaveBeenCalledWith({
      data: expect.objectContaining({ name: "Pollo", price: 25 }),
    });
    expect(db.recipe).toHaveBeenCalledWith({
      data: { productId: 22, ingredientId: 7, quantityRequired: 0.25 },
    });
  });
  it("permite registrar un insumo no vendible sin precio", async () => {
    db.create.mockResolvedValue({ id: 23, name: "Sal", sellable: false, price: null });
    expect((await post({ name: "Sal", sellable: false })).status).toBe(201);
    expect(db.create).toHaveBeenCalledWith({
      data: expect.objectContaining({ sellable: false, price: null }),
    });
  });
  it("convierte duplicado de persistencia en conflicto HTTP", async () => {
    db.create.mockRejectedValue({ code: "P2002" });
    expect((await post({ name: "Pollo", price: 20 })).status).toBe(409);
    expect(db.recipe).not.toHaveBeenCalled();
  });
  it("combina búsqueda y filtro de carta excluyendo inactivos", async () => {
    expect(
      (await GET(new NextRequest("http://localhost/api/products?q=%20pollo%20&sellable=true")))
        .status,
    ).toBe(200);
    expect(db.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { active: true, sellable: true, name: { contains: "pollo", mode: "insensitive" } },
      }),
    );
  });
  it("incluye inactivos solo con solicitud explícita", async () => {
    await GET(new NextRequest("http://localhost/api/products?includeInactive=true"));
    expect(db.findMany.mock.calls[0][0].where).not.toHaveProperty("active");
  });
  it.each([
    [0, false],
    [2, true],
  ])("stock %s determina disponibilidad %s en la respuesta", async (stock, available) => {
    db.findMany.mockResolvedValue([
      {
        id: 1,
        name: "Pollo",
        active: true,
        sellable: true,
        currentStock: stock,
        price: 25,
        minimumStock: 1,
        lastCost: 5,
        averageCost: 5,
      },
    ]);
    const response = await GET(new NextRequest("http://localhost/api/products"));
    const body = await response.json();
    expect(body.total).toBe(1);
    expect(body.data[0].available).toBe(available);
  });
});
