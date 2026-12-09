"use server";

import { prisma } from "@/lib/prisma";
import {
  InventoryMovementType,
  InformalPurchaseType,
  ExpenseCategory,
} from "@prisma/client";
import { getOrCreateActiveEmployee } from "./employee-helper";
import { requirePermission } from "@/lib/auth/permissions";
import { auditPurchase, plain, sessionEmployeeId } from "./purchase-audit";
import {
  postInformalPurchaseJournalEntry,
  annulInformalPurchaseJournalEntry,
} from "@/lib/services/accounting/accounting-posting.service";

export interface PurchaseWithoutVoucherInput {
  purchaseType?: InformalPurchaseType | "InventoryItem" | "OperatingExpense";
  productId?: number;
  expenseCategory?: ExpenseCategory;
  itemDescription?: string;
  quantity?: number;
  amountPaid: number;
  date?: Date | string | null;
  informalPlaceOrVendor?: string;
  reason?: string;
  employeeId?: number;
}

export async function registerPurchaseWithoutVoucher(data: PurchaseWithoutVoucherInput) {
  const session = await requirePermission("compras.crear");
  const actorEmployeeId = data.employeeId ?? (await sessionEmployeeId(session));
  const purchaseType =
    (data.purchaseType as InformalPurchaseType) || InformalPurchaseType.InventoryItem;

  if (purchaseType === InformalPurchaseType.OperatingExpense) {
    if (!data.itemDescription || data.itemDescription.trim() === "") {
      throw new Error("La descripción del gasto es obligatoria");
    }
    if (!data.expenseCategory) {
      throw new Error("Debe seleccionar una categoría de gasto");
    }
    if (!data.amountPaid || data.amountPaid <= 0) {
      throw new Error("El monto pagado debe ser mayor a 0");
    }
  } else {
    // InventoryItem
    if (!data.productId) {
      throw new Error("Debe seleccionar un insumo");
    }
    if (!data.quantity || data.quantity <= 0) {
      throw new Error("La cantidad debe ser mayor a 0");
    }
    if (!data.amountPaid || data.amountPaid <= 0) {
      throw new Error("El monto pagado debe ser mayor a 0");
    }
  }

  const registered = await prisma.$transaction(async (tx) => {
    const validEmployeeId = await getOrCreateActiveEmployee(tx, actorEmployeeId);
    const purchaseDate = data.date ? new Date(data.date) : new Date();

    if (purchaseType === InformalPurchaseType.OperatingExpense) {
      const purchase = await tx.informalPurchase.create({
        data: {
          purchaseType: InformalPurchaseType.OperatingExpense,
          expenseCategory: data.expenseCategory,
          itemDescription: data.itemDescription!.trim(),
          quantity: data.quantity && data.quantity > 0 ? data.quantity : 1,
          amountPaid: data.amountPaid,
          date: purchaseDate,
          informalPlaceOrVendor: data.informalPlaceOrVendor?.trim() || null,
          reason: data.reason?.trim() || null,
          employeeId: validEmployeeId,
          productId: null,
          annulled: false,
        },
      });

      await postInformalPurchaseJournalEntry(tx, {
        informalPurchaseId: purchase.id,
        entryDate: purchaseDate,
        purchaseType: "OperatingExpense",
        amount: data.amountPaid,
        description: data.itemDescription!.trim(),
        responsible: "Compras",
      });

      return purchase;
    }

    // InventoryItem
    const product = await tx.product.findUnique({ where: { id: data.productId } });
    if (!product) {
      throw new Error("Insumo no encontrado");
    }

    const purchase = await tx.informalPurchase.create({
      data: {
        purchaseType: InformalPurchaseType.InventoryItem,
        productId: data.productId,
        employeeId: validEmployeeId,
        quantity: data.quantity!,
        amountPaid: data.amountPaid,
        date: purchaseDate,
        informalPlaceOrVendor: data.informalPlaceOrVendor?.trim() || null,
        reason: data.reason?.trim() || null,
        expenseCategory: null,
        itemDescription: null,
        annulled: false,
      },
    });

    const unitCost = data.amountPaid / data.quantity!;

    await tx.inventoryMovement.create({
      data: {
        productId: data.productId!,
        informalPurchaseId: purchase.id,
        movementType: InventoryMovementType.InformalPurchase,
        quantity: data.quantity!,
        unitCost,
        reason: data.reason?.trim() || `Compra menor sin comprobante #${purchase.id}`,
      },
    });

    const currentStock = Number(product.currentStock);
    const currentAverageCost = Number(product.averageCost);
    const newStock = currentStock + data.quantity!;

    let newAverageCost = 0;
    if (newStock > 0) {
      newAverageCost =
        (currentStock * currentAverageCost + data.quantity! * unitCost) / newStock;
    }

    await tx.product.update({
      where: { id: data.productId },
      data: {
        currentStock: newStock,
        lastCost: Math.round(unitCost * 100) / 100,
        averageCost: Math.round(newAverageCost * 100) / 100,
      },
    });

    await postInformalPurchaseJournalEntry(tx, {
      informalPurchaseId: purchase.id,
      entryDate: purchaseDate,
      purchaseType: "InventoryItem",
      amount: data.amountPaid,
      description: product.name,
      responsible: "Compras",
    });

    return purchase;
  });

  await auditPurchase(session, {
    action: "CREATE",
    entity: "CompraSinComprobante",
    entityId: registered.id,
    description: `Registró una compra sin comprobante de S/ ${Number(data.amountPaid).toFixed(2)}`,
    details: {
      after: plain({
        purchase_type: registered.purchaseType,
        expense_category: registered.expenseCategory,
        product_id: registered.productId,
        description: registered.itemDescription,
        quantity: registered.quantity,
        amount_paid: registered.amountPaid,
        vendor: registered.informalPlaceOrVendor,
      }),
    },
  });
  // Server Action: el cliente no puede recibir objetos Decimal de Prisma; se devuelven números planos.
  return {
    ...registered,
    quantity: Number(registered.quantity),
    amountPaid: Number(registered.amountPaid),
  };
}

