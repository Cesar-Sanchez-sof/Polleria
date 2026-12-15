/**
 * Ajustes de conexión a PostgreSQL compartidos por la aplicación (`lib/prisma.ts`) y por
 * los scripts de arranque (`prisma/seed.ts`). No instancia ningún cliente de Prisma.
 */

function appendQueryParam(url: string, key: string, value: string): string {
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}${key}=${value}`;
}

export function configureDatabaseUrl(rawUrl: string | undefined): string | undefined {
  if (!rawUrl) return rawUrl;

  let url = rawUrl;
  if (!url.includes("timezone=")) {
    url = appendQueryParam(url, "options", "-c%20timezone=America/Lima");
  }

  // Ampliar el pool local de Prisma para concurrencia HTTP (>= 50 VUs) evitando colas artificiales
  if (!/[?&]connection_limit=/.test(url)) {
    const rawLimit = Number(process.env.PRISMA_CONNECTION_LIMIT);
    const defaultLimit = url.includes("-pooler") ? 80 : 40;
    const limit = Number.isInteger(rawLimit) && rawLimit > 0 ? rawLimit : defaultLimit;
    url = appendQueryParam(url, "connection_limit", String(limit));
  }

  if (!/[?&]pool_timeout=/.test(url)) {
    url = appendQueryParam(url, "pool_timeout", "20");
  }

  // Tiempo máximo para abrir una conexión (Prisma usa 5 s por defecto). Una base remota que
  // despierta (Neon) o una máquina saturada necesitan más margen, o falla con P1001.
  if (!/[?&]connect_timeout=/.test(url)) {
    url = appendQueryParam(url, "connect_timeout", "20");
  }

  return url;
}
