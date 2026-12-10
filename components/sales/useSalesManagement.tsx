"use client";

import { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { type SegmentedTabItem } from "@/components/shared/SegmentedTabs";
import { normalizeFilterText } from "@/components/shared/AdvancedFilterBar";

import { type DataTableColumn } from "@/components/shared/DataTable";
import { RowActions } from "@/components/shared/RowActions";

import { Tag } from "@/components/shared/TagCell";

import {
  Users,
  BellRing,
  Receipt,
  Printer,
  User,
  Building,
  LayoutGrid,
  CircleDollarSign,
  AlertCircle,
  FileText,
  GlassWater,
} from "lucide-react";
import { toast } from "sonner";
import {
  listTables,
  listProducts,
  listOrders,
  listPaymentMethods as listPaymentTypes,
  createOrder,
  editOrder,
  updateOrderStatus,
  cancelOrder,
  registerSale,
  listCustomers,
  createCustomer,
  listDailySales,
  formatCurrency,
  type TableItem,
  type MenuProduct,
  type OrderSummary,
  type TablesSummary,
  type OrderLineItem,
  type PaymentMethodItem,
  type IssuedVoucher,
  type CustomerItem,
  type DailySalesSummary,
} from "@/lib/services/sales/tables.service";
import {
  calculateTotals,
  calculateChangeAmount,
  validateCustomerDocument,
  canEditOrder,
} from "@/lib/utils/sales-helpers";
import { isBeverage } from "@/lib/utils/product-category";
import { playAlertSound } from "@/lib/utils/alert-sound";
import {
  findDrinkReminders,
  isOwnOrder,
  rememberOwnOrder,
  type ReminderOrder,
} from "@/lib/utils/waiter-alerts";

import {
  getCashSessionStatus,
  openCashSession,
  closeCashSession,
  registerCashMovement,
  type CashRegisterStatus,
  type CloseCashAudit,
  type CashDenominations,
  INITIAL_DENOMINATIONS,
} from "@/lib/services/sales/cash-register.service";

import { useRealtimeEvents } from "@/hooks/useRealtimeEvents";
import { generateDynamicYapeQR } from "@/lib/utils/yape-qr";

type TabType =
  | "tables"
  | "drinks"
  | "kitchen"
  | "payments"
  | "cashier"
  | "customers"
  | "invoices";

const SALES_TABS = new Set<TabType>([
  "tables",
  "drinks",
  "kitchen",
  "payments",
  "cashier",
  "customers",
  "invoices",
]);

const KITCHEN_STATUS_LABELS: Record<string, string> = {
  Preparing: "Preparando",
  Served: "Servido",
};

const GATEWAY_PROVIDERS: Record<string, string> = {
  yape: "yape_directo",
  pos: "pos_fisico",
};

const GATEWAY_MODES: Record<string, string> = {
  pos: "tap_to_pay",
  yape: "qr",
};

function buildPaymentGateway(method: string) {
  return {
    provider: GATEWAY_PROVIDERS[method] ?? "efectivo",
    mode: GATEWAY_MODES[method] ?? "manual",
  };
}

function resolvePaymentTypeId(
  paymentTypes: Array<{ id: number; name: string }>,
  method: string,
): number {
  const found = paymentTypes.find((t) => {
    const n = t.name.toLowerCase();
    if (method === "efectivo") return n.includes("efectivo");
    if (method === "yape") return n.includes("yape");
    if (method === "pos") return n.includes("pos") || n.includes("tarjeta");
    return false;
  });
  return found?.id || (paymentTypes[0]?.id ?? 1);
}

function validateMixedPaymentParts(
  parts: Array<{ paymentTypeId: number; amount: string }>,
  expectedTotal: number,
):
  | { ok: true; payments: Array<{ paymentTypeId: number; amount: number }> }
  | { ok: false; error: string } {
  const valid = parts
    .map((p) => ({
      paymentTypeId: p.paymentTypeId,
      amount: Math.round((Number(p.amount) || 0) * 100) / 100,
    }))
    .filter((p) => p.amount > 0);

  if (valid.length < 2) {
    return {
      ok: false,
      error:
        "Para pagar en partes debe ingresar al menos 2 formas de pago con montos mayores a S/ 0.",
    };
  }
  const sum =
    Math.round(valid.reduce((acc, p) => acc + p.amount, 0) * 100) / 100;
  if (Math.abs(sum - expectedTotal) > 0.05) {
    return {
      ok: false,
      error: `La suma de las partes (S/ ${sum.toFixed(2)}) debe coincidir con el total de la cuenta (S/ ${expectedTotal.toFixed(2)}).`,
    };
  }
  return { ok: true, payments: valid };
}

function buildOrderSuccessMessage(
  isTakeaway: boolean,
  tableNumber: number | undefined,
  additionalCount: number,
): string {
  if (isTakeaway) return "Pedido para llevar registrado con éxito.";
  if (additionalCount > 0) {
    return `Mesa ${tableNumber} ocupada con ${additionalCount} mesa(s) unida(s). Comanda enviada a cocina.`;
  }
  return `Mesa ${tableNumber} ocupada. Comanda enviada a cocina.`;
}

function validateWaiterCustomerInput(
  voucherType: "Boleta" | "Factura",
  doc: string,
  name: string,
): string | null {
  const docClean = doc.trim();
  if (voucherType === "Factura") {
    if (!/^\d{11}$/.test(docClean)) {
      return "Para emitir Factura en mesa debe ingresar un RUC válido de 11 dígitos.";
    }
    if (!name.trim()) {
      return "Debe ingresar la Razón Social del cliente para emitir Factura.";
    }
    return null;
  }
  if (docClean.length > 0 && !/^\d{8}$/.test(docClean)) {
    return "El DNI debe tener exactamente 8 dígitos numéricos (o déjelo en blanco para Clientes Varios).";
  }
  return null;
}

function validateCounterCustomerInput(
  voucherType: "Boleta" | "Factura",
  doc: string,
): string | null {
  const trimmed = doc.trim();
  if (trimmed) {
    const personType = voucherType === "Factura" ? "Legal" : "Natural";
    const docValidation = validateCustomerDocument(personType, trimmed);
    if (!docValidation.isValid) {
      return docValidation.error || "Documento de cliente no válido.";
    }
    return null;
  }
  if (voucherType === "Factura") {
    return "Para emitir Factura es obligatorio ingresar un RUC válido de 11 dígitos.";
  }
  return null;
}

function keyedVoucherItems(items: IssuedVoucher["items"]) {
  const occurrences = new Map<string, number>();
  return items.map((item) => {
    const signature = JSON.stringify([
      item.name,
      item.quantity,
      item.unitPrice,
      item.notes,
    ]);
    const occurrence = occurrences.get(signature) ?? 0;
    occurrences.set(signature, occurrence + 1);
    return { item, key: `${signature}:${occurrence}` };
  });
}

export function useSalesManagement() {
  const searchParams = useSearchParams();
  const router = useRouter();

  // Pestaña principal del módulo de ventas
  const [activeTab, setActiveTab] = useState<TabType>("tables");
  const [filtersOpen, setFiltersOpen] = useState(false);
  // Los tabs se agrupan igual que el menú: Salón (mesas, bebidas, listos, no cobrados) vs. Caja (ventanilla, clientes, facturas).
  const isSalonTab = (
    ["tables", "drinks", "kitchen", "payments"] as TabType[]
  ).includes(activeTab);

  const goToTab = useCallback(
    (tab: TabType) => {
      setActiveTab(tab);
      router.replace(`/sales?tab=${tab}`, { scroll: false });
    },
    [router],
  );

  // Sincronizar pestaña activa con parámetro de URL (?tab=...)
  useEffect(() => {
    const tabParam = searchParams.get("tab") as TabType | null;
    if (tabParam && SALES_TABS.has(tabParam)) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  // Reloj en tiempo real
  const [currentTime, setCurrentTime] = useState<string>("");
  useEffect(() => {
    const tick = () => {
      setCurrentTime(
        new Date().toLocaleTimeString("es-PE", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }),
      );
    };
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, []);

  // ---------------------------------------------------------------------------
  // DATOS GLOBALES
  // ---------------------------------------------------------------------------
  const [tables, setTables] = useState<TableItem[]>([]);
  const [summary, setSummary] = useState<TablesSummary>({
    total: 0,
    available: 0,
    occupied: 0,
  });
  const [takeoutOrders, setTakeoutOrders] = useState<OrderSummary[]>([]);
  const [allOrders, setAllOrders] = useState<OrderSummary[]>([]);
  const [products, setProducts] = useState<MenuProduct[]>([]);
  const [paymentTypes, setPaymentTypes] = useState<PaymentMethodItem[]>([]);
  const [customers, setCustomers] = useState<CustomerItem[]>([]);
  const [saleVouchers, setSaleVouchers] = useState<IssuedVoucher[]>([]);
  const [dailySummary, setDailySummary] = useState<DailySalesSummary>({
    totalCollected: 0,
    salesCount: 0,
    methodsBreakdown: { cash: 0, yape: 0, card: 0, others: 0 },
    vouchersBreakdown: { receipts: 0, invoices: 0, tickets: 0 },
  });
  const [loading, setLoading] = useState<boolean>(true);
  const [restaurantConfig, setRestaurantConfig] = useState<any>(null);

  // Filtro de mesas
  const [tableFilter, setTableFilter] = useState<
    "todas" | "disponibles" | "ocupadas"
  >("todas");

  // Filtro de fecha para ventas diarias
  const [salesDateFilter, setSalesDateFilter] = useState<string>("hoy");

  // Búsqueda de clientes
  const [customerSearch, setCustomerSearch] = useState<string>("");
  const [customerDocumentFilter, setCustomerDocumentFilter] = useState<
    "todos" | "dni" | "ruc"
  >("todos");
  const [customerTypeFilter, setCustomerTypeFilter] = useState<
    "todos" | "Natural" | "Legal"
  >("todos");
  const [customerContactFilter, setCustomerContactFilter] = useState<
    "todos" | "con-telefono" | "sin-telefono"
  >("todos");

  // Filtros de comprobantes de venta
  const [voucherSearch, setVoucherSearch] = useState("");
  const [voucherTypeFilter, setVoucherTypeFilter] = useState<
    "todos" | "Boleta" | "Factura" | "Ticket"
  >("todos");
  const [voucherPaymentFilter, setVoucherPaymentFilter] = useState("todos");
  const [voucherOriginFilter, setVoucherOriginFilter] = useState("todos");
  const [voucherCustomerFilter, setVoucherCustomerFilter] = useState("todos");

  // Filtros de Ventanilla
  const [counterSearch, setCounterSearch] = useState("");
  const [counterTypeFilter, setCounterTypeFilter] = useState<
    "todos" | "Mesa" | "Llevar"
  >("todos");

  // Estados para vista de Pedidos Listos (Meseros / Despacho)
  const [readySearch, setReadySearch] = useState<string>("");
  const [readyFilter, setReadyFilter] = useState<"todos" | "mesas" | "llevar">(
    "todos",
  );
  const [readyStatusMode, setReadyStatusMode] = useState<
    "solo-listos" | "todos-activos"
  >("solo-listos");
  const [deliveredOrderIds, setDeliveredOrderIds] = useState<Set<number>>(
    new Set(),
  );

  // Carga general de datos desde la API
  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      fetch("/api/settings/restaurant")
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => d?.data && setRestaurantConfig(d.data))
        .catch(() => null);

      const [
        tablesRes,
        takeoutRes,
        ordersRes,
        productsRes,
        typesRes,
        customersRes,
        salesRes,
      ] = await Promise.all([
        listTables(),
        listOrders({ orderType: "Llevar", status: "activos" }),
        listOrders(),
        listProducts(),
        listPaymentTypes(),
        listCustomers(),
        listDailySales(salesDateFilter),
      ]);
      setTables(tablesRes.tables);
      setSummary(tablesRes.summary);
      setTakeoutOrders(takeoutRes);
      setAllOrders(ordersRes);
      setProducts(productsRes);
      setPaymentTypes(typesRes);
      setCustomers(customersRes);
      setSaleVouchers(salesRes.data);
      setDailySummary(salesRes.dailySummary);

      // Cargar estado de sesión de caja
      try {
        const cashStatus = await getCashSessionStatus();
        setCashSessionState(cashStatus);
      } catch (e) {
        console.warn("Estado de caja no disponible:", e);
      }
    } catch (err: any) {
      toast.error(err.message || "Error al conectar con la base de datos.");
    } finally {
      setCashChecked(true);
      setLoading(false);
    }
  }, [salesDateFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  // Recordatorio sonoro de bebidas que tardan en entregarse (solo pedidos creados en este dispositivo).
  const allOrdersRef = useRef<OrderSummary[]>([]);
  allOrdersRef.current = allOrders;
  const drinkRemindersRef = useRef<Map<number, number>>(new Map());
  useEffect(() => {
    const timer = window.setInterval(() => {
      const now = Date.now();
      const candidates: ReminderOrder[] = allOrdersRef.current.map((order) => ({
        id: order.id,
        status: order.status,
        orderedAt: order.orderedAt,
        items: order.items.flatMap((it) =>
          it.id === undefined
            ? []
            : [{ id: it.id, name: it.name, itemStatus: it.itemStatus ?? "Pending" }],
        ),
      }));
      const due = findDrinkReminders(
        candidates,
        (orderId) => isOwnOrder(window.localStorage, orderId, now),
        now,
        drinkRemindersRef.current,
      );
      if (due.length === 0) return;
      due.forEach((itemId) => drinkRemindersRef.current.set(itemId, now));
      playAlertSound("reminder");
      toast.warning(`Recordatorio: ${due.length} bebida(s) pendiente(s) de entregar.`);
    }, 30_000);
    return () => window.clearInterval(timer);
  }, []);

  // Conexión en tiempo real para sincronizar automáticamente Mozos, Cocina, Bebidas y Caja
  const { isConnected: isRealtimeConnected } = useRealtimeEvents({
    onOrderCreated: (payload) => {
      void loadData();
      toast.info(`Nueva comanda recibida: ${payload?.orderCode || ""}`);
    },
    onOrderStatusChanged: (payload) => {
      void loadData();
      if (payload?.newStatus === "Ready") {
        toast.success(
          `Platos listos en cocina para Comanda #${payload?.orderId || ""}`,
        );
        // El sonido de "listo para entregar" suena solo en el dispositivo del mozo que creó el pedido.
        if (isOwnOrder(window.localStorage, Number(payload?.orderId))) {
          playAlertSound("ready");
        }
      }
    },
    onDrinkDispatched: () => {
      void loadData();
    },
    onTableUpdated: () => {
      void loadData();
    },
    onPaymentReceived: (payload) => {
      void loadData();
      toast.success(
        `Pago registrado: ${payload?.voucherCode || ""} (S/ ${payload?.total || ""})`,
      );
    },
  });

  // Estados y funciones auxiliares para Cobro Directo con Yape
  const [yapeOperationCode, setYapeOperationCode] = useState<string>("");
  const [waiterYapeProofImage, setWaiterYapeProofImage] = useState<string>("");
  const [counterYapeProofImage, setCounterYapeProofImage] =
    useState<string>("");

  // ---------------------------------------------------------------------------
  // ESTADO MODAL COMANDA (TOMAR / EDITAR PEDIDO)
  // ---------------------------------------------------------------------------
  const [orderModalOpen, setOrderModalOpen] = useState<boolean>(false);
  const [isEditing, setIsEditing] = useState<boolean>(false);
  const [editingOrderId, setEditingOrderId] = useState<number | null>(null);
  const [selectedTable, setSelectedTable] = useState<TableItem | null>(null);
  const [additionalTables, setAdditionalTables] = useState<number[]>([]);
  const [isTakeaway, setIsTakeaway] = useState<boolean>(false);
  const [tableNote, setTableNote] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<string>("todos");
  const [productSearch, setProductSearch] = useState<string>("");
  const [orderItems, setOrderItems] = useState<
    Array<{
      productId: number;
      name: string;
      unitPrice: number;
      quantity: number;
      notes: string;
    }>
  >([]);
  const [savingOrder, setSavingOrder] = useState<boolean>(false);
  /** Al editar: unidades de cada producto que la comanda ya descontó del stock. */
  const [reservedProductQty, setReservedProductQty] = useState<
    Record<number, number>
  >({});

  // Modal para agregar observación a un plato de la comanda
  const [notesModalOpen, setNotesModalOpen] = useState<boolean>(false);
  const [noteIndex, setNoteIndex] = useState<number | null>(null);
  const [noteText, setNoteText] = useState<string>("");

  // Modal para selección automática de temperatura de bebida (Helada / Sin helar)
  const [drinkTempModalOpen, setDrinkTempModalOpen] = useState<boolean>(false);
  const [pendingDrinkProduct, setPendingDrinkProduct] =
    useState<MenuProduct | null>(null);
  const [drinkExtraNotes, setDrinkExtraNotes] = useState<string>("");

  // ---------------------------------------------------------------------------
  // ESTADO MODAL CANCELACIÓN DE COMANDA (AUDITORÍA & LIBERACIÓN)
  // ---------------------------------------------------------------------------
  const [cancelModalOpen, setCancelModalOpen] = useState<boolean>(false);
  const [orderToCancel, setOrderToCancel] = useState<OrderSummary | null>(null);
  const [cancelReason, setCancelReason] = useState<string>("");
  const [cancelUser, setCancelUser] = useState<string>("Mozo Salón");
  const [cancellingOrder, setCancellingOrder] = useState<boolean>(false);

  // ---------------------------------------------------------------------------
  // ESTADO MODAL VISTA DETALLADA DE COMANDA (CONSULTA DE CONSUMO EN CUALQUIER MOMENTO)
  // ---------------------------------------------------------------------------
  const [viewOrderModal, setViewOrderModal] = useState<{
    open: boolean;
    order: OrderSummary | null;
    tableName?: string;
  }>({
    open: false,
    order: null,
    tableName: "",
  });

  // ---------------------------------------------------------------------------
  // ESTADO CAJA Y COBRO EN VENTANILLA
  // ---------------------------------------------------------------------------
  const [orderToCharge, setOrderToCharge] = useState<OrderSummary | null>(null);
  const [invoiceQuantities, setInvoiceQuantities] = useState<
    Record<number, number>
  >({});
  const [counterReceiptNumber, setCounterReceiptNumber] = useState<1 | 2>(1);
  const [paymentSource, setPaymentSource] = useState<string>("");
  const [paymentMethod, setPaymentMethod] = useState<
    "efectivo" | "yape" | "pos" | "mixto"
  >("efectivo");
  const [amountGiven, setAmountGiven] = useState<string>("");
  // Partes de pago dinámicas para Pagar en Partes (Caja Ventanilla)
  const [paymentParts, setPaymentParts] = useState<
    Array<{
      id: string;
      paymentTypeId: number;
      amount: string;
      cashGiven?: string;
    }>
  >([
    { id: "p-1", paymentTypeId: 1, amount: "" },
    { id: "p-2", paymentTypeId: 2, amount: "" },
  ]);

  const [voucherModalOpen, setVoucherModalOpen] = useState<boolean>(false);
  const [voucherType, setVoucherType] = useState<"Boleta" | "Factura">(
    "Boleta",
  );
  const [customerDoc, setCustomerDoc] = useState<string>("");
  const [customerName, setCustomerName] = useState<string>("");
  const [customerPhone, setCustomerPhone] = useState<string>("");
  const [processingSale, setProcessingSale] = useState<boolean>(false);

  // ---------------------------------------------------------------------------
  // ESTADO APERTURA Y CIERRE DE CAJA
  // ---------------------------------------------------------------------------
  const [cashSessionState, setCashSessionState] = useState<CashRegisterStatus>({
    isOpened: false,
    register: null,
    activeSession: null,
  });
  /** false hasta que termina la primera consulta del estado de caja (evita mostrar "cerrada" mientras carga). */
  const [cashChecked, setCashChecked] = useState<boolean>(false);
  const [openCashModal, setOpenCashModal] = useState<boolean>(false);
  const [closeCashModal, setCloseCashModal] = useState<boolean>(false);
  const [initialCashInput, setInitialCashInput] = useState<string>("100.00");
  const [openNotesInput, setOpenNotesInput] = useState<string>("");
  const [countedCashInput, setCountedCashInput] = useState<string>("");
  const [closeNotesInput, setCloseNotesInput] = useState<string>("");
  const [savingCashSession, setSavingCashSession] = useState<boolean>(false);
  const [lastClosedAudit, setLastClosedAudit] = useState<CloseCashAudit | null>(
    null,
  );
  const [auditModalOpen, setAuditModalOpen] = useState<boolean>(false);

  // Estados Arqueo detallado de Billetes y Monedas
  const [openDenominations, setOpenDenominations] = useState<CashDenominations>(
    INITIAL_DENOMINATIONS,
  );
  const [closeDenominations, setCloseDenominations] =
    useState<CashDenominations>(INITIAL_DENOMINATIONS);

  // Estados para Registro de Salida de Dinero / Emergencia (Egreso de Caja)
  const [expenseModalOpen, setExpenseModalOpen] = useState<boolean>(false);
  const [expenseAmount, setExpenseAmount] = useState<string>("");
  const [expenseReason, setExpenseReason] = useState<string>("");
  const [savingExpense, setSavingExpense] = useState<boolean>(false);

  // ---------------------------------------------------------------------------
  // ESTADO COBRO MÓVIL / MOZO (COBRO CON CELULAR / TAP TO PAY / YAPE / PARTES)
  // ---------------------------------------------------------------------------
  const [waiterPaymentModalOpen, setWaiterPaymentModalOpen] =
    useState<boolean>(false);
  const [waiterPaymentOrder, setWaiterPaymentOrder] =
    useState<OrderSummary | null>(null);
  const [waiterPaymentMethod, setWaiterPaymentMethod] = useState<
    "efectivo" | "yape" | "pos" | "mixto"
  >("pos");
  const [waiterPaymentParts, setWaiterPaymentParts] = useState<
    Array<{
      id: string;
      paymentTypeId: number;
      amount: string;
      cashGiven?: string;
    }>
  >([
    { id: "pm-1", paymentTypeId: 1, amount: "" },
    { id: "pm-2", paymentTypeId: 2, amount: "" },
  ]);
  const [waiterAmountGiven, setWaiterAmountGiven] = useState<string>("");
  const [processingWaiterPayment, setProcessingWaiterPayment] =
    useState<boolean>(false);
  const [tapToPayDetected, setTapToPayDetected] = useState<boolean>(false);
  const [simulatingCard, setSimulatingCard] = useState<boolean>(false);
  const [cardSimStep, setCardSimStep] = useState<
    "idle" | "reading" | "approved"
  >("idle");
  const [waiterVoucherType, setWaiterVoucherType] = useState<
    "Boleta" | "Factura"
  >("Boleta");
  const [waiterCustomerDoc, setWaiterCustomerDoc] = useState<string>("");
  const [waiterCustomerName, setWaiterCustomerName] = useState<string>("");

  // ---------------------------------------------------------------------------
  // ESTADO MODAL REGISTRO DE CLIENTE
  // ---------------------------------------------------------------------------
  const [newCustomerModalOpen, setNewCustomerModalOpen] =
    useState<boolean>(false);
  const [newCustomerType, setNewCustomerType] = useState<"Natural" | "Legal">(
    "Natural",
  );
  const [newCustomerDoc, setNewCustomerDoc] = useState<string>("");
  const [newCustomerName, setNewCustomerName] = useState<string>("");
  const [newCustomerLastName, setNewCustomerLastName] = useState<string>("");
  const [newCustomerPhone, setNewCustomerPhone] = useState<string>("");
  const [savingCustomer, setSavingCustomer] = useState<boolean>(false);

  // Consulta de DNI y RUC con json.pe
  const [lookingUpDoc, setLookingUpDoc] = useState<boolean>(false);

  const lookupIdentityDocument = async (
    type: "dni" | "ruc",
    number: string,
    destination: "caja" | "nuevo_cliente" | "mozo",
  ) => {
    const num = (number || "").trim();
    if (!num) {
      toast.warning("Ingrese un número de documento para consultar.");
      return;
    }

    try {
      setLookingUpDoc(true);
      const res = await fetch(
        `/api/document-lookup?tipo=${type}&numero=${encodeURIComponent(num)}`,
      );
      const json = await res.json();

      if (!res.ok || !json.success) {
        throw new Error(
          json.error || "No se pudo obtener información del documento.",
        );
      }

      const data = json.data;
      if (destination === "caja") {
        setCustomerName(data.businessName || data.fullName);
        toast.success(
          `Datos RENIEC/SUNAT: ${data.businessName || data.fullName}`,
        );
      } else if (destination === "mozo") {
        setWaiterCustomerName(data.businessName || data.fullName);
        toast.success(
          `Datos RENIEC/SUNAT: ${data.businessName || data.fullName}`,
        );
      } else {
        if (type === "dni") {
          setNewCustomerName(data.names || data.fullName);
          const lastNames =
            [data.paternalLastName, data.maternalLastName]
              .filter(Boolean)
              .join(" ") ||
            data.lastNames ||
            data.paternalLastName ||
            "";
          setNewCustomerLastName(lastNames);
        } else {
          setNewCustomerName(data.businessName || data.fullName);
        }
        toast.success(
          `Datos encontrados: ${data.businessName || data.fullName}`,
        );
      }
    } catch (err: any) {
      toast.error(err.message || "Error al consultar documento.");
    } finally {
      setLookingUpDoc(false);
    }
  };

  // ---------------------------------------------------------------------------
  // ESTADO TICKET IMPRIMIBLE (80MM TÉRMICO)
  // ---------------------------------------------------------------------------
  const [ticketModalOpen, setTicketModalOpen] = useState<boolean>(false);
  const [issuedVoucher, setIssuedVoucher] = useState<IssuedVoucher | null>(
    null,
  );
  const issuedVoucherItems = keyedVoucherItems(issuedVoucher?.items ?? []);

  // ---------------------------------------------------------------------------
  // FILTRADOS Y CÁLCULOS
  // ---------------------------------------------------------------------------
  const filteredTables = useMemo(() => {
    if (tableFilter === "disponibles") return tables.filter((m) => !m.occupied);
    if (tableFilter === "ocupadas") return tables.filter((m) => m.occupied);
    return tables;
  }, [tables, tableFilter]);

  const filteredProducts = useMemo(() => {
    return products.filter((p) => {
      const matchCat =
        selectedCategory === "todos" || p.category === selectedCategory;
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
        const quantity =
          item.id === undefined ? 0 : (invoiceQuantities[item.id] ?? 0);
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
  const waiterPaymentTotal = waiterPaymentOrder ? Math.round(waiterPaymentOrder.total * 100) / 100 : 0;
  const waiterChangeDue = useMemo(() => {
    const given = Number(waiterAmountGiven);
    if (!given) return 0;
    return calculateChangeAmount(waiterPaymentTotal, given).changeGiven;
  }, [waiterAmountGiven, waiterPaymentTotal]);

  // Códigos QR Oficiales / Estándar Yape
  const counterYapeQr = useMemo(() => {
    if (!orderToCharge || counterPaymentTotal <= 0) return null;
    const phone =
      restaurantConfig?.yapePhone || restaurantConfig?.phone || "954316272";
    const name =
      restaurantConfig?.yapeName ||
      restaurantConfig?.commercialName ||
      "Polleria";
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
    const phone =
      restaurantConfig?.yapePhone || restaurantConfig?.phone || "954316272";
    const name =
      restaurantConfig?.yapeName ||
      restaurantConfig?.commercialName ||
      "Polleria";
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
      const matchesType =
        counterTypeFilter === "todos" || payment.type === counterTypeFilter;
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

        const isDelivered = deliveredOrderIds.has(m.activeOrder.id);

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

        const isDelivered = deliveredOrderIds.has(p.id);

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
    return readyOrdersForDelivery.filter(
      (o) => o.kitchenStatus === "Ready" && !o.isDelivered,
    ).length;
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
  const toggleDelivered = async (
    orderId: number,
    identifier: string,
    delivered: boolean,
  ) => {
    try {
      await updateOrderStatus(orderId, delivered ? "Ready" : "Served");
      if (delivered)
        toast.info(`Comanda ${identifier} marcada como pendiente de entrega.`);
      else toast.success(`¡Comanda ${identifier} entregada con éxito!`);
      await loadData();
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "No se pudo actualizar el estado.",
      );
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
        [c.documentNumber, c.firstName, c.lastName, c.fullName, c.phone].some(
          (value) => normalizeFilterText(value).includes(q),
        );
      const matchesDocument =
        customerDocumentFilter === "todos" ||
        (customerDocumentFilter === "dni" && c.documentNumber.length === 8) ||
        (customerDocumentFilter === "ruc" && c.documentNumber.length === 11);
      const matchesType =
        customerTypeFilter === "todos" || c.personType === customerTypeFilter;
      const matchesContact =
        customerContactFilter === "todos" ||
        (customerContactFilter === "con-telefono" &&
          Boolean(c.phone?.trim())) ||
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
    table?: { id: number; number: number } | null;
  }) => {
    if (order.status && !canEditOrder(order.status)) {
      toast.warning(
        "El pedido no puede ser modificado porque ya fue cerrado o cancelado.",
      );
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
        name: it.name || (it as any).productName || "",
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
    if (
      isBeverage(product.name, product.description) ||
      product.category === "bebidas"
    ) {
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
    orderItems
      .filter((it) => it.productId === productId)
      .reduce((sum, it) => sum + it.quantity, 0);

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
        return prev.map((it, i) =>
          i === idx ? { ...it, quantity: it.quantity + 1 } : it,
        );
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
    const finalNote = drinkExtraNotes.trim()
      ? `${temp} - ${drinkExtraNotes.trim()}`
      : temp;
    applyAddOrderItem(pendingDrinkProduct, finalNote);
    setDrinkTempModalOpen(false);
    setPendingDrinkProduct(null);
    setDrinkExtraNotes("");
    toast.success(
      `✔ ${pendingDrinkProduct.name} (${temp}) añadida a la comanda`,
    );
  };

  const changeItemQuantity = (index: number, delta: number) => {
    const current = orderItems[index];
    if (delta > 0 && current && !canAddUnit(current.productId, current.name))
      return;
    setOrderItems((prev) => {
      const nextQty = prev[index].quantity + delta;
      if (nextQty <= 0) {
        return prev.filter((_, i) => i !== index);
      }
      return prev.map((it, i) =>
        i === index ? { ...it, quantity: nextQty } : it,
      );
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
            itemStatus: (it as any).itemStatus,
          })),
        });
        toast.success(
          "Comanda actualizada. Nuevos platos registrados y enviados.",
        );
      } else {
        const created = await createOrder({
          orderType: isTakeaway ? "Llevar" : "Mesa",
          tableId: isTakeaway ? undefined : selectedTable?.id,
          additionalTables:
            !isTakeaway && additionalTables.length > 0
              ? additionalTables
              : undefined,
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
          buildOrderSuccessMessage(
            isTakeaway,
            selectedTable?.number,
            additionalTables.length,
          ),
        );
      }

      setOrderModalOpen(false);
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "Error al procesar el pedido.");
    } finally {
      setSavingOrder(false);
    }
  };

  const changeKitchenStatus = async (
    orderIdParam: number,
    newStatus: "Preparing" | "Served",
  ) => {
    try {
      await updateOrderStatus(orderIdParam, newStatus);
      const statusLabel = KITCHEN_STATUS_LABELS[newStatus] ?? newStatus;
      toast.success(`Pedido actualizado a estado: ${statusLabel}`);
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "No se pudo actualizar el estado.");
    }
  };

  // Cancelación de comanda con auditoría y liberación de mesas
  const openCancelModal = (order: OrderSummary) => {
    if (order.status === "Closed") {
      toast.warning(
        "No se puede cancelar un pedido que ya fue cobrado y cerrado.",
      );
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
        res.message ||
          "Pedido cancelado, mesa(s) liberada(s) y stock devuelto exitosamente.",
      );
      setCancelModalOpen(false);
      setOrderToCancel(null);
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "Error al cancelar la comanda.");
    } finally {
      setCancellingOrder(false);
    }
  };

  // ---------------------------------------------------------------------------
  // FUNCIONES AUXILIARES PARA PAGAR EN PARTES (DINÁMICO)
  // ---------------------------------------------------------------------------
  const addPaymentPart = (destination: "caja" | "mozo") => {
    const fnSet =
      destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    fnSet((prev) => {
      const usedIds = new Set(prev.map((p) => p.paymentTypeId));
      const availableId =
        paymentTypes.find((t) => !usedIds.has(t.id))?.id ||
        paymentTypes[0]?.id ||
        1;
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
    const fnSet =
      destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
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
    value: any,
    destination: "caja" | "mozo",
  ) => {
    const fnSet =
      destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    fnSet((prev) =>
      prev.map((p) => (p.id === id ? { ...p, [field]: value } : p)),
    );
  };

  const autofillRemaining = (
    partId: string,
    accountTotal: number,
    destination: "caja" | "mozo",
  ) => {
    const currentParts =
      destination === "caja" ? paymentParts : waiterPaymentParts;
    const fnSet =
      destination === "caja" ? setPaymentParts : setWaiterPaymentParts;
    const othersSum = currentParts
      .filter((p) => p.id !== partId)
      .reduce((sum, p) => sum + (Number(p.amount) || 0), 0);
    const remaining = Math.max(
      0,
      Math.round((accountTotal - othersSum) * 100) / 100,
    );
    const remainingText = remaining > 0 ? String(remaining) : "";
    fnSet((prev) =>
      prev.map((p) =>
        p.id === partId ? { ...p, amount: remainingText } : p,
      ),
    );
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
    const idEf =
      paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))?.id ??
      1;
    const idYap =
      paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ?? 2;
    setPaymentParts([
      { id: "p-1", paymentTypeId: idEf, amount: "" },
      { id: "p-2", paymentTypeId: idYap, amount: "" },
    ]);
    goToTab("cashier");
  };

  const executeCounterPayment = async () => {
    if (!orderToCharge) {
      toast.warning("Selecciona una comanda a cobrar.");
      return;
    }

    if (!cashSessionState.isOpened) {
      toast.error(
        "La caja se encuentra cerrada. Debe aperturar el turno antes de cobrar.",
      );
      setOpenCashModal(true);
      return;
    }

    if (selectedCounterItems.length === 0) {
      toast.error("Selecciona al menos una unidad para este comprobante.");
      return;
    }

    const docError = validateCounterCustomerInput(voucherType, customerDoc);
    if (docError) {
      toast.error(docError);
      return;
    }

    const isFactura = voucherType === "Factura";
    const salePayload: any = {
      orderId: orderToCharge.id,
      orderItems: selectedCounterItems.flatMap((item) =>
        item.id === undefined
          ? []
          : [{ orderItemId: item.id, quantity: item.quantity }],
      ),
      cashSessionId: cashSessionState.activeSession?.id,
      voucherType,
      customer: {
        documentNumber: customerDoc.trim() || (isFactura ? undefined : "00000000"),
        firstName:
          customerName.trim() || (isFactura ? "EMPRESA S.A.C." : "CLIENTES VARIOS"),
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
        const changeValidation = calculateChangeAmount(
          counterPaymentTotal,
          Number(amountGiven),
        );
        if (!changeValidation.isValid) {
          toast.error(
            changeValidation.error || "Monto en efectivo insuficiente.",
          );
          return;
        }
      }

      salePayload.paymentTypeId = paymentTypeId;
      salePayload.amountReceived =
        paymentMethod === "efectivo" && amountGiven
          ? Number(amountGiven)
          : counterPaymentTotal;
      if (paymentMethod === "yape" && counterYapeProofImage) {
        salePayload.yapeProofImage = counterYapeProofImage;
      }
      salePayload.gateway = buildPaymentGateway(paymentMethod);
    }

    try {
      setProcessingSale(true);
      const res = await registerSale(salePayload);

      toast.success(res.message);
      setIssuedVoucher(res.invoice);
      setTicketModalOpen(true);

      if (res.remainingItems.length > 0) {
        const remainingItems: OrderLineItem[] = res.remainingItems.map(
          (item) => ({
            ...item,
            billedQuantity: 0,
            remainingQuantity: item.quantity,
          }),
        );
        const remainingTotal = remainingItems.reduce(
          (sum, item) => sum + item.subtotal,
          0,
        );
        setOrderToCharge((current) =>
          current
            ? { ...current, items: remainingItems, total: remainingTotal }
            : current,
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
      const idEf =
        paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))
          ?.id ?? 1;
      const idYap =
        paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ??
        2;
      setPaymentParts([
        { id: "p-1", paymentTypeId: idEf, amount: "" },
        { id: "p-2", paymentTypeId: idYap, amount: "" },
      ]);
      setCustomerDoc("");
      setCustomerName("");
      setCustomerPhone("");
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "Error al procesar el cobro en ventanilla.");
    } finally {
      setProcessingSale(false);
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
    const idEf =
      paymentTypes.find((t) => t.name.toLowerCase().includes("efectivo"))?.id ??
      1;
    const idYap =
      paymentTypes.find((t) => t.name.toLowerCase().includes("yape"))?.id ?? 2;
    setWaiterPaymentParts([
      { id: "pm-1", paymentTypeId: idEf, amount: "" },
      { id: "pm-2", paymentTypeId: idYap, amount: "" },
    ]);
    setWaiterPaymentModalOpen(true);
  };

  const handleSimulateCardPayment = async () => {
    if (!waiterPaymentOrder || simulatingCard || processingWaiterPayment)
      return;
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
      documentNumber:
        waiterCustomerDoc.trim() ||
        (isWaiterFactura ? "20000000001" : "00000000"),
      firstName:
        waiterCustomerName.trim() ||
        (isWaiterFactura ? "EMPRESA S.A.C." : "CLIENTES VARIOS"),
      personType: (isWaiterFactura ? "Legal" : "Natural") as
        | "Legal"
        | "Natural",
    };

    let waiterSalePayload: any;

    if (waiterPaymentMethod === "mixto") {
      const mixed = validateMixedPaymentParts(
        waiterPaymentParts,
        waiterPaymentTotal,
      );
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
      const paymentTypeId = resolvePaymentTypeId(
        paymentTypes,
        waiterPaymentMethod,
      );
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
          waiterPaymentMethod === "yape" && waiterYapeProofImage
            ? waiterYapeProofImage
            : undefined,
        gateway: buildPaymentGateway(waiterPaymentMethod),
      };
    }

    try {
      setProcessingWaiterPayment(true);
      const res = await registerSale(waiterSalePayload);

      toast.success(`¡Cobro realizado por el Mozo! Mesa liberada con éxito.`);
      setIssuedVoucher(res.invoice);
      setWaiterPaymentModalOpen(false);
      setWaiterYapeProofImage("");
      setYapeOperationCode("");
      setTicketModalOpen(true);
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "Error al procesar el cobro móvil.");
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
    } catch (err: any) {
      toast.error(err.message || "Error al abrir la caja.");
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
    } catch (err: any) {
      toast.error(err.message || "Error al cerrar la caja.");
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
    } catch (err: any) {
      toast.error(err.message || "Error al registrar la salida de dinero.");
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

    const val = validateCustomerDocument(
      newCustomerType,
      newCustomerDoc.trim(),
    );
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
        lastName:
          newCustomerType === "Natural"
            ? newCustomerLastName.trim()
            : undefined,
        phone: newCustomerPhone.trim() || undefined,
      });

      toast.success(res.message);
      setNewCustomerModalOpen(false);
      setNewCustomerDoc("");
      setNewCustomerName("");
      setNewCustomerLastName("");
      setNewCustomerPhone("");
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "No se pudo registrar el cliente.");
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

  const customerColumns: DataTableColumn<CustomerItem>[] = [
    {
      key: "document",
      header: "Documento",
      sortable: true,
      sortValue: (cli) => cli.documentNumber,
      cell: (cli) => (
        <div className="flex items-center gap-2">
          <Tag
            tone={cli.documentNumber.length === 11 ? "amber" : "blue"}
            size="sm"
          >
            {cli.documentNumber.length === 11 ? "RUC" : "DNI"}
          </Tag>
          <span className="font-mono font-bold text-slate-900">
            {cli.documentNumber}
          </span>
        </div>
      ),
    },
    {
      key: "personType",
      header: "Tipo",
      cell: (cli) => (
        <Tag
          tone={cli.personType === "Legal" ? "blue" : "neutral"}
          variant="soft"
          size="sm"
        >
          {cli.personType === "Legal" ? "Jurídica" : "Natural"}
        </Tag>
      ),
    },
    {
      key: "name",
      header: "Cliente / Razón Social",
      sortable: true,
      sortValue: (cli) => cli.fullName,
      primary: {
        title: (cli) => cli.fullName,
        icon: (cli) => (cli.personType === "Legal" ? <Building /> : <User />),
        iconTone: "neutral",
      },
    },
    {
      key: "phone",
      header: "Teléfono",
      cellClassName: "font-mono text-slate-600",
      cell: (cli) => cli.phone || "—",
    },
    {
      key: "purchases",
      header: "Compras",
      align: "center",
      sortable: true,
      sortValue: (cli) => cli.totalPurchases,
      cell: (cli) => (
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
          {cli.totalPurchases}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Acción",
      align: "right",
      cell: (cli) => (
        <RowActions
          mode="label"
          variant="outline"
          size="sm"
          actions={[
            {
              key: "invoice",
              label: "Facturar",
              onClick: () => selectCustomerForSale(cli),
            },
          ]}
        />
      ),
    },
  ];

  // Pestañas del módulo: Salón (mesas, bebidas, listos, no cobrados) o Caja (ventanilla, clientes, facturas).
  const salesTabItems: SegmentedTabItem<TabType>[] = isSalonTab
    ? [
        {
          value: "tables",
          label: (
            <>
              <span className="sm:hidden">Mesas</span>
              <span className="hidden sm:inline">Salón de Mesas</span>
            </>
          ),
          count: `${summary.occupied}/${summary.total}`,
          tone: "brand",
          icon: <LayoutGrid />,
        },
        {
          value: "drinks",
          label: (
            <>
              <span className="sm:hidden">Bebidas</span>
              <span className="hidden sm:inline">Despacho de Bebidas</span>
            </>
          ),
          tone: "info",
          icon: <GlassWater className="text-blue-600" />,
        },
        {
          value: "kitchen",
          label: (
            <>
              <span className="sm:hidden">Listos</span>
              <span className="hidden sm:inline">Pedidos Listos</span>
            </>
          ),
          count: onlyReadyCount,
          tone: "brand",
          icon: (
            <BellRing
              className={
                onlyReadyCount > 0 ? "animate-bounce text-red-600" : ""
              }
            />
          ),
        },
        {
          value: "payments",
          label: (
            <>
              <span className="sm:hidden">No cobrados</span>
              <span className="hidden sm:inline">Pedidos no cobrados</span>
            </>
          ),
          count: uncollectedPayments.length,
          tone: "warning",
          icon: <AlertCircle className="text-amber-600" />,
        },
      ]
    : [
        {
          value: "cashier",
          label: orderToCharge ? `Ventanilla (${paymentSource})` : "Ventanilla",
          tone: "brand",
          icon: <CircleDollarSign />,
        },
        {
          value: "customers",
          label: "Clientes",
          count: customers.length,
          tone: "brand",
          icon: <Users />,
        },
        {
          value: "invoices",
          label: (
            <>
              <span className="sm:hidden">Ventas</span>
              <span className="hidden sm:inline">Boletas y facturas</span>
            </>
          ),
          count: saleVouchers.length,
          tone: "brand",
          icon: <Receipt />,
        },
      ];

  const filteredSaleVouchers = useMemo(() => {
    const q = normalizeFilterText(voucherSearch.trim());
    return saleVouchers.filter((voucher) => {
      const matchesSearch =
        !q ||
        [
          voucher.fullCode,
          voucher.customer.firstName,
          voucher.customer.documentNumber,
          voucher.origin,
          voucher.paymentMethod,
          ...voucher.items.map((item) => item.name),
        ].some((value) => normalizeFilterText(value).includes(q));
      const matchesType =
        voucherTypeFilter === "todos" ||
        voucher.voucherType === voucherTypeFilter;
      const matchesPayment =
        voucherPaymentFilter === "todos" ||
        normalizeFilterText(voucher.paymentMethod).includes(
          normalizeFilterText(voucherPaymentFilter),
        );
      const matchesOrigin =
        voucherOriginFilter === "todos" ||
        normalizeFilterText(voucher.origin).includes(
          normalizeFilterText(voucherOriginFilter),
        );
      const voucherCustomerKey = String(
        (voucher.customer as typeof voucher.customer & { id?: number | string })
          .id ??
          voucher.customer.documentNumber ??
          voucher.customer.firstName,
      );
      const matchesCustomer =
        voucherCustomerFilter === "todos" ||
        voucherCustomerKey === voucherCustomerFilter;
      return (
        matchesSearch &&
        matchesType &&
        matchesPayment &&
        matchesOrigin &&
        matchesCustomer
      );
    });
  }, [
    saleVouchers,
    voucherSearch,
    voucherTypeFilter,
    voucherPaymentFilter,
    voucherOriginFilter,
    voucherCustomerFilter,
  ]);

  const voucherCustomerOptions = useMemo(() => {
    const map = new Map<string, string>();
    for (const voucher of saleVouchers) {
      const key = String(
        (voucher.customer as typeof voucher.customer & { id?: number | string })
          .id ??
          voucher.customer.documentNumber ??
          voucher.customer.firstName,
      );
      if (!map.has(key)) {
        const doc = voucher.customer.documentNumber
          ? ` (${voucher.customer.documentNumber})`
          : "";
        map.set(key, `${voucher.customer.firstName}${doc}`);
      }
    }
    return Array.from(map.entries())
      .map(([value, label]) => ({ value, label }))
      .sort((a, b) => a.label.localeCompare(b.label, "es"));
  }, [saleVouchers]);

  const voucherPaymentOptions = useMemo(
    () =>
      Array.from(
        new Set(
          saleVouchers.map((voucher) => voucher.paymentMethod).filter(Boolean),
        ),
      ).sort((a, b) => a.localeCompare(b, "es")),
    [saleVouchers],
  );
  const voucherOriginOptions = useMemo(
    () =>
      Array.from(
        new Set(saleVouchers.map((voucher) => voucher.origin).filter(Boolean)),
      ).sort((a, b) => a.localeCompare(b, "es")),
    [saleVouchers],
  );

  const voucherColumns: DataTableColumn<IssuedVoucher>[] = [
    {
      key: "code",
      header: "Comprobante",
      width: "min-w-[170px]",
      sortable: true,
      sortValue: (comp) => comp.fullCode,
      cell: (comp) => (
        <div className="flex items-center gap-2">
          <Tag
            tone={comp.voucherType === "Factura" ? "blue" : "neutral"}
            size="sm"
          >
            {comp.voucherType}
          </Tag>
          <span className="font-mono text-xs font-bold text-foreground">
            {comp.fullCode}
          </span>
        </div>
      ),
    },
    {
      key: "issuedAt",
      header: "Fecha y Hora",
      width: "w-40",
      sortable: true,
      sortValue: (comp) => new Date(comp.issuedAt).getTime(),
      cellClassName: "font-mono text-[11px] text-muted-foreground",
      cell: (comp) =>
        new Date(comp.issuedAt).toLocaleString("es-PE", {
          dateStyle: "short",
          timeStyle: "short",
        }),
    },
    {
      key: "customer",
      header: "Cliente",
      width: "min-w-[200px]",
      sortable: true,
      sortValue: (comp) => comp.customer.firstName,
      primary: {
        title: (comp) => comp.customer.firstName,
        subtitle: (comp) => `Doc: ${comp.customer.documentNumber}`,
        subtitleMono: true,
        icon: <Users />,
        iconTone: "neutral",
      },
    },
    {
      key: "origin",
      header: "Origen",
      width: "w-32",
      sortable: true,
      sortValue: (comp) => comp.origin,
      cellClassName: "text-xs font-semibold text-muted-foreground",
      cell: (comp) => comp.origin,
    },
    {
      key: "paymentMethod",
      header: "Método Pago",
      width: "w-36",
      cell: (comp) => (
        <Tag tone="neutral" size="sm">
          {comp.paymentMethod}
        </Tag>
      ),
    },
    {
      key: "total",
      header: "Total",
      align: "right",
      width: "w-32",
      sortable: true,
      sortValue: (comp) => Number(comp.total),
      cellClassName: "font-mono text-sm font-extrabold text-red-700",
      cell: (comp) => formatCurrency(comp.total),
    },
    {
      key: "actions",
      header: "Acción",
      align: "right",
      width: "w-40",
      cell: (comp) => (
        <RowActions
          mode="both"
          size="sm"
          actions={[
            {
              key: "ticket",
              label: "Ver Ticket",
              icon: <Printer />,
              tone: "neutral",
              onClick: () => {
                setIssuedVoucher(comp);
                setTicketModalOpen(true);
              },
            },
            {
              key: "pdf",
              label: "PDF",
              icon: <FileText />,
              tone: "blue",
              hidden: !comp.voucherUrl,
              href: comp.voucherUrl,
            },
          ]}
        />
      ),
    },
  ];
  return {
    searchParams,
    router,
    activeTab,
    setActiveTab,
    filtersOpen,
    setFiltersOpen,
    isSalonTab,
    goToTab,
    currentTime,
    setCurrentTime,
    tables,
    setTables,
    summary,
    setSummary,
    takeoutOrders,
    setTakeoutOrders,
    allOrders,
    setAllOrders,
    products,
    setProducts,
    paymentTypes,
    setPaymentTypes,
    customers,
    setCustomers,
    saleVouchers,
    setSaleVouchers,
    dailySummary,
    setDailySummary,
    loading,
    setLoading,
    restaurantConfig,
    setRestaurantConfig,
    tableFilter,
    setTableFilter,
    salesDateFilter,
    setSalesDateFilter,
    customerSearch,
    setCustomerSearch,
    customerDocumentFilter,
    setCustomerDocumentFilter,
    customerTypeFilter,
    setCustomerTypeFilter,
    customerContactFilter,
    setCustomerContactFilter,
    voucherSearch,
    setVoucherSearch,
    voucherTypeFilter,
    setVoucherTypeFilter,
    voucherPaymentFilter,
    setVoucherPaymentFilter,
    voucherOriginFilter,
    setVoucherOriginFilter,
    voucherCustomerFilter,
    setVoucherCustomerFilter,
    counterSearch,
    setCounterSearch,
    counterTypeFilter,
    setCounterTypeFilter,
    readySearch,
    setReadySearch,
    readyFilter,
    setReadyFilter,
    readyStatusMode,
    setReadyStatusMode,
    deliveredOrderIds,
    setDeliveredOrderIds,
    loadData,
    isRealtimeConnected,
    yapeOperationCode,
    setYapeOperationCode,
    waiterYapeProofImage,
    setWaiterYapeProofImage,
    counterYapeProofImage,
    setCounterYapeProofImage,
    orderModalOpen,
    setOrderModalOpen,
    isEditing,
    setIsEditing,
    editingOrderId,
    setEditingOrderId,
    selectedTable,
    setSelectedTable,
    additionalTables,
    setAdditionalTables,
    isTakeaway,
    setIsTakeaway,
    tableNote,
    setTableNote,
    selectedCategory,
    setSelectedCategory,
    productSearch,
    setProductSearch,
    orderItems,
    setOrderItems,
    savingOrder,
    setSavingOrder,
    reservedProductQty,
    setReservedProductQty,
    notesModalOpen,
    setNotesModalOpen,
    noteIndex,
    setNoteIndex,
    noteText,
    setNoteText,
    drinkTempModalOpen,
    setDrinkTempModalOpen,
    pendingDrinkProduct,
    setPendingDrinkProduct,
    drinkExtraNotes,
    setDrinkExtraNotes,
    cancelModalOpen,
    setCancelModalOpen,
    orderToCancel,
    setOrderToCancel,
    cancelReason,
    setCancelReason,
    cancelUser,
    setCancelUser,
    cancellingOrder,
    setCancellingOrder,
    viewOrderModal,
    setViewOrderModal,
    orderToCharge,
    setOrderToCharge,
    invoiceQuantities,
    setInvoiceQuantities,
    counterReceiptNumber,
    setCounterReceiptNumber,
    paymentSource,
    setPaymentSource,
    paymentMethod,
    setPaymentMethod,
    amountGiven,
    setAmountGiven,
    paymentParts,
    setPaymentParts,
    voucherModalOpen,
    setVoucherModalOpen,
    voucherType,
    setVoucherType,
    customerDoc,
    setCustomerDoc,
    customerName,
    setCustomerName,
    customerPhone,
    setCustomerPhone,
    processingSale,
    setProcessingSale,
    cashSessionState,
    setCashSessionState,
    cashChecked,
    setCashChecked,
    openCashModal,
    setOpenCashModal,
    closeCashModal,
    setCloseCashModal,
    initialCashInput,
    setInitialCashInput,
    openNotesInput,
    setOpenNotesInput,
    countedCashInput,
    setCountedCashInput,
    closeNotesInput,
    setCloseNotesInput,
    savingCashSession,
    setSavingCashSession,
    lastClosedAudit,
    setLastClosedAudit,
    auditModalOpen,
    setAuditModalOpen,
    openDenominations,
    setOpenDenominations,
    closeDenominations,
    setCloseDenominations,
    expenseModalOpen,
    setExpenseModalOpen,
    expenseAmount,
    setExpenseAmount,
    expenseReason,
    setExpenseReason,
    savingExpense,
    setSavingExpense,
    waiterPaymentModalOpen,
    setWaiterPaymentModalOpen,
    waiterPaymentOrder,
    setWaiterPaymentOrder,
    waiterPaymentMethod,
    setWaiterPaymentMethod,
    waiterPaymentParts,
    setWaiterPaymentParts,
    waiterAmountGiven,
    setWaiterAmountGiven,
    processingWaiterPayment,
    setProcessingWaiterPayment,
    tapToPayDetected,
    setTapToPayDetected,
    simulatingCard,
    setSimulatingCard,
    cardSimStep,
    setCardSimStep,
    waiterVoucherType,
    setWaiterVoucherType,
    waiterCustomerDoc,
    setWaiterCustomerDoc,
    waiterCustomerName,
    setWaiterCustomerName,
    newCustomerModalOpen,
    setNewCustomerModalOpen,
    newCustomerType,
    setNewCustomerType,
    newCustomerDoc,
    setNewCustomerDoc,
    newCustomerName,
    setNewCustomerName,
    newCustomerLastName,
    setNewCustomerLastName,
    newCustomerPhone,
    setNewCustomerPhone,
    savingCustomer,
    setSavingCustomer,
    lookingUpDoc,
    setLookingUpDoc,
    lookupIdentityDocument,
    ticketModalOpen,
    setTicketModalOpen,
    issuedVoucher,
    setIssuedVoucher,
    issuedVoucherItems,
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
    openWaiterPayment,
    handleSimulateCardPayment,
    executeWaiterPayment,
    handleOpenCashSession,
    handleCloseCashSession,
    handleRegisterExpense,
    registerNewCustomer,
    selectCustomerForSale,
    customerColumns,
    salesTabItems,
    filteredSaleVouchers,
    voucherCustomerOptions,
    voucherPaymentOptions,
    voucherOriginOptions,
    voucherColumns,
  };
}

export type SalesManagementController = ReturnType<typeof useSalesManagement>;
