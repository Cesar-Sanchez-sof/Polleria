import { type Prisma, PrismaClient } from "@prisma/client";
import { configureDatabaseUrl } from "./database-url";

// Asegura que en el entorno de ejecución Node.js la zona horaria predeterminada sea Perú (Trujillo, La Libertad / America/Lima, UTC-5)
if (!process.env.TZ) {
  process.env.TZ = "America/Lima";
}

// La lógica vive en `database-url.ts` para que el seed la reutilice sin crear otro cliente.
export { configureDatabaseUrl };

const configuredUrl = configureDatabaseUrl(process.env.DATABASE_URL);
if (configuredUrl) {
  process.env.DATABASE_URL = configuredUrl;
}

const prismaLogs: Prisma.LogLevel[] =
  process.env.PRISMA_LOG_QUERIES === "1"
    ? ["query", "info", "warn", "error"]
    : process.env.NODE_ENV === "production"
      ? ["error"]
      : ["warn", "error"];

function envMs(name: string, fallback: number): number {
  const value = Number(process.env[name]);
  return Number.isFinite(value) && value > 0 ? value : fallback;
}

const globalForPrisma = global as unknown as { prisma: PrismaClient };

export const prisma =
  globalForPrisma.prisma ||
  new PrismaClient({
    log: prismaLogs,
    // Timeouts por defecto de transacciones interactivas. Configurables por entorno
    // (p. ej. E2E contra una BD remota con latencia alta); por defecto se conserva el de Prisma.
    transactionOptions: {
      maxWait: envMs("PRISMA_TX_MAX_WAIT_MS", 2000),
      timeout: envMs("PRISMA_TX_TIMEOUT_MS", 5000),
    },
  });

globalForPrisma.prisma = prisma;
