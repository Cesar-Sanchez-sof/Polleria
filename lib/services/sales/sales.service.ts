import type { Prisma } from "@prisma/client";
import { ClosedPeriodError } from "@/lib/accounting/closing";
import { formatDateToIso } from "@/lib/dates";
import { ConflictError, NotFoundError, ValidationError } from "@/lib/http/route-handler";
import { prisma } from "@/lib/prisma";
import { broadcastRealtimeEvent } from "@/lib/realtime/event-emitter";
import { postSaleJournalEntries } from "@/lib/services/accounting/accounting-posting.service";
import {
  buildVoucherS3Key,
  decodeProofImage,
  getS3Config,
  readPaymentProof,
  uploadPaymentProofToS3,
  uploadVoucherToS3,
} from "@/lib/services/integrations/s3-storage.service";
import { findOrCreateCustomerForSale } from "@/lib/services/sales/customers.service";
import { assertItemsServed } from "@/lib/services/sales/order-service-status";
import { createVoucherPdf } from "@/lib/services/sales/voucher-pdf";
import {
  getPrinterConfig,
  getRestaurantInfo,
} from "@/lib/services/settings/restaurant-config.service";
import { calculateChangeAmount, calculateDailySalesSummary } from "@/lib/utils/sales-helpers";
import { formatVoucherCode, isValidVoucherSeries } from "@/lib/utils/series-validation";

export interface SplitPaymentInput {
  paymentTypeId?: number;
  payment_type_id?: number;
  amount?: number;
}

export interface SaleItemSelectionInput {
  orderItemId?: number;
  order_item_id?: number;
  quantity?: number;
}

export interface RegisterSaleInput {
  orderId?: number;
  order_id?: number;
  orderItems?: SaleItemSelectionInput[];
  cashSessionId?: number;
  cash_session_id?: number;
  paymentTypeId?: number;
  payment_type_id?: number;
  payments?: SplitPaymentInput[];
  voucherType?: "Boleta" | "Factura";
  voucher_type?: "Boleta" | "Factura";
  series?: string;
  serie?: string;
  customer?: {
    documentNumber?: string;
    document_number?: string;
    firstName?: string;
    name?: string;
    personType?: "Natural" | "Legal" | "Juridico";
    person_type?: "Natural" | "Legal" | "Juridico";
    phone?: string;
  };
  amountReceived?: number;
  received_amount?: number;
  gateway?: {
    provider?: string;
    mode?: "tap_to_pay" | "qr" | "manual";
    operationId?: string;
  };
  yapeProofImage?: string;
}

export interface SaleInvoiceDto {
  id: number;
  voucherType: string;
  series: string;
  number: number;
  fullCode: string;
  s3Url: string;
  /** Enlace autenticado a la foto de Yape; lo completa la ruta HTTP (necesita la sesión). */
  yapeProofUrl: string | null;
  /** `true` si la venta tiene guardada la foto del comprobante de Yape. */
  hasYapeProof: boolean;
  issuedAt: string;
  subtotal: number;
  igv: number;
  total: number;
  paymentMethod: string;
  amountReceived: number;
  change: number;
  customer: {
    id?: number;
    firstName: string;
    documentNumber: string;
    personType: string;
  };
  origin: string;
  items: Array<{
    name: string;
    quantity: number;
    unitPrice: number;
    subtotal: number;
    notes: string;
  }>;
}

function mapOrderItemsToInvoiceItems(
  items: Array<{
    quantity: number;
    unitPrice: Prisma.Decimal | number;
    subtotal: Prisma.Decimal | number;
    notes: string | null;
    product: { name: string };
  }> = [],
) {
  return items.map((d) => ({
    name: d.product.name,
    quantity: d.quantity,
    unitPrice: Number(d.unitPrice),
    subtotal: Number(d.subtotal),
    notes: d.notes || "",
  }));
}

export interface RegisterSaleResult {
  message: string;
  journalEntriesCount: number;
  journalEntryIds: number[];
  invoice: SaleInvoiceDto;
  remainingItems: Array<{
    id: number;
    productId: number;
    name: string;
    quantity: number;
    unitPrice: number;
    subtotal: number;
    notes: string;
  }>;
  printData?: unknown;
}

