import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";
import { proxy } from "@/proxy";

describe("archivos antiguos de comprobantes", () => {
  it.each([
    "/storage/comprobantes/boletas/2026/12/07/B001-000001.pdf",
    "/storage/comprobantes/boletas%2F2026%2F12%2F07%2FB001-000001.pdf",
    "/api/storage/facturas/2026/12/07/F001-000001.pdf",
  ])("bloquea el acceso directo a %s", async (path) => {
    const response = await proxy(new NextRequest(`http://localhost:3000${path}`));
    expect(response.status).toBe(404);
  });
});
