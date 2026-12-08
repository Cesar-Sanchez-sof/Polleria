import { NextResponse } from "next/server";
import { createApiHandler } from "@/lib/http/route-handler";
import {
  getOrderById,
  updateOrder,
  updateOrderStatus,
  cancelOrder,
  type UpdateOrderInput,
  type UpdateOrderStatusInput,
} from "@/lib/services/sales/orders.service";

export const dynamic = "force-dynamic";

/**
 * @openapi
 * /api/orders/{id}:
 *   get:
 *     tags:
 *       - Orders
 *     summary: Obtener detalle de pedido por ID
 *   put:
 *     tags:
 *       - Orders
 *     summary: Actualizar pedido existente
 *   delete:
 *     tags:
 *       - Orders
 *     summary: Cancelar pedido existente
 */

export const GET = createApiHandler<unknown, { id: string }>({
  permission: ["pedidos.ver", "cocina.ver", "ventas.ver"],
  handler: async ({ params }) => {
    // Resolve params which may be a Promise (as in tests)
    const resolvedParams = await (params instanceof Promise ? params : Promise.resolve(params));
    const id = Number(resolvedParams?.id);
    try {
      const order = await getOrderById(id);
      return NextResponse.json(order);
    } catch (err: any) {
      const status = err.name === "NotFoundError" ? 404 : 400;
      return NextResponse.json({ error: err.message }, { status });
    }
  },
});

export const PUT = createApiHandler<UpdateOrderInput, { id: string }>({
  permission: "pedidos.editar",
  handler: async ({ params, body, req }) => {
    const id = Number(params?.id);
    const rawBody = body !== undefined ? body : await req.json().catch(() => ({}));
    const updated = await updateOrder(id, rawBody);
    return NextResponse.json(updated);
  },
});

export const PATCH = createApiHandler<UpdateOrderStatusInput, { id: string }>({
  permission: ["pedidos.editar", "cocina.editar", "ventas.crear"],
  handler: async ({ params, body, req }) => {
    const resolvedParams = await (params instanceof Promise ? params : Promise.resolve(params));
    const id = Number(resolvedParams?.id);
    const rawBody = body !== undefined ? body : await req.json().catch(() => ({}));
    const result = await updateOrderStatus(id, rawBody);
    return NextResponse.json(result);
  },
});

export const DELETE = createApiHandler<unknown, { id: string }>({
  permission: "pedidos.eliminar",
  handler: async ({ params }) => {
    const id = Number(params?.id);
    const result = await cancelOrder(id);
    return NextResponse.json(result);
  },
});
