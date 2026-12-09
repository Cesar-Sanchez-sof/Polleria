import { PrismaClient } from "@prisma/client";

/** Platos preparados que usan los escenarios de venta (stock inicial del seed de demostración). */
const DISHES_TO_RESTOCK = [
  "1/4 Pollo a la Brasa",
  "1/2 Pollo a la Brasa",
  "1 Pollo a la Brasa Entero",
  "Mostrito Brasa Clásico",
  "Porción de Papas Fritas",
  "Ensalada Clásica Familiar",
  "Jarra de Chicha Morada 1L",
];

const MIN_STOCK = 60;

/**
 * Repone el stock de los platos usados por los E2E de venta.
 * La BD de pruebas persiste entre corridas (locales y CI) y el seed solo carga el stock
 * inicial una vez; sin esto cada venta lo consume hasta que el botón del plato queda
 * deshabilitado ("agotado") y los escenarios de Ventas fallan.
 * Se omite con E2E_RESTOCK=0.
 */
export async function restockDishesForE2E(): Promise<void> {
  if (process.env.E2E_RESTOCK === "0" || !process.env.DATABASE_URL) return;
  const prisma = new PrismaClient({ log: ["error"] });
  try {
    await prisma.product.updateMany({
      where: {
        name: { in: DISHES_TO_RESTOCK },
        type: "FinishedProduct",
        currentStock: { lt: MIN_STOCK },
      },
      data: { currentStock: MIN_STOCK },
    });
  } finally {
    await prisma.$disconnect();
  }
}

/**
 * Elimina los permisos creados por corridas E2E anteriores (motivo "Permiso E2E-…").
 * El escenario de RRHH consume una fecha libre por corrida para el mismo empleado; sin esta
 * limpieza se agotan las fechas candidatas y la solicitud nueva queda fuera de la primera página.
 */
export async function cleanupE2ELeaves(): Promise<void> {
  if (process.env.E2E_RESTOCK === "0" || !process.env.DATABASE_URL) return;
  const prisma = new PrismaClient({ log: ["error"] });
  try {
    await prisma.leaveRequest.deleteMany({ where: { reason: { startsWith: "Permiso E2E-" } } });
  } finally {
    await prisma.$disconnect();
  }
}
