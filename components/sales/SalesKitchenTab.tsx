"use client";

import { Card } from "@/components/ui/card";

import { StatCard } from "@/components/shared/StatCard";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import {
  CheckCircle2,
  Search,
  ShoppingBag,
  Users,
  ChefHat,
  BellRing,
  PackageCheck,
  Flame,
  Check,
  Receipt,
  Smartphone,
  User,
  Clock,
} from "lucide-react";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesKitchenTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    readySearch,
    setReadySearch,
    readyFilter,
    setReadyFilter,
    readyStatusMode,
    setReadyStatusMode,
    deliveredOrderIds,
    readyOrdersForDelivery,
    onlyReadyCount,
    displayedDeliveryOrders,
    toggleDelivered,
    goToCounterPayment,
    openWaiterPayment,
  } = controller;
  return (
    <>
      {activeTab === "kitchen" && (
        <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          {/* Tarjetas resumen de estado de entrega */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4">
            <StatCard
              tone="emerald"
              icon={
                <BellRing
                  className={onlyReadyCount > 0 ? "animate-bounce" : ""}
                />
              }
              label="Listos para Servir"
              value={onlyReadyCount}
              unit={onlyReadyCount === 1 ? "Comanda" : "Comandas"}
            />
            <StatCard
              tone="amber"
              icon={<ChefHat />}
              label="En Cocina (Preparando)"
              value={
                readyOrdersForDelivery.filter(
                  (o) =>
                    o.kitchenStatus === "Preparing" ||
                    o.kitchenStatus === "Received",
                ).length
              }
              unit="Comandas"
            />
            <StatCard
              tone="neutral"
              icon={<PackageCheck />}
              label="Entregados a Mesas"
              value={deliveredOrderIds.size}
              unit="Entregas"
            />
          </div>

          {/* Barra de Filtros y Controles de Despacho */}
          <Card className="p-4 rounded-2xl bg-white border border-slate-200 shadow-xs flex flex-col md:flex-row gap-3 md:items-center justify-between">
            <div className="flex flex-wrap items-center gap-2">
              {/* Filtro: Modo de visualización */}
              <div className="inline-flex rounded-xl bg-slate-100 p-1 border border-slate-200">
                <button
                  type="button"
                  onClick={() => setReadyStatusMode("solo-listos")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer ${
                    readyStatusMode === "solo-listos"
                      ? "bg-white text-emerald-700 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <Flame className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Solo Listos ({onlyReadyCount})</span>
                </button>
                <button
                  type="button"
                  onClick={() => setReadyStatusMode("todos-activos")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer ${
                    readyStatusMode === "todos-activos"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <span>
                    Todos los Activos ({readyOrdersForDelivery.length})
                  </span>
                </button>
              </div>

              {/* Filtro: Tipo de Pedido */}
              <div className="inline-flex rounded-xl bg-slate-100 p-1 border border-slate-200">
                <button
                  type="button"
                  onClick={() => setReadyFilter("todos")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                    readyFilter === "todos"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Todos
                </button>
                <button
                  type="button"
                  onClick={() => setReadyFilter("mesas")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                    readyFilter === "mesas"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Mesas
                </button>
                <button
                  type="button"
                  onClick={() => setReadyFilter("llevar")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all cursor-pointer ${
                    readyFilter === "llevar"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Para Llevar
                </button>
              </div>
            </div>

            {/* Búsqueda */}
            <div className="relative flex-1 sm:w-64">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <Input
                value={readySearch}
                onChange={(e) => setReadySearch(e.target.value)}
                placeholder="Buscar mesa, código o cliente..."
                className="pl-9 h-9 rounded-xl text-xs bg-slate-50 border-slate-200 focus:bg-white"
              />
            </div>
          </Card>

          {/* Listado de tarjetas de entrega */}
          {displayedDeliveryOrders.length === 0 ? (
            <Card className="p-12 text-center rounded-2xl bg-white border border-slate-200 shadow-xs flex flex-col items-center justify-center">
              <div className="w-16 h-16 rounded-2xl bg-emerald-100 text-emerald-600 flex items-center justify-center mb-3">
                <CheckCircle2 className="w-8 h-8" />
              </div>
              <h3 className="text-base font-bold text-slate-900">
                {readyStatusMode === "solo-listos"
                  ? "¡No hay comandas esperando entrega!"
                  : "No se encontraron comandas con los filtros actuales"}
              </h3>
              <p className="text-xs text-slate-500 max-w-md mt-1 mb-4">
                {readyStatusMode === "solo-listos"
                  ? "Todos los platos que la cocina ha terminado han sido entregados a sus mesas o clientes."
                  : "Intenta cambiar el criterio de búsqueda o el tipo de pedido seleccionado."}
              </p>
              {readyStatusMode === "solo-listos" && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setReadyStatusMode("todos-activos")}
                  className="text-xs font-bold rounded-xl border-slate-200 cursor-pointer"
                >
                  Ver todos los pedidos en cocina (
                  {readyOrdersForDelivery.length})
                </Button>
              )}
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {displayedDeliveryOrders.map((order) => {
                const isReady = order.kitchenStatus === "Ready";
                const isDelivered = order.isDelivered;

                return (
                  <Card
                    key={`delivery-${order.type}-${order.orderId}-${order.identifier}`}
                    className={`rounded-2xl border transition-all overflow-hidden flex flex-col ${
                      isReady && !isDelivered
                        ? "border-purple-400 bg-white shadow-md ring-2 ring-purple-500/20"
                        : isDelivered
                          ? "border-slate-200 bg-slate-50/70 opacity-80"
                          : "border-slate-200 bg-white shadow-xs"
                    }`}
                  >
                    {/* Header de la Tarjeta */}
                    <div
                      className={`p-3.5 border-b flex items-center justify-between ${
                        isReady && !isDelivered
                          ? "bg-purple-50/70 border-purple-100"
                          : isDelivered
                            ? "bg-slate-100/70 border-slate-200"
                            : "bg-slate-50 border-slate-200"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        {order.type === "Mesa" ? (
                          <div className="flex items-center gap-1.5">
                            <span className="px-2.5 py-1 rounded-xl text-xs font-black bg-red-700 text-white shadow-xs">
                              {order.identifier}
                            </span>
                          </div>
                        ) : (
                          <div className="flex items-center gap-1.5">
                            <span className="px-2.5 py-1 rounded-xl text-xs font-black bg-blue-600 text-white shadow-xs flex items-center gap-1">
                              <ShoppingBag className="w-3.5 h-3.5" />
                              Para Llevar
                            </span>
                          </div>
                        )}
                        <span className="text-[11px] font-bold text-slate-500">
                          #{order.code}
                        </span>
                      </div>

                      {/* Estado Cocina Badge */}
                      {isDelivered ? (
                        <Badge className="bg-slate-200 text-slate-800 hover:bg-slate-200 font-bold text-[10px] flex items-center gap-1">
                          <Check className="w-3 h-3 text-slate-600" />
                          Entregado
                        </Badge>
                      ) : isReady ? (
                        <Badge className="bg-purple-600 text-white hover:bg-purple-700 font-bold text-[10px] animate-pulse flex items-center gap-1">
                          <Flame className="w-3 h-3" />
                          LISTO PARA SERVIR
                        </Badge>
                      ) : order.kitchenStatus === "Preparing" ? (
                        <Badge className="bg-amber-100 text-amber-800 border-amber-200 hover:bg-amber-100 font-bold text-[10px]">
                          En Cocina
                        </Badge>
                      ) : (
                        <Badge className="bg-slate-100 text-slate-700 border-slate-200 hover:bg-slate-100 font-bold text-[10px]">
                          Recibido
                        </Badge>
                      )}
                    </div>

                    {/* Información Destino / Cliente */}
                    <div className="px-4 pt-3 pb-2 flex items-center justify-between text-xs border-b border-slate-100 bg-white">
                      <div className="flex items-center gap-1.5 font-bold text-slate-800 truncate">
                        {order.type === "Mesa" ? (
                          <>
                            <Users className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                            <span className="truncate">
                              {order.customerOrInfo}
                            </span>
                          </>
                        ) : (
                          <>
                            <User className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                            <span className="text-blue-900 truncate">
                              Cliente: {order.customerOrInfo}
                            </span>
                          </>
                        )}
                      </div>
                      <div className="flex items-center gap-1 text-[11px] text-slate-400 shrink-0 ml-2">
                        <Clock className="w-3 h-3" />
                        <span>
                          {new Date(order.orderedAt).toLocaleTimeString(
                            "es-PE",
                            {
                              hour: "2-digit",
                              minute: "2-digit",
                            },
                          )}
                        </span>
                      </div>
                    </div>

                    {/* Lista de Platos de la Comanda */}
                    <div className="p-4 flex-1 flex flex-col gap-2">
                      <div className="space-y-1.5">
                        {order.items.map((item, idx) => (
                          <div
                            key={`item-${order.orderId}-${idx}`}
                            className="flex items-start justify-between text-xs py-1 px-2 rounded-lg bg-slate-50 border border-slate-100"
                          >
                            <div className="flex-1 pr-2">
                              <span className="font-bold text-slate-900 mr-1.5">
                                {item.quantity}x
                              </span>
                              <span className="text-slate-800 font-medium">
                                {item.name || item.productName}
                              </span>
                              {item.notes && (
                                <p className="text-[10px] text-amber-700 italic mt-0.5 font-medium">
                                  Nota: {item.notes}
                                </p>
                              )}
                            </div>
                            <span className="font-bold text-slate-600 shrink-0 text-[11px]">
                              S/ {(item.quantity * item.unitPrice).toFixed(2)}
                            </span>
                          </div>
                        ))}
                      </div>

                      {order.notes && order.type === "Mesa" && (
                        <p className="text-[11px] text-slate-500 bg-amber-50/60 border border-amber-200/60 p-2 rounded-lg italic mt-1">
                          Nota comanda: {order.notes}
                        </p>
                      )}
                    </div>

                    {/* Pie de Tarjeta con Total y Botones de Acción para Mozo */}
                    <div className="p-3.5 bg-slate-50/80 border-t border-slate-200 mt-auto flex flex-col gap-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-slate-500 uppercase">
                          Total Comanda:
                        </span>
                        <span className="text-base font-black text-slate-900">
                          S/ {order.total.toFixed(2)}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 gap-2 pt-1">
                        {/* Botón 1: Marcar Entregado */}
                        <Button
                          onClick={() =>
                            void toggleDelivered(
                              order.orderId,
                              order.identifier,
                              order.isDelivered,
                            )
                          }
                          size="sm"
                          className={`w-full font-bold text-xs h-9 rounded-xl flex items-center justify-center gap-1.5 cursor-pointer col-span-2 ${
                            isDelivered
                              ? "bg-slate-200 hover:bg-slate-300 text-slate-700"
                              : isReady
                                ? "bg-purple-600 hover:bg-purple-700 text-white shadow-xs"
                                : "bg-slate-800 hover:bg-slate-900 text-white"
                          }`}
                        >
                          {isDelivered ? (
                            <>
                              <Check className="w-4 h-4 text-emerald-600" />
                              <span>Entregado a Mesa (Deshacer)</span>
                            </>
                          ) : (
                            <>
                              <PackageCheck className="w-4 h-4" />
                              <span>Marcar como Entregado</span>
                            </>
                          )}
                        </Button>

                        {/* Botón 2: Cobro Mozo Móvil */}
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => openWaiterPayment(order.orderObj)}
                          className="w-full bg-white hover:bg-red-50 hover:text-red-700 hover:border-red-300 border-slate-200 text-slate-700 font-bold text-xs h-8 rounded-xl flex items-center justify-center gap-1 cursor-pointer"
                        >
                          <Smartphone className="w-3.5 h-3.5 text-red-600" />
                          <span>Cobro Mozo</span>
                        </Button>

                        {/* Botón 3: Enviar a Ventanilla / Caja */}
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() =>
                            goToCounterPayment(order.orderObj, order.identifier)
                          }
                          className="w-full bg-white hover:bg-slate-100 border-slate-200 text-slate-700 font-bold text-xs h-8 rounded-xl flex items-center justify-center gap-1 cursor-pointer"
                        >
                          <Receipt className="w-3.5 h-3.5 text-blue-600" />
                          <span>Ir a Caja</span>
                        </Button>
                      </div>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </main>
      )}
    </>
  );
}
