import { afterEach, describe, expect, it } from "vitest";
import { configureDatabaseUrl } from "@/lib/database-url";

describe("configureDatabaseUrl", () => {
  const originalLimit = process.env.PRISMA_CONNECTION_LIMIT;

  afterEach(() => {
    if (originalLimit === undefined) delete process.env.PRISMA_CONNECTION_LIMIT;
    else process.env.PRISMA_CONNECTION_LIMIT = originalLimit;
  });

  it("devuelve tal cual un valor vacío", () => {
    expect(configureDatabaseUrl(undefined)).toBeUndefined();
    expect(configureDatabaseUrl("")).toBe("");
  });

  it("agrega zona horaria de Lima, pool, espera de pool y tiempo de conexión", () => {
    const url = configureDatabaseUrl("postgresql://u:p@host.neon.tech/db?sslmode=require");

    expect(url).toContain("sslmode=require");
    expect(url).toContain("options=-c%20timezone=America/Lima");
    expect(url).toContain("connection_limit=40");
    expect(url).toContain("pool_timeout=20");
    expect(url).toContain("connect_timeout=20");
  });

  it("usa un pool mayor con el pooler de Neon", () => {
    expect(configureDatabaseUrl("postgresql://u:p@ep-x-pooler.neon.tech/db")).toContain(
      "connection_limit=80",
    );
  });

  it("respeta PRISMA_CONNECTION_LIMIT cuando es un entero positivo", () => {
    process.env.PRISMA_CONNECTION_LIMIT = "7";

    expect(configureDatabaseUrl("postgresql://u:p@host/db")).toContain("connection_limit=7");
  });

  it("no pisa los valores que ya vienen en la URL", () => {
    const url = configureDatabaseUrl(
      "postgresql://u:p@host/db?connection_limit=3&pool_timeout=5&connect_timeout=2&timezone=UTC",
    );

    expect(url).toBe(
      "postgresql://u:p@host/db?connection_limit=3&pool_timeout=5&connect_timeout=2&timezone=UTC",
    );
  });

  it("separa el primer parámetro con ? y los siguientes con &", () => {
    const url = configureDatabaseUrl("postgresql://u:p@host/db") ?? "";

    expect(url.split("?")).toHaveLength(2);
    expect(url.startsWith("postgresql://u:p@host/db?")).toBe(true);
  });
});
