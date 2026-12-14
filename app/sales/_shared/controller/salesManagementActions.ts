"use client";

import { toast } from "sonner";

import {
  closeCashSession,
  getCashSessionStatus,
  openCashSession,
  registerCashMovement,
} from "@/lib/services/sales/cash-register.service";

import {
  type CustomerItem,
  cancelOrder,
  createCustomer,
  createOrder,
  editOrder,
  type MenuProduct,
  type OrderLineItem,
  type OrderSummary,
  registerSale,
  type TableItem,
  updateOrderStatus,
} from "@/lib/services/sales/tables.service";

import { isBeverage } from "@/lib/utils/product-category";
import {
  calculateChangeAmount,
  canEditOrder,
  validateCustomerDocument,
} from "@/lib/utils/sales-helpers";
import { rememberOwnOrder } from "@/lib/utils/waiter-alerts";

import {
  buildOrderSuccessMessage,
  buildPaymentGateway,
  getErrorMessage,
  KITCHEN_STATUS_LABELS,
  resolvePaymentTypeId,
  validateCounterCustomerInput,
  validateMixedPaymentParts,
  validateWaiterCustomerInput,
} from "./salesManagementUtils";
import type { SalesManagementSelectors } from "./useSalesManagementSelectors";
import type { SalesManagementState } from "./useSalesManagementState";

