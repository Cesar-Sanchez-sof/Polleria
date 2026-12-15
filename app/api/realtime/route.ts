import { NextRequest, NextResponse } from "next/server";
import { createApiHandler, ValidationError } from "@/lib/http/route-handler";
import {
  broadcastRealtimeEvent,
  REALTIME_EVENT_TYPES,
  type RealtimeEventType,
  realtimeHub,
} from "@/lib/realtime/event-emitter";

export const dynamic = "force-dynamic";

/**
 * @openapi
 * /api/realtime:
 *   get:
 *     tags:
 *       - Realtime
 *     summary: Suscribirse al canal de eventos en tiempo real (Server-Sent Events)
 *     description: Mantiene una conexión HTTP persistente unidireccional para recibir eventos de comandas, cocina, bebidas y cobros al instante.
 *     responses:
 *       200:
 *         description: Flujo de eventos continuo (text/event-stream).
 *   post:
 *     tags:
 *       - Realtime
 *     summary: Emitir un evento al bus en tiempo real
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *             required:
 *               - type
 *               - payload
 *             properties:
 *               type:
 *                 type: string
 *                 example: ORDER_CREATED
 *               payload:
 *                 type: object
 *     responses:
 *       200:
 *         description: Evento difundido exitosamente.
 */

export async function GET(request: NextRequest) {
  const encoder = new TextEncoder();

  let cleanup: (() => void) | null = null;
  let heartbeatTimer: NodeJS.Timeout | null = null;

  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      // 1. Registrar cliente en el hub
      cleanup = realtimeHub.addSSEClient(controller);

      // 2. Enviar evento de conexión inicial
      const initialPayload = {
        message: "Conectado al canal en tiempo real de Pollería ERP",
        connectedAt: new Date().toISOString(),
        recentEvents: realtimeHub.getRecentEvents(5),
      };
      const initialMessage = `event: CONNECTED\ndata: ${JSON.stringify(initialPayload)}\n\n`;
      controller.enqueue(encoder.encode(initialMessage));

      // 3. Heartbeat periódico para mantener la conexión viva a través de proxies y navegadores
      heartbeatTimer = setInterval(() => {
        try {
          controller.enqueue(encoder.encode(`: heartbeat ${Date.now()}\n\n`));
        } catch {
          if (heartbeatTimer) clearInterval(heartbeatTimer);
        }
      }, 20000);
    },
    cancel() {
      if (cleanup) cleanup();
      if (heartbeatTimer) clearInterval(heartbeatTimer);
    },
  });

  // Manejo de desconexión del cliente
  request.signal.addEventListener("abort", () => {
    if (cleanup) cleanup();
    if (heartbeatTimer) clearInterval(heartbeatTimer);
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no", // Deshabilita buffering en Nginx
    },
  });
}

export const POST = createApiHandler({
  // Emitir eventos afecta a cocina, mozos y caja: solo personal que gestiona pedidos.
  permission: "pedidos.editar",
  handler: async ({ body, req }) => {
    const raw = body !== undefined ? body : await req.json().catch(() => null);
    const data = raw as { type?: unknown; payload?: unknown } | null;

    if (
      !data ||
      typeof data !== "object" ||
      typeof data.type !== "string" ||
      !(REALTIME_EVENT_TYPES as readonly string[]).includes(data.type)
    ) {
      throw new ValidationError("Debe especificar un tipo de evento válido ('type').");
    }

    const payload =
      data.payload && typeof data.payload === "object" && !Array.isArray(data.payload)
        ? (data.payload as Record<string, unknown>)
        : {};
    const event = broadcastRealtimeEvent(data.type as RealtimeEventType, payload);

    return NextResponse.json({
      success: true,
      message: "Evento emitido a todos los clientes conectados.",
      event,
      activeClients: realtimeHub.getActiveClientCount(),
    });
  },
});
