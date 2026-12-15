import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { GET } from "@/app/api/sales/voucher/[id]/yape-proof/route";
import { getVoucherYapeProofById } from "@/lib/services/sales/sales.service";
import { createVoucherAccessToken } from "@/lib/services/sales/voucher-access-token";

vi.mock("@/lib/services/sales/sales.service", async () => {
  const { NotFoundError } = await import("@/lib/http/errors");
  return {
    getVoucherYapeProofById: vi.fn(async (id: number) => {
      if (id === 99) throw new NotFoundError("Esta venta no tiene foto de comprobante de Yape.");
      return { body: Buffer.from([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3]), contentType: "image/jpeg" };
    }),
  };
});

const call = (id: string) =>
  GET(new NextRequest(`http://localhost:3000/api/sales/voucher/${id}/yape-proof`), {
    params: Promise.resolve({ id }),
  });

describe("GET /api/sales/voucher/[id]/yape-proof", () => {
  beforeEach(() => {
    vi.stubEnv("SESSION_SECRET", "x".repeat(40));
    vi.mocked(getVoucherYapeProofById).mockClear();
  });

  it("devuelve la imagen con cabeceras privadas y sin sniffing", async () => {
    const token = createVoucherAccessToken(5, 1);

    const res = await call(token);

    expect(res.status).toBe(200);
    expect(res.headers.get("Content-Type")).toBe("image/jpeg");
    expect(res.headers.get("Cache-Control")).toBe("private, no-store");
    expect(res.headers.get("X-Content-Type-Options")).toBe("nosniff");
    expect(getVoucherYapeProofById).toHaveBeenCalledWith(5);
    expect((await res.arrayBuffer()).byteLength).toBe(7);
  });

  it("responde 404 con un token inválido sin consultar la base", async () => {
    const res = await call("token-que-no-existe-token-que-no-existe-1234567");

    expect(res.status).toBe(404);
    expect(getVoucherYapeProofById).not.toHaveBeenCalled();
  });

  it("responde 404 con un token emitido para otro usuario", async () => {
    const res = await call(createVoucherAccessToken(5, 2));

    expect(res.status).toBe(404);
    expect(getVoucherYapeProofById).not.toHaveBeenCalled();
  });

  it("responde 404 cuando la venta no tiene foto", async () => {
    const res = await call(createVoucherAccessToken(99, 1));

    expect(res.status).toBe(404);
  });
});