export function createSalesManagementActions(
  state: SalesManagementState,
  selectors: SalesManagementSelectors,
) {
  const {
    cashSessionState,
    setActiveTab,
    setOpenCashModal,
    tableNote,
    setIsEditing,
    setEditingOrderId,
    setSelectedTable,
    setAdditionalTables,
    setIsTakeaway,
    setTableNote,
    setOrderItems,
    setReservedProductQty,
    setSelectedCategory,
    setProductSearch,
    setOrderModalOpen,
    setPendingDrinkProduct,
    setDrinkExtraNotes,
    setDrinkTempModalOpen,
    products,
    reservedProductQty,
    orderItems,
    pendingDrinkProduct,
    drinkExtraNotes,
    isEditing,
    setSavingOrder,
    editingOrderId,
    isTakeaway,
    selectedTable,
    additionalTables,
    loadData,
    setOrderToCancel,
    setCancelReason,
    setCancelUser,
    setCancelModalOpen,
    orderToCancel,
    cancelReason,
    setCancellingOrder,
    cancelUser,
    setPaymentParts,
    setWaiterPaymentParts,
    paymentTypes,
    paymentParts,
    waiterPaymentParts,
    setOrderToCharge,
    setInvoiceQuantities,
    setCounterReceiptNumber,
    setPaymentSource,
    setAmountGiven,
    goToTab,
    orderToCharge,
    voucherType,
    customerDoc,
    customerName,
    customerPhone,
    paymentMethod,
    counterYapeProofImage,
    amountGiven,
    setProcessingSale,
    setIssuedVoucher,
    setTicketModalOpen,
    setCounterYapeProofImage,
    counterSimulatingCard,
    setCounterSimulatingCard,
    setCounterCardSimStep,
    processingSale,
    setCustomerDoc,
    setCustomerName,
    setCustomerPhone,
    setWaiterPaymentOrder,
    setWaiterPaymentMethod,
    setWaiterAmountGiven,
    setTapToPayDetected,
    setSimulatingCard,
    setCardSimStep,
    setWaiterVoucherType,
    setWaiterCustomerDoc,
    setWaiterCustomerName,
    setWaiterPaymentModalOpen,
    waiterPaymentOrder,
    simulatingCard,
    processingWaiterPayment,
    waiterVoucherType,
    waiterCustomerDoc,
    waiterCustomerName,
    waiterPaymentMethod,
    waiterYapeProofImage,
    waiterAmountGiven,
    setProcessingWaiterPayment,
    setWaiterYapeProofImage,
    setYapeOperationCode,
    initialCashInput,
    setSavingCashSession,
    openNotesInput,
    openDenominations,
    setCashSessionState,
    countedCashInput,
    closeNotesInput,
    closeDenominations,
    setLastClosedAudit,
    setCloseCashModal,
    setAuditModalOpen,
    expenseAmount,
    expenseReason,
    setSavingExpense,
    setExpenseModalOpen,
    setExpenseAmount,
    setExpenseReason,
    newCustomerName,
    newCustomerType,
    newCustomerDoc,
    setSavingCustomer,
    newCustomerLastName,
    newCustomerPhone,
    setNewCustomerModalOpen,
    setNewCustomerDoc,
    setNewCustomerName,
    setNewCustomerLastName,
    setNewCustomerPhone,
    setVoucherType,
  } = state;
  const { selectedCounterItems, counterPaymentTotal, waiterPaymentTotal } = selectors;
  const openTakeTableOrder = (table: TableItem) => {
    if (!cashSessionState.isOpened) {
      toast.error(
        "La caja se encuentra cerrada. Debe aperturar el turno en Caja antes de tomar pedidos.",
      );
      setActiveTab("cashier");
      setOpenCashModal(true);
      return;
    }
    if (table.occupied) {
      if (table.activeOrder) {
        openEditOrder({
          id: table.activeOrder.id,
          tableNote: table.activeOrder.tableNotes,
          items: table.activeOrder.items,
          orderType: "Mesa",
          status: table.activeOrder.status,
          table: { id: table.id, number: table.number },
        });
        return;
      }
      toast.info(`La Mesa ${table.number} ya tiene un pedido en curso.`);
      return;
    }
    setIsEditing(false);
    setEditingOrderId(null);
    setSelectedTable(table);
    setAdditionalTables([]);
    setIsTakeaway(false);
    setTableNote("");
    setOrderItems([]);
    setReservedProductQty({});
    setSelectedCategory("todos");
    setProductSearch("");
    setOrderModalOpen(true);
  };
  const openTakeawayOrder = () => {
    if (!cashSessionState.isOpened) {
      toast.error(
        "La caja se encuentra cerrada. Debe aperturar el turno en Caja antes de tomar pedidos.",
      );
      setActiveTab("cashier");
      setOpenCashModal(true);
      return;
    }
    setIsEditing(false);
    setEditingOrderId(null);
    setSelectedTable(null);
    setAdditionalTables([]);
    setIsTakeaway(true);
    setTableNote("");
    setOrderItems([]);
    setReservedProductQty({});
    setSelectedCategory("todos");
    setProductSearch("");
    setOrderModalOpen(true);
  };
  const openEditOrder = (order: {
    id: number;
    tableNote?: string;
    notes?: string;
    items: OrderLineItem[];
    orderType: string;
    status?: string;
    table?: {
      id: number;
      number: number;
    } | null;
  }) => {
    if (order.status && !canEditOrder(order.status)) {
      toast.warning("El pedido no puede ser modificado porque ya fue cerrado o cancelado.");
      return;
    }
    setIsEditing(true);
    setEditingOrderId(order.id);
    if (order.table) {
      setSelectedTable({
        id: order.table.id,
        number: order.table.number,
        capacity: 4,
        occupied: true,
        activeOrder: null,
      });
    }
    setAdditionalTables([]);
    setIsTakeaway(order.orderType === "Llevar");
    setTableNote(order.tableNote || order.notes || "");
    setReservedProductQty(
      order.items.reduce<Record<number, number>>((acc, it) => {
        acc[it.productId] = (acc[it.productId] ?? 0) + it.quantity;
        return acc;
      }, {}),
    );
    setOrderItems(
      order.items.map((it) => ({
        productId: it.productId,
        name: it.name || it.productName || "",
        unitPrice: it.unitPrice,
        quantity: it.quantity,
        notes: it.notes || "",
        itemStatus: it.itemStatus,
      })),
    );
    setSelectedCategory("todos");
    setProductSearch("");
    setOrderModalOpen(true);
  };
  const addOrderItem = (product: MenuProduct) => {
    // Si el producto es una bebida, preguntar automáticamente la temperatura (Helada / Sin helar)
    if (isBeverage(product.name, product.description) || product.category === "bebidas") {
      setPendingDrinkProduct(product);
      setDrinkExtraNotes("");
      setDrinkTempModalOpen(true);
      return;
    }
    applyAddOrderItem(product, "");
  };
  /** Máximo de unidades que se pueden pedir de un producto según su stock (null = stock desconocido). */
  const getProductMaxQty = (productId: number): number | null => {
    const stock = products.find((d) => d.id === productId)?.stock;
    if (stock === undefined) return null;
    return stock + (reservedProductQty[productId] ?? 0);
  };
  const orderedQtyOf = (productId: number) =>
    orderItems.filter((it) => it.productId === productId).reduce((sum, it) => sum + it.quantity, 0);
  /** Avisa y devuelve false si agregar una unidad más superaría el stock disponible. */
  const canAddUnit = (productId: number, name: string): boolean => {
    const max = getProductMaxQty(productId);
    if (max !== null && orderedQtyOf(productId) >= max) {
      toast.warning(`Solo hay ${max} unidad(es) disponibles de ${name}.`);
      return false;
    }
    return true;
  };
  const applyAddOrderItem = (product: MenuProduct, tempNote: string) => {
    if (!canAddUnit(product.id, product.name)) return;
    const note = tempNote.trim();
    setOrderItems((prev) => {
      // Agrupar por plato y temperatura exacta para soportar ej. 1 Helada y 1 Sin helar
      const idx = prev.findIndex(
        (it) => it.productId === product.id && (it.notes || "").trim() === note,
      );
      if (idx >= 0) {
        return prev.map((it, i) => (i === idx ? { ...it, quantity: it.quantity + 1 } : it));
      }
      return [
        ...prev,
        {
          productId: product.id,
          name: product.name,
          unitPrice: product.price,
          quantity: 1,
          notes: note,
        },
      ];
    });
  };
  const confirmDrinkTemperature = (temp: "Helada" | "Sin helar") => {
    if (!pendingDrinkProduct) return;
    if (!canAddUnit(pendingDrinkProduct.id, pendingDrinkProduct.name)) {
      setDrinkTempModalOpen(false);
      setPendingDrinkProduct(null);
      return;
    }
    const finalNote = drinkExtraNotes.trim() ? `${temp} - ${drinkExtraNotes.trim()}` : temp;
    applyAddOrderItem(pendingDrinkProduct, finalNote);
    setDrinkTempModalOpen(false);
    setPendingDrinkProduct(null);
    setDrinkExtraNotes("");
    toast.success(`✔ ${pendingDrinkProduct.name} (${temp}) añadida a la comanda`);
  };
  const changeItemQuantity = (index: number, delta: number) => {
    const current = orderItems[index];
    if (delta > 0 && current && !canAddUnit(current.productId, current.name)) return;
    setOrderItems((prev) => {
      const nextQty = prev[index].quantity + delta;
      if (nextQty <= 0) {
        return prev.filter((_, i) => i !== index);
      }
      return prev.map((it, i) => (i === index ? { ...it, quantity: nextQty } : it));
    });
  };
  const deleteItem = (index: number) => {
    setOrderItems((prev) => prev.filter((_, i) => i !== index));
  };
  const saveOrder = async () => {
    if (!cashSessionState.isOpened && !isEditing) {
      toast.error(
        "La caja se encuentra cerrada. Debe aperturar el turno en Caja antes de registrar pedidos.",
      );
      setActiveTab("cashier");
      setOpenCashModal(true);
      return;
    }
    if (orderItems.length === 0) {
      toast.warning("Debe agregar al menos un plato a la comanda.");
      return;
    }
    try {
      setSavingOrder(true);
      if (isEditing && editingOrderId) {
        await editOrder(editingOrderId, {
          notes: tableNote,
          items: orderItems.map((it) => ({
            productId: it.productId,
            quantity: it.quantity,
            notes: it.notes,
            itemStatus: it.itemStatus,
          })),
        });
        toast.success("Comanda actualizada. Nuevos platos registrados y enviados.");
      } else {
        const created = await createOrder({
          orderType: isTakeaway ? "Llevar" : "Mesa",
          tableId: isTakeaway ? undefined : selectedTable?.id,
          additionalTables:
            !isTakeaway && additionalTables.length > 0 ? additionalTables : undefined,
          notes: tableNote,
          items: orderItems.map((it) => ({
            productId: it.productId,
            quantity: it.quantity,
            notes: it.notes,
          })),
        });
        // Este dispositivo recibirá los avisos sonoros de este pedido (listo para entregar / bebidas).
        if (created.order?.id) {
          rememberOwnOrder(window.localStorage, created.order.id);
        }
        toast.success(
          buildOrderSuccessMessage(isTakeaway, selectedTable?.number, additionalTables.length),
        );
      }
      setOrderModalOpen(false);
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al procesar el pedido."));
    } finally {
      setSavingOrder(false);
    }
  };
  const changeKitchenStatus = async (orderIdParam: number, newStatus: "Preparing" | "Served") => {
    try {
      await updateOrderStatus(orderIdParam, newStatus);
      const statusLabel = KITCHEN_STATUS_LABELS[newStatus] ?? newStatus;
      toast.success(`Pedido actualizado a estado: ${statusLabel}`);
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "No se pudo actualizar el estado."));
    }
  };
  // Cancelación de comanda con auditoría y liberación de mesas
  const openCancelModal = (order: OrderSummary) => {
    if (order.status === "Closed") {
      toast.warning("No se puede cancelar un pedido que ya fue cobrado y cerrado.");
      return;
    }
    setOrderToCancel(order);
    setCancelReason("");
    setCancelUser("Mozo Salón");
    setCancelModalOpen(true);
  };
  const executeCancellation = async () => {
    if (!orderToCancel) return;
    if (!cancelReason.trim()) {
      toast.warning("Debe indicar el motivo de la cancelación.");
      return;
    }
    try {
      setCancellingOrder(true);
      const res = await cancelOrder(
        orderToCancel.id,
        cancelReason.trim(),
        cancelUser.trim() || "Mozo Salón",
      );
      toast.success(
        res.message || "Pedido cancelado, mesa(s) liberada(s) y stock devuelto exitosamente.",
      );
      setCancelModalOpen(false);
      setOrderToCancel(null);
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al cancelar la comanda."));
    } finally {
      setCancellingOrder(false);
    }
  };
  // ---------------------------------------------------------------------------
  // FUNCIONES AUXILIARES PARA PAGAR EN PARTES (DINÁMICO)
  // ---------------------------------------------------------------------------
  const addPaymentPart = (destination: "caja" | "mozo") => {
    const fnSet = destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    fnSet((prev) => {
      const usedIds = new Set(prev.map((p) => p.paymentTypeId));
      const availableId =
        paymentTypes.find((t) => !usedIds.has(t.id))?.id || paymentTypes[0]?.id || 1;
      return [
        ...prev,
        {
          id: `p-${Date.now()}-${Math.random().toString(36).substring(2, 6)}`,
          paymentTypeId: availableId,
          amount: "",
        },
      ];
    });
  };
  const removePaymentPart = (id: string, destination: "caja" | "mozo") => {
    const fnSet = destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    fnSet((prev) => {
      if (prev.length <= 2) {
        toast.warning("Debe mantener al menos 2 partes para dividir el pago.");
        return prev;
      }
      return prev.filter((p) => p.id !== id);
    });
  };
  const updatePaymentPart = (
    id: string,
    field: "paymentTypeId" | "monto" | "cashGiven",
    value: string | number,
    destination: "caja" | "mozo",
  ) => {
    const fnSet = destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    fnSet((prev) =>
      prev.map((part) => {
        if (part.id !== id) return part;
        switch (field) {
          case "paymentTypeId":
            return { ...part, paymentTypeId: Number(value) };
          case "monto":
            return { ...part, amount: String(value) };
          case "cashGiven":
            return { ...part, cashGiven: String(value) };
        }
      }),
    );
  };
  const autofillRemaining = (
    partId: string,
    accountTotal: number,
    destination: "caja" | "mozo",
  ) => {
    const currentParts = destination === "caja" ? paymentParts : waiterPaymentParts;
    const fnSet = destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    const othersSum = currentParts
      .filter((p) => p.id !== partId)
      .reduce((sum, p) => sum + (Number(p.amount) || 0), 0);
    const remaining = Math.max(0, Math.round((accountTotal - othersSum) * 100) / 100);
    const remainingText = remaining > 0 ? String(remaining) : "";
    fnSet((prev) => prev.map((p) => (p.id === partId ? { ...p, amount: remainingText } : p)));
  };
  // ---------------------------------------------------------------------------
  // ACCIONES COBRO EN VENTANILLA / CAJA
  // ---------------------------------------------------------------------------
  const selectCounterOrder = (order: OrderSummary, origin: string) => {
    setOrderToCharge(order);
    setInvoiceQuantities(
      Object.fromEntries(
        order.items.flatMap((item) => {
          if (item.id === undefined) return [];
          const remaining = item.remainingQuantity ?? item.quantity;
          return remaining > 0 ? [[item.id, remaining]] : [];
        }),
      ),
    );
    setCounterReceiptNumber(1);
    setPaymentSource(origin);
    setAmountGiven("");
  };
  const goToCounterPayment = (order: OrderSummary, origin: string) => {
    selectCounterOrder(order, origin);
    const idEf = paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))?.id ?? 1;
    const idYap = paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ?? 2;
    setPaymentParts([
      { id: "p-1", paymentTypeId: idEf, amount: "" },
      { id: "p-2", paymentTypeId: idYap, amount: "" },
    ]);
    goToTab("cashier");
  };
  /** Validaciones previas al cobro en caja; avisa al usuario y devuelve `false` si no puede cobrar. */
  const canChargeAtCounter = (): boolean => {
    if (!orderToCharge) {
      toast.warning("Selecciona una comanda a cobrar.");
      return false;
    }
    if (!cashSessionState.isOpened) {
      toast.error("La caja se encuentra cerrada. Debe aperturar el turno antes de cobrar.");
      setOpenCashModal(true);
      return false;
    }
    if (selectedCounterItems.length === 0) {
      toast.error("Selecciona al menos una unidad para este comprobante.");
      return false;
    }
    const docError = validateCounterCustomerInput(voucherType, customerDoc);
    if (docError) {
      toast.error(docError);
      return false;
    }
    return true;
  };
  const executeCounterPayment = async () => {
    if (!orderToCharge || !canChargeAtCounter()) return;
    const isFactura = voucherType === "Factura";
    const salePayload: Parameters<typeof registerSale>[0] = {
      orderId: orderToCharge.id,
      orderItems: selectedCounterItems.flatMap((item) =>
        item.id === undefined ? [] : [{ orderItemId: item.id, quantity: item.quantity }],
      ),
      cashSessionId: cashSessionState.activeSession?.id,
      voucherType,
      customer: {
        documentNumber: customerDoc.trim() || (isFactura ? undefined : "00000000"),
        firstName: customerName.trim() || (isFactura ? "EMPRESA S.A.C." : "CLIENTES VARIOS"),
        personType: isFactura ? "Legal" : "Natural",
        phone: customerPhone.trim() || undefined,
      },
    };
    if (paymentMethod === "mixto") {
      const mixed = validateMixedPaymentParts(paymentParts, counterPaymentTotal);
      if (!mixed.ok) {
        toast.error(mixed.error);
        return;
      }
      salePayload.payments = mixed.payments;
      salePayload.amountReceived = counterPaymentTotal;
      if (counterYapeProofImage) {
        salePayload.yapeProofImage = counterYapeProofImage;
      }
    } else {
      const paymentTypeId = resolvePaymentTypeId(paymentTypes, paymentMethod);
      if (paymentMethod === "efectivo" && amountGiven) {
        const changeValidation = calculateChangeAmount(counterPaymentTotal, Number(amountGiven));
        if (!changeValidation.isValid) {
          toast.error(changeValidation.error || "Monto en efectivo insuficiente.");
          return;
        }
      }
      salePayload.paymentTypeId = paymentTypeId;
      salePayload.amountReceived =
        paymentMethod === "efectivo" && amountGiven ? Number(amountGiven) : counterPaymentTotal;
      if (paymentMethod === "yape" && counterYapeProofImage) {
        salePayload.yapeProofImage = counterYapeProofImage;
      }
      salePayload.gateway = buildPaymentGateway(paymentMethod);
    }
    try {
      setProcessingSale(true);
      const res = await registerSale(salePayload);
      toast.success(res.message);
      if (salePayload.yapeProofImage && !res.invoice.hasYapeProof) {
        toast.warning("La venta se registró, pero no se pudo guardar la foto de Yape.");
      }
      setIssuedVoucher(res.invoice);
      setTicketModalOpen(true);
      if (res.remainingItems.length > 0) {
        const remainingItems: OrderLineItem[] = res.remainingItems.map((item) => ({
          ...item,
          billedQuantity: 0,
          remainingQuantity: item.quantity,
        }));
        const remainingTotal = remainingItems.reduce((sum, item) => sum + item.subtotal, 0);
        setOrderToCharge((current) =>
          current ? { ...current, items: remainingItems, total: remainingTotal } : current,
        );
        setInvoiceQuantities(
          Object.fromEntries(
            remainingItems.flatMap((item) =>
              item.id === undefined ? [] : [[item.id, item.quantity]],
            ),
          ),
        );
        setCounterReceiptNumber(2);
        toast.info("El saldo quedó listo para emitir el segundo comprobante.");
      } else {
        setOrderToCharge(null);
        setInvoiceQuantities({});
        setCounterReceiptNumber(1);
        setPaymentSource("");
      }
      setAmountGiven("");
      setCounterYapeProofImage("");
      const idEf = paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))?.id ?? 1;
      const idYap = paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ?? 2;
      setPaymentParts([
        { id: "p-1", paymentTypeId: idEf, amount: "" },
        { id: "p-2", paymentTypeId: idYap, amount: "" },
      ]);
      setCustomerDoc("");
      setCustomerName("");
      setCustomerPhone("");
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al procesar el cobro en ventanilla."));
    } finally {
      setProcessingSale(false);
    }
  };
  /**
   * Simula la lectura de la tarjeta en caja (igual que el cobro del mozo) y luego emite el
   * comprobante. Se mantiene hasta que el lector NFC / POS real esté en producción.
   */
  const handleSimulateCounterCardPayment = async () => {
    if (counterSimulatingCard || processingSale || !canChargeAtCounter()) return;
    setCounterSimulatingCard(true);
    setCounterCardSimStep("reading");
    try {
      await new Promise((resolve) => setTimeout(resolve, 1200));
      setCounterCardSimStep("approved");
      toast.success("¡Tarjeta procesada y aprobada por el procesador!");
      await new Promise((resolve) => setTimeout(resolve, 600));
      await executeCounterPayment();
    } finally {
      setCounterSimulatingCard(false);
      setCounterCardSimStep("idle");
    }
  };
  // ---------------------------------------------------------------------------
  // ACCIONES COBRO MÓVIL / MOZO (CELULAR / TAP TO PAY / YAPE / EFECTIVO / PARTES)
  // ---------------------------------------------------------------------------
  const openWaiterPayment = (order: OrderSummary) => {
    setWaiterPaymentOrder({ ...order, total: Math.round(order.total * 100) / 100 });
    setWaiterPaymentMethod("pos");
    setWaiterAmountGiven("");
    setTapToPayDetected(false);
    setSimulatingCard(false);
    setCardSimStep("idle");
    setWaiterVoucherType("Boleta");
    setWaiterCustomerDoc("");
    setWaiterCustomerName("");
    const idEf = paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))?.id ?? 1;
    const idYap = paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ?? 2;
    setWaiterPaymentParts([
      { id: "pm-1", paymentTypeId: idEf, amount: "" },
      { id: "pm-2", paymentTypeId: idYap, amount: "" },
    ]);
    setWaiterPaymentModalOpen(true);
  };
  const handleSimulateCardPayment = async () => {
    if (!waiterPaymentOrder || simulatingCard || processingWaiterPayment) return;
    setSimulatingCard(true);
    setCardSimStep("reading");
    // Simulación del proceso de lectura chip/tarjeta
    await new Promise((resolve) => setTimeout(resolve, 1200));
    setCardSimStep("approved");
    toast.success("¡Tarjeta procesada y aprobada por el procesador!");
    await new Promise((resolve) => setTimeout(resolve, 600));
    try {
      await executeWaiterPayment();
    } finally {
      setSimulatingCard(false);
      setCardSimStep("idle");
    }
  };
  const executeWaiterPayment = async () => {
    if (!waiterPaymentOrder) return;
    const waiterDocError = validateWaiterCustomerInput(
      waiterVoucherType,
      waiterCustomerDoc,
      waiterCustomerName,
    );
    if (waiterDocError) {
      toast.error(waiterDocError);
      return;
    }
    const isWaiterFactura = waiterVoucherType === "Factura";
    const waiterCustomerData = {
      documentNumber: waiterCustomerDoc.trim() || (isWaiterFactura ? "20000000001" : "00000000"),
      firstName:
        waiterCustomerName.trim() || (isWaiterFactura ? "EMPRESA S.A.C." : "CLIENTES VARIOS"),
      personType: (isWaiterFactura ? "Legal" : "Natural") as "Legal" | "Natural",
    };
    let waiterSalePayload: Parameters<typeof registerSale>[0];
    if (waiterPaymentMethod === "mixto") {
      const mixed = validateMixedPaymentParts(waiterPaymentParts, waiterPaymentTotal);
      if (!mixed.ok) {
        toast.error(mixed.error);
        return;
      }
      waiterSalePayload = {
        orderId: waiterPaymentOrder.id,
        cashSessionId: cashSessionState.activeSession?.id,
        voucherType: waiterVoucherType,
        customer: waiterCustomerData,
        payments: mixed.payments,
        amountReceived: waiterPaymentTotal,
        yapeProofImage: waiterYapeProofImage || undefined,
      };
    } else {
      const paymentTypeId = resolvePaymentTypeId(paymentTypes, waiterPaymentMethod);
      if (waiterPaymentMethod === "efectivo" && waiterAmountGiven) {
        const changeValidation = calculateChangeAmount(
          waiterPaymentTotal,
          Number(waiterAmountGiven),
        );
        if (!changeValidation.isValid) {
          toast.error(changeValidation.error || "Monto recibido insuficiente.");
          return;
        }
      }
      waiterSalePayload = {
        orderId: waiterPaymentOrder.id,
        cashSessionId: cashSessionState.activeSession?.id,
        paymentTypeId,
        voucherType: waiterVoucherType,
        customer: waiterCustomerData,
        amountReceived:
          waiterPaymentMethod === "efectivo" && waiterAmountGiven
            ? Number(waiterAmountGiven)
            : waiterPaymentTotal,
        yapeProofImage:
          waiterPaymentMethod === "yape" && waiterYapeProofImage ? waiterYapeProofImage : undefined,
        gateway: buildPaymentGateway(waiterPaymentMethod),
      };
    }
    try {
      setProcessingWaiterPayment(true);
      const res = await registerSale(waiterSalePayload);
      toast.success(`¡Cobro realizado por el Mozo! Mesa liberada con éxito.`);
      if (waiterSalePayload.yapeProofImage && !res.invoice.hasYapeProof) {
        toast.warning("La venta se registró, pero no se pudo guardar la foto de Yape.");
      }
      setIssuedVoucher(res.invoice);
      setWaiterPaymentModalOpen(false);
      setWaiterYapeProofImage("");
      setYapeOperationCode("");
      setTicketModalOpen(true);
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al procesar el cobro móvil."));
    } finally {
      setProcessingWaiterPayment(false);
    }
  };
  // ---------------------------------------------------------------------------
  // ACCIONES APERTURA Y CIERRE DE CAJA
  // ---------------------------------------------------------------------------
  const handleOpenCashSession = async () => {
    const initAmt = Number.parseFloat(initialCashInput);
    if (Number.isNaN(initAmt) || initAmt < 0) {
      toast.error("Ingrese un monto inicial válido mayor o igual a 0.");
      return;
    }
    try {
      setSavingCashSession(true);
      const res = await openCashSession({
        initialAmount: initAmt,
        notesOpening: openNotesInput.trim(),
        denominations: openDenominations,
      });
      toast.success(res.message);
      setOpenCashModal(false);
      const updatedStatus = await getCashSessionStatus();
      setCashSessionState(updatedStatus);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al abrir la caja."));
    } finally {
      setSavingCashSession(false);
    }
  };
  const handleCloseCashSession = async () => {
    if (!cashSessionState.activeSession) return;
    const counted = Number.parseFloat(countedCashInput);
    if (Number.isNaN(counted) || counted < 0) {
      toast.error("Ingrese un monto contado válido.");
      return;
    }
    try {
      setSavingCashSession(true);
      const res = await closeCashSession(cashSessionState.activeSession.id, {
        countedAmount: counted,
        notesClosing: closeNotesInput.trim(),
        denominations: closeDenominations,
      });
      toast.success(res.message);
      setLastClosedAudit(res.audit);
      setCloseCashModal(false);
      setAuditModalOpen(true);
      const updatedStatus = await getCashSessionStatus();
      setCashSessionState(updatedStatus);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al cerrar la caja."));
    } finally {
      setSavingCashSession(false);
    }
  };
  const handleRegisterExpense = async () => {
    if (!cashSessionState.activeSession) {
      toast.error("No hay una sesión de caja activa.");
      return;
    }
    const amt = Number.parseFloat(expenseAmount);
    if (Number.isNaN(amt) || amt <= 0) {
      toast.error("Ingrese un monto válido mayor a S/ 0.00.");
      return;
    }
    if (!expenseReason.trim() || expenseReason.trim().length < 3) {
      toast.error("Indique el motivo o justificación de la salida de dinero.");
      return;
    }
    try {
      setSavingExpense(true);
      const res = await registerCashMovement({
        sessionId: cashSessionState.activeSession.id,
        type: "EXPENSE",
        amount: amt,
        reason: expenseReason.trim(),
      });
      toast.success(res.message);
      setExpenseModalOpen(false);
      setExpenseAmount("");
      setExpenseReason("");
      const updatedStatus = await getCashSessionStatus();
      setCashSessionState(updatedStatus);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al registrar la salida de dinero."));
    } finally {
      setSavingExpense(false);
    }
  };
  // ---------------------------------------------------------------------------
  // ACCIONES CLIENTE
  // ---------------------------------------------------------------------------
  const registerNewCustomer = async () => {
    if (!newCustomerName.trim()) {
      toast.warning("El nombre o razón social es obligatorio.");
      return;
    }
    const val = validateCustomerDocument(newCustomerType, newCustomerDoc.trim());
    if (!val.isValid) {
      toast.error(val.error || "Documento inválido.");
      return;
    }
    try {
      setSavingCustomer(true);
      const res = await createCustomer({
        personType: newCustomerType,
        documentNumber: newCustomerDoc.trim() || undefined,
        firstName: newCustomerName.trim(),
        lastName: newCustomerType === "Natural" ? newCustomerLastName.trim() : undefined,
        phone: newCustomerPhone.trim() || undefined,
      });
      toast.success(res.message);
      setNewCustomerModalOpen(false);
      setNewCustomerDoc("");
      setNewCustomerName("");
      setNewCustomerLastName("");
      setNewCustomerPhone("");
      await loadData();
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "No se pudo registrar el cliente."));
    } finally {
      setSavingCustomer(false);
    }
  };
  const selectCustomerForSale = (cli: CustomerItem) => {
    setCustomerDoc(cli.documentNumber);
    setCustomerName(cli.fullName);
    setCustomerPhone(cli.phone);
    setVoucherType(cli.personType === "Legal" ? "Factura" : "Boleta");
    goToTab("cashier");
    toast.info(`Cliente ${cli.fullName} seleccionado para facturación.`);
  };
  return {
    openTakeTableOrder,
    openTakeawayOrder,
    openEditOrder,
    addOrderItem,
    getProductMaxQty,
    orderedQtyOf,
    canAddUnit,
    applyAddOrderItem,
    confirmDrinkTemperature,
    changeItemQuantity,
    deleteItem,
    saveOrder,
    changeKitchenStatus,
    openCancelModal,
    executeCancellation,
    addPaymentPart,
    removePaymentPart,
    updatePaymentPart,
    autofillRemaining,
    selectCounterOrder,
    goToCounterPayment,
    executeCounterPayment,
    handleSimulateCounterCardPayment,
    openWaiterPayment,
    handleSimulateCardPayment,
    executeWaiterPayment,
    handleOpenCashSession,
    handleCloseCashSession,
    handleRegisterExpense,
    registerNewCustomer,
    selectCustomerForSale,
  };
}

export type SalesManagementActions = ReturnType<typeof createSalesManagementActions>;