export async function annulInformalPurchase(
  id: number,
  reason: string,
  employeeId?: number
) {
  const session = await requirePermission("compras.eliminar");
  const actorEmployeeId = employeeId ?? (await sessionEmployeeId(session));
  if (!reason || reason.trim() === "") {
    throw new Error("El motivo de anulación es obligatorio");
  }

  const annulled = await prisma.$transaction(async (tx) => {
    const purchase = await tx.informalPurchase.findUnique({
      where: { id },
      include: { product: true },
    });

    if (!purchase) {
      throw new Error("Compra menor no encontrada");
    }

    if (purchase.annulled) {
      throw new Error("Esta compra ya está anulada");
    }

    const validEmployeeId = await getOrCreateActiveEmployee(tx, actorEmployeeId);

    if (
      purchase.purchaseType === InformalPurchaseType.InventoryItem &&
      purchase.productId
    ) {
      const product = await tx.product.findUnique({
        where: { id: purchase.productId },
      });

      if (!product) {
        throw new Error("Insumo no encontrado");
      }

      const currentStock = Number(product.currentStock);
      const purchaseQty = Number(purchase.quantity);

      if (currentStock < purchaseQty) {
        throw new Error(
          `Stock insuficiente para revertir. Stock actual: ${currentStock}, necesario: ${purchaseQty}`
        );
      }

      const unitCost =
        purchase.amountPaid && purchaseQty > 0
          ? Number(purchase.amountPaid) / purchaseQty
          : null;

      await tx.inventoryMovement.create({
        data: {
          productId: purchase.productId,
          informalPurchaseId: purchase.id,
          movementType: InventoryMovementType.InformalPurchase,
          quantity: -purchaseQty,
          unitCost,
          reason: `Anulación compra menor #${purchase.id}: ${reason.trim()}`,
        },
      });

      await tx.product.update({
        where: { id: purchase.productId },
        data: {
          currentStock: currentStock - purchaseQty,
        },
      });
    }

    const updated = await tx.informalPurchase.update({
      where: { id },
      data: {
        annulled: true,
        annulledAt: new Date(),
        annulledById: validEmployeeId,
        annulmentReason: reason.trim(),
      },
    });

    await annulInformalPurchaseJournalEntry(tx, {
      informalPurchaseId: purchase.id,
      entryDate: new Date(),
      purchaseType: purchase.purchaseType as "InventoryItem" | "OperatingExpense",
      amount: Number(purchase.amountPaid),
      reason: reason.trim(),
      responsible: "Compras",
    });

    return updated;
  });

  await auditPurchase(session, {
    action: "STATUS_CHANGE",
    entity: "CompraSinComprobante",
    entityId: id,
    description: `Anuló la compra sin comprobante #${id}`,
    details: {
      before: { annulled: false },
      after: plain({ annulled: true, reason: reason.trim(), amount_paid: annulled.amountPaid }),
    },
  });
  return annulled;
}

export async function getPurchasesWithoutVoucher() {
  await requirePermission("compras.ver");
  try {
    const list = await prisma.informalPurchase.findMany({
      include: {
        product: true,
        employee: true,
        annulledBy: true,
      },
      orderBy: [{ date: "desc" }, { id: "desc" }],
    });

    return list.map((p) => {
      const qty = Number(p.quantity);
      const amount = Number(p.amountPaid);
      const unitCost = qty > 0 ? Math.round((amount / qty) * 100) / 100 : 0;

      return {
        ...p,
        quantity: qty,
        amountPaid: amount,
        unitCost,
      };
    });
  } catch (error) {
    console.error("Error al obtener compras sin comprobante:", error);
    return [];
  }
}