export function calculateRoundedSaleTotal(subtotals: number[]): number {
  const totalCents = subtotals.reduce((total, subtotal) => total + Math.round(subtotal * 100), 0);
  return totalCents / 100;
}

/**
 * Registra una venta completa con emisión de comprobante, liberación de mesas,
 * actualización de caja y asientos contables automáticos.
 */
export async function registerSale(body: RegisterSaleInput): Promise<RegisterSaleResult> {
  if (!body || typeof body !== "object") {
    throw new ValidationError("Datos de venta no válidos.");
  }

  const orderId = Number(body.orderId ?? body.order_id);
  const paymentTypeId = body.paymentTypeId ?? body.payment_type_id;
  const voucherType = body.voucherType ?? body.voucher_type;
  const customerInput = body.customer;
  const amountReceived = body.amountReceived ?? body.received_amount;
  const receivedAmount =
    amountReceived === undefined ? undefined : Math.round(Number(amountReceived) * 100) / 100;
  if (receivedAmount !== undefined && (!Number.isFinite(receivedAmount) || receivedAmount < 0)) {
    throw new ValidationError("El monto recibido no es válido.");
  }

  if (!orderId || Number.isNaN(orderId)) {
    throw new ValidationError("ID de pedido inválido.");
  }

  // Se valida antes de cobrar: una foto corrupta no debe descubrirse con la venta ya registrada.
  if (body.yapeProofImage && !decodeProofImage(body.yapeProofImage)) {
    throw new ValidationError(
      "La foto del comprobante de Yape no es válida. Use una imagen JPG, PNG o WEBP.",
    );
  }

  const splitPayments = body.payments;
  const isSplitPayment = Array.isArray(splitPayments) && splitPayments.length > 0;

  if (!isSplitPayment && (!paymentTypeId || Number.isNaN(Number(paymentTypeId)))) {
    throw new ValidationError("Debe seleccionar un método de pago válido.");
  }

  let paymentType: { id: number; name: string; active: boolean } | null = null;
  const paymentsList: Array<{ paymentTypeId: number; amount: number; name: string }> = [];

  if (isSplitPayment) {
    const paymentTypesDb = await prisma.paymentType.findMany({ where: { active: true } });
    const pMap = new Map(paymentTypesDb.map((p) => [p.id, p]));

    for (const sp of splitPayments) {
      const pid = Number(sp.paymentTypeId ?? sp.payment_type_id);
      const amt = Number(sp.amount);
      const found = pMap.get(pid);

      if (!found || Number.isNaN(amt) || amt <= 0) {
        throw new ValidationError(
          "Uno o más métodos de pago divididos son inválidos o tienen montos menores o iguales a cero.",
        );
      }
      paymentsList.push({ paymentTypeId: pid, amount: amt, name: found.name });
    }
  } else {
    paymentType = await prisma.paymentType.findUnique({
      where: { id: Number(paymentTypeId) },
    });

    if (!paymentType || !paymentType.active) {
      throw new ValidationError("Método de pago no válido o inactivo.");
    }
  }

  const order = await prisma.salesOrder.findUnique({
    where: { id: orderId },
    include: {
      tables: { include: { table: true } },
      items: { include: { product: true } },
    },
  });

  if (!order) {
    throw new NotFoundError("Pedido no encontrado.");
  }

  if (order.status === "Closed") {
    throw new ValidationError("El pedido ya se encuentra cerrado y facturado.");
  }

  if (order.status === "Cancelled") {
    throw new ValidationError("No se puede facturar un pedido cancelado.");
  }

  const requestedItems = body.orderItems;
  const selectedQuantityByItemId = new Map<number, number>();
  if (requestedItems !== undefined) {
    if (!Array.isArray(requestedItems) || requestedItems.length === 0) {
      throw new ValidationError("Selecciona al menos un producto para el comprobante.");
    }
    for (const selection of requestedItems) {
      if (!selection || typeof selection !== "object") {
        throw new ValidationError("La selección de productos del comprobante no es válida.");
      }
      const itemId = Number(selection.orderItemId ?? selection.order_item_id);
      const quantity = Number(selection.quantity);
      if (
        !Number.isInteger(itemId) ||
        itemId <= 0 ||
        !Number.isInteger(quantity) ||
        quantity <= 0
      ) {
        throw new ValidationError("La selección de productos del comprobante no es válida.");
      }
      if (selectedQuantityByItemId.has(itemId)) {
        throw new ValidationError("No repitas un producto en la selección del comprobante.");
      }
      selectedQuantityByItemId.set(itemId, quantity);
    }
  } else {
    for (const item of order.items) {
      const remaining = item.quantity - item.billedQuantity;
      if (remaining > 0) selectedQuantityByItemId.set(item.id, remaining);
    }
  }

  const selectedItems = [...selectedQuantityByItemId.entries()].map(([itemId, quantity]) => {
    const item = order.items.find((candidate) => candidate.id === itemId);
    if (!item)
      throw new ValidationError("Uno de los productos seleccionados no pertenece al pedido.");
    const remaining = item.quantity - item.billedQuantity;
    if (quantity > remaining) {
      throw new ValidationError(
        `Solo quedan ${remaining} unidades de ${item.product.name} por facturar.`,
      );
    }
    return {
      item,
      quantity,
      subtotal: Math.round(Number(item.unitPrice) * quantity * 100) / 100,
    };
  });
  if (selectedItems.length === 0) {
    throw new ConflictError("El pedido ya no tiene productos pendientes de facturación.");
  }

  assertItemsServed(
    order.code,
    selectedItems.map((selection) => selection.item),
    order.status,
  );

  const roundedTotal = calculateRoundedSaleTotal(
    selectedItems.map((selection) => selection.subtotal),
  );

  if (isSplitPayment) {
    const sumSplits = paymentsList.reduce((acc, p) => acc + p.amount, 0);
    const diff = Math.abs(sumSplits - roundedTotal);
    if (diff > 0.05) {
      throw new ValidationError(
        `La suma de pagos divididos (S/ ${sumSplits.toFixed(2)}) no coincide con el total de la comanda (S/ ${roundedTotal.toFixed(2)}).`,
      );
    }
  }

  if (!isSplitPayment && paymentType?.name === "Efectivo" && receivedAmount !== undefined) {
    const cashValidation = calculateChangeAmount(roundedTotal, receivedAmount);
    if (!cashValidation.isValid)
      throw new ValidationError(cashValidation.error ?? "Monto recibido insuficiente.");
  }

  // Resolver o registrar cliente
  const customerResult = await findOrCreateCustomerForSale(customerInput);
  const customerId = customerResult.id;
  const customerName = customerResult.name;
  const customerDoc = customerResult.document;
  const personType = customerResult.personType;

  const docType = voucherType === "Factura" ? "Factura" : "Boleta";

  const printerConfig = await getPrinterConfig();
  const configuredSeries =
    docType === "Factura"
      ? printerConfig?.series?.factura || ""
      : printerConfig?.series?.boleta || "";

  const requestedSeries = (body.series ?? body.serie)?.trim().toUpperCase();
  const series = requestedSeries || configuredSeries;

  if (!isValidVoucherSeries(series, docType)) {
    throw new ValidationError(
      `Serie inválida "${series}" para ${docType}. Debe cumplir con el formato ${docType === "Factura" ? "F###" : "B###"} autorizado por SUNAT.`,
    );
  }

  const lastVoucher = await prisma.salesInvoice.findFirst({
    where: { series },
    orderBy: { number: "desc" },
    select: { number: true },
  });

  const sequentialNumber = (lastVoucher?.number || 0) + 1;
  const fullCode = formatVoucherCode(series, sequentialNumber);

  // Sesión de caja activa
  let currentSessionId: number | null = null;
  const explicitSessionId = Number(body.cashSessionId ?? body.cash_session_id);
  if (explicitSessionId && !Number.isNaN(explicitSessionId)) {
    currentSessionId = explicitSessionId;
  } else {
    try {
      const activeSess = await prisma.cashSession.findFirst({
        where: { status: "OPEN" },
        orderBy: { id: "desc" },
        select: { id: true },
      });
      if (activeSess) {
        currentSessionId = activeSess.id;
      }
    } catch (e) {
      console.warn("[sales.service] Aviso al consultar sesión activa de caja:", e);
    }
  }

  const taxableSubtotal = Math.round((roundedTotal / 1.18) * 100) / 100;
  const calculatedIgv = Math.round((roundedTotal - taxableSubtotal) * 100) / 100;

  const initialS3Key = buildVoucherS3Key({
    voucherId: 0,
    voucherType: docType,
    serie: series,
    number: sequentialNumber,
    date: new Date(),
  });

  const { endpoint, bucket } = getS3Config();
  const hasValidRemoteCreds =
    process.env.AWS_ACCESS_KEY_ID &&
    !process.env.AWS_ACCESS_KEY_ID.includes("placeholder") &&
    endpoint &&
    !endpoint.includes("s3.neon.tech");
  const initialS3Url = hasValidRemoteCreds
    ? `${endpoint}/${bucket}/${initialS3Key}`
    : `/storage/comprobantes/${initialS3Key}`;

  const now = new Date();
  const peruDateFormatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Lima",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
  const [pYear, pMonth, pDay] = peruDateFormatter.format(now).split("-").map(Number);
  const peruDateOnly = new Date(Date.UTC(pYear, pMonth - 1, pDay));

  const paymentMethodName = isSplitPayment
    ? `Pago en Partes (${paymentsList.map((p) => `${p.name}: S/ ${p.amount.toFixed(2)}`).join(" + ")})`
    : (paymentType?.name ?? "Efectivo");

  const transaction = await prisma.$transaction(
    async (tx) => {
      await tx.$queryRaw`SELECT "id" FROM "sales_order" WHERE "id" = ${order.id} FOR UPDATE`;
      const lockedOrder = await tx.salesOrder.findUnique({
        where: { id: order.id },
        select: { status: true },
      });
      if (!lockedOrder || lockedOrder.status === "Closed") {
        throw new ConflictError("El pedido ya se encuentra cerrado y facturado.");
      }
      if (lockedOrder.status === "Cancelled") {
        throw new ValidationError("No se puede facturar un pedido cancelado.");
      }

      const lockedItems = await tx.orderItem.findMany({
        where: { orderId: order.id },
        select: { id: true, quantity: true, billedQuantity: true },
      });
      const lockedItemsById = new Map(lockedItems.map((item) => [item.id, item]));
      for (const selection of selectedItems) {
        const current = lockedItemsById.get(selection.item.id);
        if (!current || selection.quantity > current.quantity - current.billedQuantity) {
          throw new ConflictError(
            "La cantidad pendiente cambió. Actualiza el pedido e inténtalo de nuevo.",
          );
        }
        const updatedItem = await tx.orderItem.updateMany({
          where: {
            id: current.id,
            orderId: order.id,
            billedQuantity: current.billedQuantity,
          },
          data: { billedQuantity: { increment: selection.quantity } },
        });
        if (updatedItem.count !== 1) {
          throw new ConflictError(
            "La cantidad pendiente cambió. Actualiza el pedido e inténtalo de nuevo.",
          );
        }
        current.billedQuantity += selection.quantity;
      }
      const fullyBilled = lockedItems.every((item) => item.billedQuantity >= item.quantity);
      const remainingItems = fullyBilled
        ? []
        : lockedItems.flatMap((lockedItem) => {
            const item = order.items.find((candidate) => candidate.id === lockedItem.id);
            const quantity = item ? item.quantity - lockedItem.billedQuantity : 0;
            return item && quantity > 0
              ? [
                  {
                    id: item.id,
                    productId: item.productId,
                    name: item.product.name,
                    quantity,
                    unitPrice: Number(item.unitPrice),
                    subtotal: Math.round(Number(item.unitPrice) * quantity * 100) / 100,
                    notes: item.notes ?? "",
                  },
                ]
              : [];
          });

      const invoiceData: Prisma.SalesInvoiceUncheckedCreateInput = {
        orderId: order.id,
        customerId,
        voucherType: docType,
        series,
        number: sequentialNumber,
        subtotal: taxableSubtotal,
        igv: calculatedIgv,
        totalAmount: roundedTotal,
        status: "Issued",
        s3Url: initialS3Url,
        issuedAt: peruDateOnly,
        createdAt: now,
      };

      if (currentSessionId) {
        invoiceData.cashSessionId = currentSessionId;
      }

      const invoice = await tx.salesInvoice.create({
        data: invoiceData,
      });

      await tx.salesInvoiceItem.createMany({
        data: selectedItems.map(({ item, quantity, subtotal }) => ({
          salesInvoiceId: invoice.id,
          orderItemId: item.id,
          name: item.product.name,
          quantity,
          unitPrice: item.unitPrice,
          subtotal,
          notes: item.notes,
        })),
      });

      if (isSplitPayment) {
        for (const p of paymentsList) {
          await tx.salesPayment.create({
            data: {
              salesInvoiceId: invoice.id,
              paymentTypeId: p.paymentTypeId,
              amount: p.amount,
              paidAt: now,
            },
          });
        }
      } else {
        await tx.salesPayment.create({
          data: {
            salesInvoiceId: invoice.id,
            paymentTypeId: paymentType!.id,
            amount: roundedTotal,
            paidAt: now,
          },
        });
      }

      if (fullyBilled) {
        await tx.salesOrder.update({
          where: { id: order.id },
          data: { status: "Closed" },
        });
      }

      if (order.tables.length > 0) {
        for (const pm of order.tables) {
          await tx.diningTable.update({
            where: { id: pm.tableId },
            data: { active: true },
          });
        }
      }

      if (currentSessionId) {
        try {
          let cashIncrement = 0;
          let otherIncrement = 0;

          if (isSplitPayment) {
            for (const sp of paymentsList) {
              if (sp.name.toLowerCase().includes("efectivo")) {
                cashIncrement += sp.amount;
              } else {
                otherIncrement += sp.amount;
              }
            }
          } else {
            if (paymentType?.name.toLowerCase().includes("efectivo")) {
              cashIncrement = roundedTotal;
            } else {
              otherIncrement = roundedTotal;
            }
          }

          await tx.cashSession.update({
            where: { id: currentSessionId },
            data: {
              salesCash: { increment: Math.round(cashIncrement * 100) / 100 },
              salesOther: { increment: Math.round(otherIncrement * 100) / 100 },
              totalSales: { increment: roundedTotal },
            },
          });
        } catch (errSession) {
          console.warn(
            "[sales.service] No se pudo actualizar ventas en sesión de caja:",
            errSession,
          );
        }
      }

      let journalEntryIds: number[] = [];
      try {
        journalEntryIds = await postSaleJournalEntries(tx, {
          salesInvoiceId: invoice.id,
          orderId: order.id,
          voucherCode: fullCode,
          entryDate: now,
          subtotal: taxableSubtotal,
          igv: calculatedIgv,
          total: roundedTotal,
          paymentMethodName,
          payments: isSplitPayment
            ? paymentsList.map((p) => ({ name: p.name, amount: p.amount }))
            : undefined,
          responsible: "Caja",
        });
      } catch (acctError: unknown) {
        if (acctError instanceof ClosedPeriodError) {
          throw new ValidationError(acctError.message);
        }
        console.warn(
          "[sales.service] Error al registrar asientos automáticos de venta:",
          acctError,
        );
      }

      return { invoice, journalEntryIds, fullyBilled, remainingItems };
    },
    { maxWait: 10000, timeout: 30000 },
  );

  let finalS3Url: string =
    typeof transaction.invoice.s3Url === "string" ? transaction.invoice.s3Url : "";
  let hasYapeProof = false;
  if (body.yapeProofImage) {
    try {
      const proof = await uploadPaymentProofToS3({
        orderId: order.id,
        serie: series,
        number: sequentialNumber,
        imageBase64: body.yapeProofImage,
      });
      if (proof.status === "guardado") {
        await prisma.salesInvoice.update({
          where: { id: transaction.invoice.id },
          data: { yapeProofKey: proof.s3Key },
        });
        hasYapeProof = true;
      } else {
        console.warn("[sales.service] No se guardó la foto de Yape:", proof.message);
      }
    } catch (proofError) {
      console.warn("[sales.service] Aviso al guardar la foto de Yape:", proofError);
    }
  }

  try {
    const restaurant = await getRestaurantInfo();
    const pdf = await createVoucherPdf({
      restaurant: {
        name: restaurant.commercialName || restaurant.name,
        ruc: restaurant.ruc,
        address: restaurant.address,
        footer: restaurant.ticketFooter || "Gracias por su preferencia",
      },
      voucherType: docType,
      code: fullCode,
      issuedAt: now,
      customer: { name: customerName, documentNumber: customerDoc },
      items: selectedItems.map(({ item, quantity, subtotal }) => ({
        name: item.product.name,
        quantity,
        subtotal,
      })),
      subtotal: taxableSubtotal,
      igv: calculatedIgv,
      total: roundedTotal,
      paymentMethod: paymentMethodName,
    });
    const s3Res = await uploadVoucherToS3(
      {
        voucherId: transaction.invoice.id,
        voucherType: docType as "Boleta" | "Factura",
        serie: series,
        number: sequentialNumber,
        format: "pdf",
        date: transaction.invoice.issuedAt ? new Date(transaction.invoice.issuedAt) : now,
      },
      pdf,
    );

    const publicUrl = s3Res?.publicUrl;
    if (publicUrl) {
      finalS3Url = publicUrl;
      if (publicUrl !== initialS3Url) {
        await prisma.salesInvoice.update({
          where: { id: transaction.invoice.id },
          data: { s3Url: finalS3Url },
        });
      }
    }
  } catch (s3Error) {
    console.warn("[sales.service] Aviso en almacenamiento S3 de comprobante:", s3Error);
  }

  const primaryTableOrder =
    order.tables.find((t) => !t.notes?.includes("[Anexa a Mesa")) ?? order.tables[0];
  const associatedTable = primaryTableOrder?.table ?? null;
  const change =
    receivedAmount === undefined
      ? 0
      : Math.max(0, Math.round((receivedAmount - roundedTotal) * 100) / 100);

  const safeIssuedAt = (transaction.invoice.createdAt || now).toISOString();

  try {
    broadcastRealtimeEvent("PAYMENT_RECEIVED", {
      orderId: order.id,
      orderCode: order.code,
      voucherCode: fullCode,
      total: roundedTotal,
      paymentMethod: paymentMethodName,
      origin: associatedTable ? `Mesa ${associatedTable.number}` : "Llevar",
    });

    broadcastRealtimeEvent("TABLE_UPDATED", {
      orderId: order.id,
      reason: transaction.fullyBilled ? "COBRO_FINALIZADO" : "COBRO_PARCIAL",
    });
  } catch (rtErr) {
    console.warn("[sales.service] Error al emitir evento en tiempo real:", rtErr);
  }

  return {
    message: transaction.fullyBilled
      ? "Venta registrada, pedido cerrado, mesa liberada y asientos contables generados."
      : "Comprobante emitido. El pedido permanece abierto con productos pendientes de facturar.",
    journalEntriesCount: transaction.journalEntryIds?.length || 0,
    journalEntryIds: transaction.journalEntryIds || [],
    invoice: {
      id: transaction.invoice.id,
      voucherType: docType,
      series,
      number: sequentialNumber,
      fullCode,
      s3Url: finalS3Url,
      yapeProofUrl: null,
      hasYapeProof,
      issuedAt: safeIssuedAt,
      subtotal: taxableSubtotal,
      igv: calculatedIgv,
      total: roundedTotal,
      paymentMethod: paymentMethodName,
      amountReceived: receivedAmount ?? roundedTotal,
      change,
      customer: {
        id: customerId,
        firstName: customerName,
        documentNumber: customerDoc,
        personType,
      },
      origin: associatedTable ? `Mesa ${associatedTable.number}` : "Llevar",
      items: selectedItems.map(({ item, quantity, subtotal }) => ({
        name: item.product.name,
        quantity,
        unitPrice: Number(item.unitPrice),
        subtotal,
        notes: item.notes ?? "",
      })),
    },
    remainingItems: transaction.remainingItems,
  };
}

