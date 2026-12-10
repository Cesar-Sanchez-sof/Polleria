import { NextResponse } from "next/server";
import { createApiHandler, NotFoundError } from "@/lib/http/route-handler";
import { getVoucherDetailsById, getVoucherPdfById } from "@/lib/services/sales/sales.service";
import { readVoucherAccessToken } from "@/lib/services/sales/voucher-access-token";

export const dynamic = "force-dynamic";

/**
 * @openapi
 * /api/sales/voucher/{id}:
 *   get:
 *     tags:
 *       - Sales
 *     summary: Consultar o visualizar el PDF del comprobante
 *     description: El parámetro id es un token opaco entregado por la API de ventas, vinculado al usuario autenticado.
 */

export const GET = createApiHandler<unknown, { id: string }>({
  permission: "ventas.ver",
  handler: async ({ params, searchParams, session }) => {
    const voucherId = readVoucherAccessToken(params?.id || "", session!.userId);
    if (!voucherId) throw new NotFoundError("Comprobante no encontrado.");
    const format = searchParams.get("format");

    if (format === "json") {
      const details = await getVoucherDetailsById(voucherId);
      return NextResponse.json(
        {
          ...details,
          downloadUrl: `/api/sales/voucher/${params.id}?download=1`,
        },
        { headers: { "Cache-Control": "private, no-store" } },
      );
    }

    const pdf = await getVoucherPdfById(voucherId);
    const disposition = searchParams.get("download") === "1" ? "attachment" : "inline";
    return new NextResponse(Buffer.from(pdf), {
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": `${disposition}; filename="comprobante.pdf"`,
        "Cache-Control": "private, no-store",
      },
    });
  },
});
