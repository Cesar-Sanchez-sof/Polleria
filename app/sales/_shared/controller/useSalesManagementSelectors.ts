"use client";

import { useMemo } from "react";

import { toast } from "sonner";

import { normalizeFilterText } from "@/components/shared/AdvancedFilterBar";

import {
  type OrderLineItem,
  type OrderSummary,
  type TableItem,
  updateOrderStatus,
} from "@/lib/services/sales/tables.service";

import { isOrderDelivered } from "@/lib/utils/order-delivery";
import { calculateChangeAmount, calculateTotals } from "@/lib/utils/sales-helpers";

import { generateDynamicYapeQR } from "@/lib/utils/yape-qr";

import type { SalesManagementState } from "./useSalesManagementState";

export function useSalesManagementSelectors(state: SalesManagementState) {
  const {
    tableFilter,
    tables,
    products,
    selectedCategory,
    productSearch,
    orderItems,
    orderToCharge,
    invoiceQuantities,
    amountGiven,
    waiterPaymentOrder,
    waiterAmountGiven,
    restaurantConfig,
    takeoutOrders,
    counterSearch,
    counterTypeFilter,
    deliveredOrderIds,
    readyStatusMode,
    readyFilter,
    readySearch,
    loadData,
    customerSearch,
    customers,
    customerDocumentFilter,
    customerTypeFilter,
    customerContactFilter,
  } = state;
  const filteredTables = useMemo(() => {
    if (tableFilter === "disponibles") return tables.filter((m) => !m.occupied);
    if (tableFilter === "ocupadas") return tables.filter((m) => m.occupied);
    return tables;
  }, [tables, tableFilter]);
  const filteredProducts = useMemo(() => {
    return products.filter((p) => {
      const matchCat = selectedCategory === "todos" || p.category === selectedCategory;
      const matchText =
        !productSearch.trim() ||
        p.name.toLowerCase().includes(productSearch.toLowerCase()) ||
        p.description.toLowerCase().includes(productSearch.toLowerCase());
      return matchCat && matchText;
    });
  }, [products, selectedCategory, productSearch]);
  const orderTotal = useMemo(() => {
    return orderItems.reduce((sum, it) => sum + it.unitPrice * it.quantity, 0);
  }, [orderItems]);
  // Cálculos para cobro en Ventanilla
  const selectedCounterItems = useMemo(
    () =>
      (orderToCharge?.items ?? []).flatMap((item) => {
        const quantity = item.id === undefined ? 0 : (invoiceQuantities[item.id] ?? 0);
        return quantity > 0 ? [{ ...item, quantity }] : [];
      }),
    [orderToCharge, invoiceQuantities],
  );
  const counterPaymentTotal = selectedCounterItems.reduce(
    (total, item) => total + item.unitPrice * item.quantity,
    0,
  );
  const counterBreakdown = useMemo(() => {
    return calculateTotals(
      selectedCounterItems.map((item) => ({
        quantity: item.quantity,
        unitPrice: item.unitPrice,
      })),
    );
  }, [selectedCounterItems]);
  const counterChangeDue = useMemo(() => {
    const given = Number(amountGiven);
    if (!given || given < counterPaymentTotal) return 0;
    return Math.round((given - counterPaymentTotal) * 100) / 100;
  }, [amountGiven, counterPaymentTotal]);
  // Cálculos para cobro móvil del Mozo
  const waiterPaymentTotal = waiterPaymentOrder
    ? Math.round(waiterPaymentOrder.total * 100) / 100
    : 0;
  const waiterChangeDue = useMemo(() => {
    const given = Number(waiterAmountGiven);
    if (!given) return 0;
    return calculateChangeAmount(waiterPaymentTotal, given).changeGiven;
  }, [waiterAmountGiven, waiterPaymentTotal]);
  // Códigos QR Oficiales / Estándar Yape
  const counterYapeQr = useMemo(() => {
    if (!orderToCharge || counterPaymentTotal <= 0) return null;
    const phone = restaurantConfig?.yapePhone || restaurantConfig?.phone || "954316272";
    const name = restaurantConfig?.yapeName || restaurantConfig?.commercialName || "Polleria";
    return generateDynamicYapeQR({
      phone,
      amount: counterPaymentTotal,
      merchantName: name,
      orderCode: orderToCharge.code,
      customQrImageUrl: restaurantConfig?.yapeQrImageUrl,
    });
  }, [orderToCharge, counterPaymentTotal, restaurantConfig]);
  const waiterYapeQr = useMemo(() => {
    if (!waiterPaymentOrder || waiterPaymentTotal <= 0) return null;
    const phone = restaurantConfig?.yapePhone || restaurantConfig?.phone || "954316272";
    const name = restaurantConfig?.yapeName || restaurantConfig?.commercialName || "Polleria";
    return generateDynamicYapeQR({
      phone,
      amount: waiterPaymentTotal,
      merchantName: name,
      orderCode: waiterPaymentOrder.code,
      customQrImageUrl: restaurantConfig?.yapeQrImageUrl,
    });
  }, [waiterPaymentOrder, waiterPaymentTotal, restaurantConfig]);
  // Listado de cobros no cobrados (comandas activas de mesas ocupadas + comandas activas para llevar)
  const uncollectedPayments = useMemo(() => {
    const pending: Array<{
      orderId: number;
      code: string;
      type: "Mesa" | "Llevar";
      identifier: string;
      orderedAt: string;
      kitchenStatus: string;
      items: OrderLineItem[];
      total: number;
      editable: boolean;
      tableObj?: TableItem;
      orderObj: OrderSummary;
    }> = [];
    // Mesas ocupadas
    for (const m of tables) {
      if (m.occupied && m.activeOrder) {
        const orderObj: OrderSummary = {
          id: m.activeOrder.id,
          orderTableId: m.activeOrder.orderTableId,
          code: m.activeOrder.code,
          orderType: "Mesa",
          orderedAt: m.activeOrder.orderedAt,
          status: m.activeOrder.status,
          table: { id: m.id, number: m.number },
          notes: m.activeOrder.tableNotes,
          items: m.activeOrder.items,
          total: m.activeOrder.remainingTotal,
          remainingTotal: m.activeOrder.remainingTotal,
          editable: m.activeOrder.editable,
        };
        pending.push({
          orderId: m.activeOrder.id,
          code: m.activeOrder.code,
          type: "Mesa",
          identifier: `Mesa ${m.number}`,
          orderedAt: m.activeOrder.orderedAt,
          kitchenStatus: m.activeOrder.status,
          items: m.activeOrder.items,
          total: m.activeOrder.remainingTotal,
          editable: m.activeOrder.editable,
          tableObj: m,
          orderObj: orderObj,
        });
      }
    }
    // Pedidos para llevar que aún no se cobraron
    for (const p of takeoutOrders) {
      if (p.status !== "Closed" && p.status !== "Cancelled") {
        pending.push({
          orderId: p.id,
          code: p.code,
          type: "Llevar",
          identifier: `Para Llevar (${p.code})`,
          orderedAt: p.orderedAt,
          kitchenStatus: p.status,
          items: p.items,
          total: p.remainingTotal ?? p.total,
          editable: p.editable,
          orderObj: { ...p, total: p.remainingTotal ?? p.total },
        });
      }
    }
    return pending;
  }, [tables, takeoutOrders]);
  const filteredCounterPayments = useMemo(() => {
    const q = normalizeFilterText(counterSearch.trim());
    return uncollectedPayments.filter((payment) => {
      const matchesType = counterTypeFilter === "todos" || payment.type === counterTypeFilter;
      const matchesSearch =
        !q ||
        [
          payment.identifier,
          payment.code,
          payment.kitchenStatus,
          ...payment.items.map((item) => item.name || item.productName || ""),
        ].some((value) => normalizeFilterText(value).includes(q));
      return matchesType && matchesSearch;
    });
  }, [uncollectedPayments, counterSearch, counterTypeFilter]);
  const readyOrdersForDelivery = useMemo(() => {
    const list: Array<{
      orderId: number;
      code: string;
      type: "Mesa" | "Llevar";
      identifier: string;
      customerOrInfo: string;
      tableNumber?: number;
      orderedAt: string;
      kitchenStatus: string;
      items: OrderLineItem[];
      total: number;
      notes: string;
      orderObj: OrderSummary;
      isDelivered: boolean;
    }> = [];
    // 1. Comandas de Mesas en Salón
    for (const m of tables) {
      if (m.occupied && m.activeOrder) {
        const orderObj: OrderSummary = {
          id: m.activeOrder.id,
          orderTableId: m.activeOrder.orderTableId,
          code: m.activeOrder.code,
          orderType: "Mesa",
          orderedAt: m.activeOrder.orderedAt,
          status: m.activeOrder.status,
          table: { id: m.id, number: m.number },
          notes: m.activeOrder.tableNotes,
          items: m.activeOrder.items,
          total: m.activeOrder.remainingTotal,
          remainingTotal: m.activeOrder.remainingTotal,
          editable: m.activeOrder.editable,
        };
        const isDelivered = isOrderDelivered(m.activeOrder, deliveredOrderIds);
        list.push({
          orderId: m.activeOrder.id,
          code: m.activeOrder.code,
          type: "Mesa",
          identifier: `Mesa #${m.number}`,
          customerOrInfo: m.activeOrder.tableNotes
            ? m.activeOrder.tableNotes
            : `Mesa en Salón (${m.capacity} comensales)`,
          tableNumber: m.number,
          orderedAt: m.activeOrder.orderedAt,
          kitchenStatus: m.activeOrder.status,
          items: m.activeOrder.items,
          total: m.activeOrder.total,
          notes: m.activeOrder.tableNotes,
          orderObj: {
            ...orderObj,
            total: m.activeOrder.remainingTotal,
            remainingTotal: m.activeOrder.remainingTotal,
          },
          isDelivered,
        });
      }
    }
    // 2. Comandas Para Llevar en Ventanilla
    for (const p of takeoutOrders) {
      if (p.status !== "Closed" && p.status !== "Cancelled") {
        let clientName = p.notes || "Cliente en mostrador";
        if (clientName.toLowerCase().startsWith("cliente:")) {
          clientName = clientName.substring(8).trim();
        }
        const isDelivered = isOrderDelivered(p, deliveredOrderIds);
        list.push({
          orderId: p.id,
          code: p.code,
          type: "Llevar",
          identifier: `Para Llevar — ${p.code}`,
          customerOrInfo: clientName,
          orderedAt: p.orderedAt,
          kitchenStatus: p.status,
          items: p.items,
          total: p.total,
          notes: p.notes,
          orderObj: { ...p, total: p.remainingTotal ?? p.total },
          isDelivered,
        });
      }
    }
    // Ordenar: los "Ready" (listos para servir) y no entregados van primero
    return list.sort((a, b) => {
      const aReady = a.kitchenStatus === "Ready" && !a.isDelivered;
      const bReady = b.kitchenStatus === "Ready" && !b.isDelivered;
      if (aReady && !bReady) return -1;
      if (!aReady && bReady) return 1;
      return new Date(a.orderedAt).getTime() - new Date(b.orderedAt).getTime();
    });
  }, [tables, takeoutOrders, deliveredOrderIds]);
  const onlyReadyCount = useMemo(() => {
    return readyOrdersForDelivery.filter((o) => o.kitchenStatus === "Ready" && !o.isDelivered)
      .length;
  }, [readyOrdersForDelivery]);
  const displayedDeliveryOrders = useMemo(() => {
    return readyOrdersForDelivery.filter((order) => {
      // Filtro de estado de entrega
      if (readyStatusMode === "solo-listos") {
        if (order.kitchenStatus !== "Ready" || order.isDelivered) {
          return false;
        }
      }
      // Filtro de origen
      if (readyFilter === "mesas" && order.type !== "Mesa") return false;
      if (readyFilter === "llevar" && order.type !== "Llevar") return false;
      // Búsqueda textual
      if (readySearch.trim()) {
        const q = readySearch.toLowerCase();
        const matchCode = order.code.toLowerCase().includes(q);
        const matchIdent = order.identifier.toLowerCase().includes(q);
        const matchClient = order.customerOrInfo.toLowerCase().includes(q);
        const matchItems = order.items.some((i) =>
          (i.name || i.productName || "").toLowerCase().includes(q),
        );
        if (!matchCode && !matchIdent && !matchClient && !matchItems) {
          return false;
        }
      }
      return true;
    });
  }, [readyOrdersForDelivery, readyStatusMode, readyFilter, readySearch]);
  // El mozo marca "Servido" al entregar en mesa (o lo devuelve a "Listo para servir").
  const toggleDelivered = async (orderId: number, identifier: string, delivered: boolean) => {
    try {
      await updateOrderStatus(orderId, delivered ? "Ready" : "Served");
      if (delivered) toast.info(`Comanda ${identifier} marcada como pendiente de entrega.`);
      else toast.success(`¡Comanda ${identifier} entregada con éxito!`);
      await loadData();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "No se pudo actualizar el estado.");
    }
  };
  const totalReceivable = useMemo(() => {
    return uncollectedPayments.reduce((sum, c) => sum + c.total, 0);
  }, [uncollectedPayments]);
  // Clientes filtrados por búsqueda
  const filteredCustomers = useMemo(() => {
    const q = normalizeFilterText(customerSearch.trim());
    return customers.filter((c) => {
      const matchesSearch =
        !q ||
        [c.documentNumber, c.firstName, c.lastName, c.fullName, c.phone].some((value) =>
          normalizeFilterText(value).includes(q),
        );
      const matchesDocument =
        customerDocumentFilter === "todos" ||
        (customerDocumentFilter === "dni" && c.documentNumber.length === 8) ||
        (customerDocumentFilter === "ruc" && c.documentNumber.length === 11);
      const matchesType = customerTypeFilter === "todos" || c.personType === customerTypeFilter;
      const matchesContact =
        customerContactFilter === "todos" ||
        (customerContactFilter === "con-telefono" && Boolean(c.phone?.trim())) ||
        (customerContactFilter === "sin-telefono" && !c.phone?.trim());
      return matchesSearch && matchesDocument && matchesType && matchesContact;
    });
  }, [
    customers,
    customerSearch,
    customerDocumentFilter,
    customerTypeFilter,
    customerContactFilter,
  ]);
  // ---------------------------------------------------------------------------
  // ACCIONES COMANDA
  // ---------------------------------------------------------------------------
  return {
    filteredTables,
    filteredProducts,
    orderTotal,
    selectedCounterItems,
    counterPaymentTotal,
    counterBreakdown,
    counterChangeDue,
    waiterPaymentTotal,
    waiterChangeDue,
    counterYapeQr,
    waiterYapeQr,
    uncollectedPayments,
    filteredCounterPayments,
    readyOrdersForDelivery,
    onlyReadyCount,
    displayedDeliveryOrders,
    toggleDelivered,
    totalReceivable,
    filteredCustomers,
  };
}

export type SalesManagementSelectors = ReturnType<typeof useSalesManagementSelectors>;