/**
 * Consulta la lista histórica de comprobantes de venta con resumen diario.
 */
export async function listSalesVouchers(filters?: {
  date?: string | null;
  customerId?: string | number | null;
}) {
  const dateParam = filters?.date;
  const whereClause: Record<string, unknown> = {};

  if (
    filters?.customerId !== undefined &&
    filters?.customerId !== null &&
    filters.customerId !== ""
  ) {
    const parsedCustomerId = Number(filters.customerId);
    if (Number.isInteger(parsedCustomerId) && parsedCustomerId > 0) {
      whereClause.customerId = parsedCustomerId;
    }
  }

  if (dateParam && dateParam !== "all" && dateParam !== "todas") {
    let baseDate: Date;
    if (dateParam === "today" || dateParam === "hoy") {
      baseDate = new Date();
    } else {
      baseDate = new Date(dateParam);
    }

    const startDate = new Date(baseDate);
    startDate.setHours(0, 0, 0, 0);
    const endDate = new Date(baseDate);
    endDate.setHours(23, 59, 59, 999);

    whereClause.createdAt = {
      gte: startDate,
      lte: endDate,
    };
  }

  const vouchers = await prisma.salesInvoice.findMany({
    where: whereClause,
    include: {
      customer: true,
      payments: {
        include: {
          paymentType: true,
        },
      },
      items: { orderBy: { id: "asc" } },
      journalEntries: {
        select: {
          id: true,
          code: true,
          book: true,
          entryDate: true,
          createdAt: true,
          description: true,
          status: true,
        },
      },
      order: {
        include: {
          tables: {
            include: {
              table: true,
            },
          },
          items: {
            include: {
              product: true,
            },
          },
        },
      },
    },
    orderBy: { id: "desc" },
    take: 150,
  });

  const formattedList = vouchers.map((c) => {
    const customerName = c.customer
      ? `${c.customer.firstName}${c.customer.lastName ? " " + c.customer.lastName : ""}`.trim()
      : "CLIENTE GENERAL";
    const primaryTableOrder =
      c.order?.tables.find((t) => !t.notes?.includes("[Anexa a Mesa")) ?? c.order?.tables[0];
    const associatedTable = primaryTableOrder?.table;
    const paymentMethod = c.payments[0]?.paymentType?.name || "Efectivo";

    return {
      id: c.id,
      orderId: c.orderId,
      voucherType: c.voucherType as "Boleta" | "Factura" | "Ticket",
      series: c.series,
      number: c.number,
      fullCode: formatVoucherCode(c.series, c.number),
      s3Url:
        c.s3Url ||
        `/storage/comprobantes/${buildVoucherS3Key({
          voucherId: c.id,
          voucherType: c.voucherType as "Boleta" | "Factura" | "Ticket",
          serie: c.series,
          number: c.number,
          date: c.createdAt,
        })}`,
      issuedAt: c.createdAt.toISOString(),
      subtotal: Number(c.subtotal),
      igv: Number(c.igv),
      total: Number(c.totalAmount),
      status: c.status,
      hasYapeProof: Boolean(c.yapeProofKey),
      paymentMethod,
      amountReceived: Number(c.totalAmount),
      change: 0,
      customer: {
        id: c.customer?.id,
        firstName: customerName,
        documentNumber: c.customer?.documentNumber || "00000000",
        personType: c.customer?.personType || "Natural",
      },
      origin: associatedTable ? `Mesa ${associatedTable.number}` : "Pedido Para Llevar",
      journalEntries: (c.journalEntries || []).map((je) => ({
        id: je.id,
        code: je.code,
        book: je.book,
        entryDate: formatDateToIso(je.entryDate),
        createdAt: je.createdAt.toISOString(),
        description: je.description,
        status: je.status ? "Registrado" : "Anulado",
      })),
      items:
        c.items.length > 0
          ? c.items.map((item) => ({
              name: item.name,
              quantity: item.quantity,
              unitPrice: Number(item.unitPrice),
              subtotal: Number(item.subtotal),
              notes: item.notes ?? "",
            }))
          : mapOrderItemsToInvoiceItems(c.order?.items || []),
    };
  });

  const dailySummary = calculateDailySalesSummary(
    formattedList.map((v) => ({
      total: v.total,
      paymentMethod: v.paymentMethod,
      voucherType: v.voucherType,
      issuedAt: v.issuedAt,
    })),
  );

  return {
    data: formattedList,
    dailySummary,
  };
}

