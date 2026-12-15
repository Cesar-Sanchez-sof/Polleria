import { NextResponse } from "next/server";
import { createApiHandler, NotFoundError } from "@/lib/http/route-handler";
import { getVoucherYapeProofById } from "@/lib/services/sales/sales.service";
import { readVoucherAccessToken } from "@/lib/services/sales/voucher-access-token";

export const dynamic = "force-dynamic";

/**
 * @openapi
 * /api/sales/voucher/{id}/yape-proof:
 *   get:
 *     tags:
 *       - Sales
 *     summary: Ver la foto del comprobante de pago con Yape
 *     description: El parámetro id es el mismo token opaco del comprobante, vinculado al usuario autenticado.
 */

export const GET = createApiHandler<unknown, { id: string }>({
  permission: "ventas.ver",
  handler: async ({ params, session }) => {
    const voucherId = readVoucherAccessToken(params?.id || "", session!.userId);
    if (!voucherId) throw new NotFoundError("Comprobante no encontrado.");

    const { body, contentType } = await getVoucherYapeProofById(voucherId);
    return new NextResponse(new Uint8Array(body), {
      headers: {
        "Content-Type": contentType,
        "Content-Disposition": 'inline; filename="comprobante-yape"',
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
      },
    });
  },
});
