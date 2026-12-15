import { NextResponse } from "next/server";
import { createApiHandler } from "@/lib/http/route-handler";
import {
  listSalesVouchers,
  type RegisterSaleInput,
  registerSale,
} from "@/lib/services/sales/sales.service";
import { createVoucherAccessToken } from "@/lib/services/sales/voucher-access-token";

export const dynamic = "force-dynamic";

/**
 * @openapi
 * /api/sales:
 *   post:
 *     tags:
 *       - Sales
 *     summary: Registrar una venta
 *   get:
 *     tags:
 *       - Sales
 *     summary: Listar ventas
 */

// Nota de diseño: La resolución dinámica de series y correlativos delega a getPrinterConfig() dentro de sales.service
export const POST = createApiHandler<RegisterSaleInput>({
  permission: "ventas.crear",
  handler: async ({ body, req, session }) => {
    const rawBody = body !== undefined ? body : await req.json().catch(() => null);
    const result = await registerSale(rawBody);
    const { s3Url: _s3Url, ...invoice } = result.invoice;
    const voucherUrl = `/api/sales/voucher/${createVoucherAccessToken(invoice.id, session!.userId)}`;
    return NextResponse.json(
      {
        ...result,
        invoice: {
          ...invoice,
          voucherUrl,
          yapeProofUrl: invoice.hasYapeProof ? `${voucherUrl}/yape-proof` : null,
        },
      },
      { status: 201 },
    );
  },
});

export const GET = createApiHandler({
  permission: "ventas.ver",
  handler: async ({ searchParams, session }) => {
    const dateParam = searchParams.get("date") ?? searchParams.get("fecha");
    const customerIdParam = searchParams.get("customerId") ?? searchParams.get("clienteId");
    const result = await listSalesVouchers({ date: dateParam, customerId: customerIdParam });
    return NextResponse.json({
      ...result,
      data: result.data.map(({ s3Url: _s3Url, ...voucher }) => {
        const voucherUrl = `/api/sales/voucher/${createVoucherAccessToken(voucher.id, session!.userId)}`;
        return {
          ...voucher,
          voucherUrl,
          yapeProofUrl: voucher.hasYapeProof ? `${voucherUrl}/yape-proof` : null,
        };
      }),
    });
  },
});