/** Genera el PDF desde los datos persistidos para que también funcionen comprobantes anteriores. */
export async function getVoucherPdfById(voucherId: number): Promise<Uint8Array> {
  if (!Number.isSafeInteger(voucherId) || voucherId <= 0) {
    throw new ValidationError("ID de comprobante inválido.");
  }

  const invoice = await prisma.salesInvoice.findUnique({
    where: { id: voucherId },
    include: {
      customer: true,
      items: { orderBy: { id: "asc" } },
      payments: { include: { paymentType: true } },
    },
  });
  if (!invoice) throw new NotFoundError("Comprobante no encontrado.");

  const restaurant = await getRestaurantInfo();
  return createVoucherPdf({
    restaurant: {
      name: restaurant.commercialName || restaurant.name,
      ruc: restaurant.ruc,
      address: restaurant.address,
      footer: restaurant.ticketFooter || "Gracias por su preferencia",
    },
    voucherType: invoice.voucherType,
    code: formatVoucherCode(invoice.series, invoice.number),
    issuedAt: invoice.createdAt,
    customer: {
      name: `${invoice.customer.firstName} ${invoice.customer.lastName || ""}`.trim(),
      documentNumber: invoice.customer.documentNumber,
    },
    items: invoice.items.map((item) => ({
      name: item.name,
      quantity: item.quantity,
      subtotal: Number(item.subtotal),
    })),
    subtotal: Number(invoice.subtotal),
    igv: Number(invoice.igv),
    total: Number(invoice.totalAmount),
    paymentMethod:
      invoice.payments.map((payment) => payment.paymentType.name).join(" + ") || "Sin especificar",
  });
}

