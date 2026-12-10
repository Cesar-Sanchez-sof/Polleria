import { NextResponse } from "next/server";
import { createApiHandler, ValidationError } from "@/lib/http/route-handler";
import {
  cancelOrder,
  getOrderById,
  type UpdateOrderInput,
  updateOrder,
} from "@/lib/services/sales/orders.service";
import { errorMessage } from "@/lib/utils/error-message";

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
 *   patch:
 *     tags:
 *       - Orders
 *     summary: Avanzar el estado de preparación del pedido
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
    } catch (err: unknown) {
      const status = err instanceof Error && err.name === "NotFoundError" ? 404 : 400;
      return NextResponse.json(
        { error: errorMessage(err, "No se pudo obtener el pedido") },
        { status },
      );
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

export const PATCH = createApiHandler<{ status: string }, { id: string }>({
  permission: ["cocina.ver", "pedidos.editar"],
  handler: async ({ params, body, req }) => {
    const raw = body !== undefined ? body : await req.json().catch(() => null);
    const status = raw?.status;
    if (
      status !== "Received" &&
      status !== "Preparing" &&
      status !== "Ready" &&
      status !== "Served"
    ) {
      throw new ValidationError("Estado de pedido inválido.");
    }
    return NextResponse.json(await updateOrder(Number(params?.id), { status }));
  },
});

export const DELETE = createApiHandler<unknown, { id: string }>({
  permission: ["pedidos.eliminar", "pedidos.editar"],
  handler: async ({ params, req, session }) => {
    const id = Number(params?.id);
    const raw = await req.json().catch(() => ({}));
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
      throw new ValidationError("Datos de cancelación inválidos.");
    }
    const { reason, user } = raw as { reason?: unknown; user?: unknown };
    if (
      reason !== undefined &&
      (typeof reason !== "string" || !reason.trim() || reason.trim().length > 255)
    ) {
      throw new ValidationError("El motivo de cancelación debe tener entre 1 y 255 caracteres.");
    }
    if (user !== undefined && (typeof user !== "string" || user.trim().length > 100)) {
      throw new ValidationError("El responsable indicado no es válido.");
    }
    const result = await cancelOrder(id, {
      reason: typeof reason === "string" ? reason.trim() : undefined,
      responsible: typeof user === "string" ? user.trim() : undefined,
      actor: { userId: session!.userId, username: session!.username },
    });
    return NextResponse.json(result);
  },
});
