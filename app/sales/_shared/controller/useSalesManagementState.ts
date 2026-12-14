"use client";

import { useRouter, useSearchParams } from "next/navigation";

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { useRealtimeEvents } from "@/hooks/useRealtimeEvents";
import { getCashSessionStatus } from "@/lib/services/sales/cash-register.service";
import {
  type CustomerItem,
  type DailySalesSummary,
  type IssuedVoucher,
  listCustomers,
  listDailySales,
  listOrders,
  listPaymentMethods as listPaymentTypes,
  listProducts,
  listTables,
  type MenuProduct,
  type OrderSummary,
  type PaymentMethodItem,
  type TableItem,
  type TablesSummary,
} from "@/lib/services/sales/tables.service";
import { playAlertSound } from "@/lib/utils/alert-sound";
import { findDrinkReminders, isOwnOrder, type ReminderOrder } from "@/lib/utils/waiter-alerts";
import {
  getErrorMessage,
  isRecord,
  isSalesRestaurantConfig,
  keyedVoucherItems,
  SALES_TABS,
  type SalesRestaurantConfig,
  type TabType,
} from "./salesManagementUtils";
import { useCashierState } from "./useCashierState";
import { useCustomerFormState } from "./useCustomerFormState";
import { useOrderUiState } from "./useOrderUiState";
import { useWaiterPaymentState } from "./useWaiterPaymentState";

export function useSalesManagementState() {
  const searchParams = useSearchParams();
  const router = useRouter();
  // Pestaña principal del módulo de ventas
  const [activeTab, setActiveTab] = useState<TabType>("tables");
  const [filtersOpen, setFiltersOpen] = useState(false);
  // Los tabs se agrupan igual que el menú: Salón (mesas, bebidas, listos, no cobrados) vs. Caja (ventanilla, clientes, facturas).
  const isSalonTab = (["tables", "drinks", "kitchen", "payments"] as TabType[]).includes(activeTab);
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
  const [restaurantConfig, setRestaurantConfig] = useState<SalesRestaurantConfig | null>(null);
  // Filtro de mesas
  const [tableFilter, setTableFilter] = useState<"todas" | "disponibles" | "ocupadas">("todas");
  // Filtro de fecha para ventas diarias
  const [salesDateFilter, setSalesDateFilter] = useState<string>("hoy");
  // Búsqueda de clientes
  const [customerSearch, setCustomerSearch] = useState<string>("");
  const [customerDocumentFilter, setCustomerDocumentFilter] = useState<"todos" | "dni" | "ruc">(
    "todos",
  );
  const [customerTypeFilter, setCustomerTypeFilter] = useState<"todos" | "Natural" | "Legal">(
    "todos",
  );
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
  const [counterTypeFilter, setCounterTypeFilter] = useState<"todos" | "Mesa" | "Llevar">("todos");
  // Estados para vista de Pedidos Listos (Meseros / Despacho)
  const [readySearch, setReadySearch] = useState<string>("");
  const [readyFilter, setReadyFilter] = useState<"todos" | "mesas" | "llevar">("todos");
  const [readyStatusMode, setReadyStatusMode] = useState<"solo-listos" | "todos-activos">(
    "solo-listos",
  );
  const [deliveredOrderIds, setDeliveredOrderIds] = useState<Set<number>>(new Set());
  const cashierState = useCashierState();
  const { setCashSessionState, setCashChecked } = cashierState;
  // Carga general de datos desde la API
  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      fetch("/api/settings/restaurant")
        .then((r) => (r.ok ? r.json() : null))
        .then((response: unknown) => {
          if (isRecord(response) && isSalesRestaurantConfig(response.data)) {
            setRestaurantConfig(response.data);
          }
        })
        .catch(() => null);
      const [tablesRes, takeoutRes, ordersRes, productsRes, typesRes, customersRes, salesRes] =
        await Promise.all([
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
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al conectar con la base de datos."));
    } finally {
      setCashChecked(true);
      setLoading(false);
    }
  }, [salesDateFilter, setCashChecked, setCashSessionState]);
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
        toast.success(`Platos listos en cocina para Comanda #${payload?.orderId || ""}`);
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
      toast.success(`Pago registrado: ${payload?.voucherCode || ""} (S/ ${payload?.total || ""})`);
    },
  });
  const orderUiState = useOrderUiState();
  const waiterState = useWaiterPaymentState();
  const customerFormState = useCustomerFormState();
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
        throw new Error(json.error || "No se pudo obtener información del documento.");
      }
      const data = json.data;
      if (destination === "caja") {
        cashierState.setCustomerName(data.businessName || data.fullName);
        toast.success(`Datos RENIEC/SUNAT: ${data.businessName || data.fullName}`);
      } else if (destination === "mozo") {
        waiterState.setWaiterCustomerName(data.businessName || data.fullName);
        toast.success(`Datos RENIEC/SUNAT: ${data.businessName || data.fullName}`);
      } else {
        if (type === "dni") {
          customerFormState.setNewCustomerName(data.names || data.fullName);
          const lastNames =
            [data.paternalLastName, data.maternalLastName].filter(Boolean).join(" ") ||
            data.lastNames ||
            data.paternalLastName ||
            "";
          customerFormState.setNewCustomerLastName(lastNames);
        } else {
          customerFormState.setNewCustomerName(data.businessName || data.fullName);
        }
        toast.success(`Datos encontrados: ${data.businessName || data.fullName}`);
      }
    } catch (err: unknown) {
      toast.error(getErrorMessage(err, "Error al consultar documento."));
    } finally {
      setLookingUpDoc(false);
    }
  };
  // ---------------------------------------------------------------------------
  // ESTADO TICKET IMPRIMIBLE (80MM TÉRMICO)
  // ---------------------------------------------------------------------------
  const [ticketModalOpen, setTicketModalOpen] = useState<boolean>(false);
  const [yapeProofModalOpen, setYapeProofModalOpen] = useState<boolean>(false);
  const [issuedVoucher, setIssuedVoucher] = useState<IssuedVoucher | null>(null);
  const issuedVoucherItems = keyedVoucherItems(issuedVoucher?.items ?? []);
  // ---------------------------------------------------------------------------
  // FILTRADOS Y CÁLCULOS
  // ---------------------------------------------------------------------------
  return {
    ...orderUiState,
    ...cashierState,
    ...waiterState,
    ...customerFormState,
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
    lookingUpDoc,
    setLookingUpDoc,
    lookupIdentityDocument,
    ticketModalOpen,
    setTicketModalOpen,
    yapeProofModalOpen,
    setYapeProofModalOpen,
    issuedVoucher,
    setIssuedVoucher,
    issuedVoucherItems,
  };
}

export type SalesManagementState = ReturnType<typeof useSalesManagementState>;