/**
 * Consulta el detalle y URL de descarga de un comprobante almacenado en S3.
 */
export async function getVoucherDetailsById(voucherId: number): Promise<{
  invoiceCode: string;
  issuedAt: Date;
  total: Prisma.Decimal;
}> {
  if (!voucherId || Number.isNaN(voucherId)) {
    throw new ValidationError("ID de comprobante inválido.");
  }

  const invoice = await prisma.salesInvoice.findUnique({
    where: { id: voucherId },
    include: {
      customer: true,
    },
  });

  if (!invoice) {
    throw new NotFoundError("Comprobante no encontrado.");
  }

  return {
    invoiceCode: `${invoice.series}-${String(invoice.number).padStart(6, "0")}`,
    issuedAt: invoice.issuedAt,
    total: invoice.totalAmount,
  };
}

/**
 * Devuelve la foto del comprobante de Yape de una venta, para que quien cobra o audita pueda
 * verificar el nombre y el número de operación. Lanza `NotFoundError` si la venta no la tiene.
 */
export async function getVoucherYapeProofById(
  voucherId: number,
): Promise<{ body: Buffer; contentType: string }> {
  if (!Number.isSafeInteger(voucherId) || voucherId <= 0) {
    throw new ValidationError("ID de comprobante inválido.");
  }

  const invoice = await prisma.salesInvoice.findUnique({
    where: { id: voucherId },
    select: { yapeProofKey: true },
  });
  if (!invoice?.yapeProofKey) {
    throw new NotFoundError("Esta venta no tiene foto de comprobante de Yape.");
  }

  const proof = await readPaymentProof(invoice.yapeProofKey);
  if (!proof) throw new NotFoundError("No se encontró el archivo de la foto de Yape.");
  return proof;
}
