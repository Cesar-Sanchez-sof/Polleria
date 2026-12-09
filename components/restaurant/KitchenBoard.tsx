"use client";

import {
  SegmentedTabs,
  type SegmentedTabItem,
} from "@/components/shared/SegmentedTabs";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Clock,
  Flame,
  Inbox,
  ListOrdered,
  RefreshCw,
  ShoppingBag,
  Utensils,
} from "lucide-react";
import { createPortal } from "react-dom";
import { toast } from "sonner";
import { StatCard } from "@/components/shared/StatCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  listOrders,
  updateOrderStatus,
  type OrderSummary,
} from "@/lib/services/sales/tables.service";
import { isBeverage } from "@/lib/utils/product-category";

type KitchenFilter = "todos" | "Received" | "Preparing" | "Ready" | "Served";
type KitchenStatus = "Received" | "Preparing" | "Ready" | "Served";

const STATUS_ORDER: Record<KitchenStatus, number> = {
  Received: 1,
  Preparing: 2,
  Ready: 3,
  Served: 4,
};

const STATUS_LABEL: Record<KitchenStatus, string> = {
  Received: "recibido",
  Preparing: "preparando",
  Ready: "listo para servir",
  Served: "servido",
};

function formatOrderTime(iso: string): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleTimeString("es-PE", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function nextKitchenStatus(status: string): KitchenStatus | null {
  if (status === "Received") return "Preparing";
  if (status === "Preparing") return "Ready";
  return null;
}

interface KitchenBoardProps {
  /** Muestra el reloj y botón de refresco en la barra superior del panel. */
  showToolbar?: boolean;
  /** Si se indica, el reloj y el refresco se dibujan ahí (p. ej. en el encabezado del módulo). */
  toolbarSlot?: HTMLElement | null;
  onRefreshReady?: (refresh: () => Promise<void>) => void;
  onLoadingChange?: (loading: boolean) => void;
}

export function KitchenBoard({
  showToolbar = true,
  toolbarSlot,
  onRefreshReady,
  onLoadingChange,
}: KitchenBoardProps) {
  const [orders, setOrders] = useState<OrderSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<KitchenFilter>("todos");
  const [excludeBeverages, setExcludeBeverages] = useState(true);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  const loadOrders = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const data = await listOrders({ status: "activos" });
      setOrders(
        data.filter((order) =>
          ["Received", "Preparing", "Ready", "Served"].includes(order.status),
        ),
      );
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "No se pudo cargar la cocina.";
      if (!silent) toast.error(message);
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    onRefreshReady?.(() => loadOrders());
  }, [loadOrders, onRefreshReady]);

  useEffect(() => {
    onLoadingChange?.(loading);
  }, [loading, onLoadingChange]);

  useEffect(() => {
    void loadOrders();
    const poll = setInterval(() => void loadOrders(true), 5000);
    return () => clearInterval(poll);
  }, [loadOrders]);

  const kitchenOrders = useMemo(() => {
    if (!excludeBeverages) return orders;
    return orders.filter((order) =>
      order.items.some((it) => !isBeverage(it.name)),
    );
  }, [orders, excludeBeverages]);

  const stats = useMemo(
    () => ({
      total: kitchenOrders.length,
      received: kitchenOrders.filter((o) => o.status === "Received").length,
      preparing: kitchenOrders.filter((o) => o.status === "Preparing").length,
      ready: kitchenOrders.filter((o) => o.status === "Ready").length,
      served: kitchenOrders.filter((o) => o.status === "Served").length,
    }),
    [kitchenOrders],
  );

  const filteredOrders = useMemo(() => {
    const list =
      filter === "todos"
        ? [...kitchenOrders]
        : kitchenOrders.filter((order) => order.status === filter);
    return list.sort(
      (a, b) =>
        (STATUS_ORDER[a.status as KitchenStatus] ?? 99) -
        (STATUS_ORDER[b.status as KitchenStatus] ?? 99),
    );
  }, [kitchenOrders, filter]);

  const advanceOrder = async (order: OrderSummary) => {
    const next = nextKitchenStatus(order.status);
    if (!next) return;
    try {
      setUpdatingId(order.id);
      await updateOrderStatus(order.id, next);
      toast.success(
        `Pedido #${order.code || order.id} → ${STATUS_LABEL[next]}`,
      );
      await loadOrders(true);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "No se pudo actualizar el estado.";
      toast.error(message);
    } finally {
      setUpdatingId(null);
    }
  };

  const filters: SegmentedTabItem<KitchenFilter>[] = [
    { value: "todos", label: "Todos", tone: "brand" },
    { value: "Received", label: "Recibidos", tone: "info" },
    { value: "Preparing", label: "En preparación", tone: "warning" },
    { value: "Ready", label: "Listos para servir", tone: "purple" },
    { value: "Served", label: "Servidos", tone: "cyan" },
  ];

  const toolbar = (
    <>
      <div className="hidden sm:flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 dark:border-slate-700 dark:bg-slate-800/80">
        <span className="relative flex h-2.5 w-2.5">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
          <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-500" />
        </span>
        <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
          Auto-refresco activo
        </span>
      </div>
      <div className="flex items-center gap-2">
        {!toolbarSlot && (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 gap-1.5 text-xs cursor-pointer"
            onClick={() => void loadOrders()}
            disabled={loading}
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`}
            />
            Actualizar
          </Button>
        )}
      </div>
    </>
  );

  return (
    <div className="flex flex-col gap-5 w-full min-w-0">
      {!toolbarSlot && showToolbar && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          {toolbar}
        </div>
      )}
      {toolbarSlot && createPortal(toolbar, toolbarSlot)}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <StatCard
          enableGradient={false}
          enableHover={false}
          tone="neutral"
          icon={<ListOrdered />}
          label="Total comandas"
          value={stats.total}
        />
        <StatCard
          enableGradient={false}
          enableHover={false}
          tone="blue"
          icon={<Inbox />}
          label="1. Recibido (nuevos)"
          value={stats.received}
        />
        <StatCard
          enableGradient={false}
          enableHover={false}
          tone="amber"
          icon={<Flame className="animate-spin" />}
          label="2. En preparación"
          value={stats.preparing}
        />
        <StatCard
          enableGradient={false}
          enableHover={false}
          tone="purple"
          icon={<BellRing />}
          label="3. Listo para servir"
          value={stats.ready}
        />
        <StatCard
          enableGradient={false}
          enableHover={false}
          tone="cyan"
          icon={<CheckCircle2 />}
          label="4. Servido"
          value={stats.served}
        />
      </div>

      <div className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-700/80 dark:bg-slate-900 sm:p-5">
        <div className="flex flex-col gap-3 border-b border-slate-200 pb-3 dark:border-slate-700/80 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2">
            <ListOrdered className="h-5 w-5 text-red-700 dark:text-rose-400" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-slate-100">
              Lista de pedidos
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setExcludeBeverages(!excludeBeverages)}
              className={`rounded-lg px-2.5 py-1 text-xs font-bold cursor-pointer transition border flex items-center gap-1.5 ${
                excludeBeverages
                  ? "bg-amber-50 text-amber-900 border-amber-300 hover:bg-amber-100 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-200 dark:hover:bg-amber-500/25"
                  : "bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-200 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              }`}
              title="Alternar filtro de bebidas"
            >
              <span>
                {excludeBeverages
                  ? "🔥 Solo Cocina (Sin bebidas)"
                  : "📋 Todas las Líneas"}
              </span>
            </button>
            <div className="mx-1 hidden h-4 w-px bg-slate-300 dark:bg-slate-700 sm:block" />
            <SegmentedTabs
              ariaLabel="Filtrar por estado"
              value={filter}
              onValueChange={setFilter}
              className="max-w-full overflow-x-auto"
              items={filters}
            />
          </div>
        </div>

        <div className="w-full overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-700/80 dark:bg-slate-900">
          <table className="w-full min-w-[960px] border-collapse text-left">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:border-slate-700 dark:bg-slate-950/70 dark:text-slate-300">
                <th className="w-28 px-4 py-3">Nº pedido</th>
                <th className="w-36 px-4 py-3">Ubicación</th>
                <th className="w-28 px-4 py-3">Hora</th>
                <th className="px-4 py-3">Platos y observaciones</th>
                <th className="w-36 px-4 py-3 text-center">Estado</th>
                <th className="w-52 px-4 py-3 text-center">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs dark:divide-slate-700/70">
              {loading && orders.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-slate-400">
                    Cargando comandas…
                  </td>
                </tr>
              ) : filteredOrders.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-slate-500 dark:text-slate-400">
                    <CheckCircle2 className="mx-auto mb-2 h-8 w-8 text-slate-300 dark:text-slate-600" />
                    <p className="text-xs font-bold">
                      No hay pedidos en este estado.
                    </p>
                    <p className="text-[11px] text-slate-400 dark:text-slate-500">
                      La cocina está al día.
                    </p>
                  </td>
                </tr>
              ) : (
                filteredOrders.map((order) => {
                  const next = nextKitchenStatus(order.status);
                  return (
                    <tr
                      key={order.id}
                      className={`transition-colors hover:bg-slate-50 dark:text-slate-100 dark:hover:bg-slate-800 ${
                        order.status === "Received" ? "bg-blue-50/20 dark:bg-blue-950/30" : "dark:bg-slate-900"
                      }`}
                    >
                      <td className="px-4 py-3 font-mono text-sm font-bold text-red-700 dark:text-rose-300">
                        #{order.code || order.id}
                      </td>
                      <td className="px-4 py-3">
                        {order.orderType === "Llevar" ? (
                          <Badge className="gap-1 border-amber-200 bg-amber-100 text-amber-900 hover:bg-amber-100 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-200 dark:hover:bg-amber-500/20">
                            <ShoppingBag className="h-3 w-3" />
                            Para llevar
                          </Badge>
                        ) : (
                          <Badge className="gap-1 border-red-200 bg-red-50 text-red-800 hover:bg-red-50 dark:border-rose-500/40 dark:bg-rose-500/15 dark:text-rose-200 dark:hover:bg-rose-500/20">
                            <Utensils className="h-3 w-3" />
                            Mesa {order.table?.number ?? "—"}
                          </Badge>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono tabular-nums text-slate-800 dark:text-slate-200">
                        <span className="inline-flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5 text-slate-400 dark:text-slate-500" />
                          {formatOrderTime(order.orderedAt)}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-col gap-1.5">
                          {order.items
                            .filter(
                              (item) =>
                                !excludeBeverages || !isBeverage(item.name),
                            )
                            .map((item, idx) => (
                              <div
                                key={`${order.id}-${item.productId}-${idx}`}
                                className="flex flex-col"
                              >
                                <div className="flex items-center gap-2">
                                  <span className="flex h-5 w-5 items-center justify-center rounded bg-slate-100 font-mono text-[11px] font-bold text-red-700 dark:bg-rose-500/15 dark:text-rose-300">
                                    {item.quantity}x
                                  </span>
                                  <span className="font-bold text-slate-900 dark:text-slate-100">
                                    {item.name}
                                  </span>
                                </div>
                                {item.notes ? (
                                  <div className="ml-7 mt-0.5 inline-flex items-center gap-1 self-start rounded-md border border-amber-300 bg-amber-100/90 px-2 py-0.5 text-[11px] font-bold text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-200">
                                    <AlertTriangle className="h-3 w-3" />
                                    Obs: {item.notes}
                                  </div>
                                ) : null}
                              </div>
                            ))}

                          {excludeBeverages &&
                            order.items.some((item) =>
                              isBeverage(item.name),
                            ) && (
                              <div className="mt-1 flex w-fit items-center gap-1.5 rounded-md border border-blue-200/80 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-800 dark:border-blue-500/40 dark:bg-blue-500/15 dark:text-blue-200">
                                <span>🥤</span>
                                <span>
                                  {order.items
                                    .filter((item) => isBeverage(item.name))
                                    .reduce(
                                      (sum, it) => sum + it.quantity,
                                      0,
                                    )}{" "}
                                  bebida(s) a cargo de mozo
                                </span>
                              </div>
                            )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-center">
                        {order.status === "Received" && (
                          <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-100 px-3 py-1 text-xs font-bold text-blue-800 dark:border-blue-500/40 dark:bg-blue-500/20 dark:text-blue-200">
                            <span className="h-2 w-2 rounded-full bg-blue-600" />
                            recibido
                          </span>
                        )}
                        {order.status === "Preparing" && (
                          <span className="inline-flex animate-pulse items-center gap-1.5 rounded-full border border-amber-200 bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/20 dark:text-amber-200">
                            <span className="h-2 w-2 rounded-full bg-amber-600" />
                            preparando
                          </span>
                        )}
                        {order.status === "Ready" && (
                          <span className="inline-flex items-center gap-1.5 rounded-full border border-purple-200 bg-purple-100 px-3 py-1 text-xs font-bold text-purple-900 dark:border-purple-500/40 dark:bg-purple-500/20 dark:text-purple-200">
                            <span className="h-2 w-2 rounded-full bg-purple-600" />
                            listo para servir
                          </span>
                        )}
                        {order.status === "Served" && (
                          <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-200 bg-cyan-100 px-3 py-1 text-xs font-bold text-cyan-900 dark:border-cyan-500/40 dark:bg-cyan-500/20 dark:text-cyan-200">
                            <span className="h-2 w-2 rounded-full bg-cyan-600" />
                            servido
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-center">
                        {next === "Preparing" && (
                          <Button
                            type="button"
                            size="sm"
                            className="h-9 w-full cursor-pointer gap-1.5 rounded-xl bg-amber-600 text-xs font-bold text-white hover:bg-amber-700 dark:bg-amber-400 dark:text-slate-950 dark:hover:bg-amber-300"
                            disabled={updatingId === order.id}
                            onClick={() => void advanceOrder(order)}
                          >
                            <Flame className="h-3.5 w-3.5" />
                            Avanzar → Preparando
                          </Button>
                        )}
                        {next === "Ready" && (
                          <Button
                            type="button"
                            size="sm"
                            className="h-9 w-full cursor-pointer gap-1.5 rounded-xl bg-purple-600 text-xs font-bold text-white hover:bg-purple-700 dark:bg-purple-500 dark:hover:bg-purple-400"
                            disabled={updatingId === order.id}
                            onClick={() => void advanceOrder(order)}
                          >
                            <BellRing className="h-3.5 w-3.5" />
                            Avanzar → Listo para servir
                          </Button>
                        )}
                        {order.status === "Ready" && (
                          <span className="inline-flex w-full items-center justify-center gap-1 rounded-xl border border-purple-200 bg-purple-50 px-3 py-1.5 text-xs font-bold text-purple-800 dark:border-purple-500/40 dark:bg-purple-500/15 dark:text-purple-200">
                            <BellRing className="h-3.5 w-3.5" />
                            Esperando al mozo
                          </span>
                        )}
                        {order.status === "Served" && (
                          <span className="inline-flex w-full items-center justify-center gap-1 rounded-xl border border-cyan-200 bg-cyan-50 px-3 py-1.5 text-xs font-bold text-cyan-800 dark:border-cyan-500/40 dark:bg-cyan-500/15 dark:text-cyan-200">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Completado
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="flex flex-col gap-2 rounded-xl bg-slate-50 p-3 text-xs text-slate-600 dark:border dark:border-slate-700/70 dark:bg-slate-800/60 dark:text-slate-300 sm:flex-row sm:items-center sm:justify-between">
          <span className="font-medium">
            Flujo: <strong>recibido</strong> → <strong>preparando</strong> →{" "}
            <strong>listo para servir</strong> → <strong>servido</strong> (el
            mozo marca «servido»; sin retroceso).
          </span>
          <span className="font-mono text-[11px] text-slate-400 dark:text-slate-500">
            KDS Pollería
          </span>
        </div>
      </div>
    </div>
  );
}
