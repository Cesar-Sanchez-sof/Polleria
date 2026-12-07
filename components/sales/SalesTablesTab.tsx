"use client";

import { Card } from "@/components/ui/card";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import {
  Plus,
  Eye,
  Users,
  Loader2,
  ChefHat,
  Receipt,
  Smartphone,
  Clock,
  AlertCircle,
  XCircle,
} from "lucide-react";

import { formatCurrency } from "@/lib/services/sales/tables.service";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesTablesTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    setActiveTab,
    summary,
    tableFilter,
    setTableFilter,
    setViewOrderModal,
    cashSessionState,
    cashChecked,
    setOpenCashModal,
    filteredTables,
    openTakeTableOrder,
    openEditOrder,
    changeKitchenStatus,
    openCancelModal,
    goToCounterPayment,
    openWaiterPayment,
  } = controller;
  if (activeTab !== "tables") return null;
  return (
        <main
          data-testid="sales-tables-main"
          data-cash-checked={cashChecked ? "true" : "false"}
          data-cash-opened={cashSessionState.isOpened ? "true" : "false"}
          className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5"
        >
          {/* Mientras se consulta el estado de la caja no se asume cerrada */}
          {!cashChecked && (
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex items-center gap-2 text-xs text-slate-600 shadow-2xs">
              <Loader2 className="w-4 h-4 animate-spin text-slate-500 shrink-0" />
              <span>
                <strong>Verificando caja:</strong> comprobando si el turno de
                caja está abierto...
              </span>
            </div>
          )}
          {/* Alerta si la caja está cerrada */}
          {cashChecked && !cashSessionState.isOpened && (
            <div className="p-3 bg-amber-50/90 border border-amber-300 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs text-amber-900 shadow-2xs">
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                <span>
                  <strong>Caja Cerrada:</strong> Debe aperturar el turno de caja
                  antes de poder abrir comandas y tomar pedidos.
                </span>
              </div>
              <Button
                size="sm"
                onClick={() => {
                  setActiveTab("cashier");
                  setOpenCashModal(true);
                }}
                className="bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs h-7 rounded-lg shadow-xs cursor-pointer shrink-0 self-end sm:self-auto"
              >
                Abrir Caja Ahora
              </Button>
            </div>
          )}

          {/* Barra de Filtros y Leyenda */}
          <Card className="bg-white rounded-xl shadow-xs border border-slate-200 p-3 sm:p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-xs font-bold text-slate-700 mr-1">
                Filtrar Salón:
              </span>
              <Button
                size="sm"
                variant={tableFilter === "todas" ? "default" : "outline"}
                onClick={() => setTableFilter("todas")}
                className={`text-xs font-bold h-8 rounded-lg cursor-pointer ${
                  tableFilter === "todas"
                    ? "bg-red-700 hover:bg-red-800 text-white"
                    : ""
                }`}
              >
                Todas ({summary.total})
              </Button>
              <Button
                size="sm"
                variant={tableFilter === "disponibles" ? "default" : "outline"}
                onClick={() => setTableFilter("disponibles")}
                className={`text-xs font-bold h-8 rounded-lg cursor-pointer ${
                  tableFilter === "disponibles"
                    ? "bg-red-700 hover:bg-red-800 text-white"
                    : ""
                }`}
              >
                Disponibles ({summary.available})
              </Button>
              <Button
                size="sm"
                variant={tableFilter === "ocupadas" ? "default" : "outline"}
                onClick={() => setTableFilter("ocupadas")}
                className={`text-xs font-bold h-8 rounded-lg cursor-pointer ${
                  tableFilter === "ocupadas"
                    ? "bg-red-700 hover:bg-red-800 text-white"
                    : ""
                }`}
              >
                Ocupadas ({summary.occupied})
              </Button>
            </div>

            <div className="flex items-center gap-2 sm:gap-3 text-xs flex-wrap">
              <span className="font-bold text-slate-500">Cocina:</span>
              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-blue-700 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-200">
                <span className="w-1.5 h-1.5 rounded-full bg-blue-600"></span>{" "}
                Recibido
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-spin"></span>{" "}
                Preparando
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-600"></span>{" "}
                Servido
              </span>
            </div>
          </Card>

          {/* Grid Responsivo de Mesas */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {filteredTables.map((table) => {
              const hasOrder = table.occupied && table.activeOrder;
              const order = table.activeOrder;

              return (
                <Card
                  key={table.id}
                  data-testid={`mesa-${table.number}`}
                  className={`rounded-2xl transition-all duration-200 overflow-hidden flex flex-col justify-between ${
                    table.occupied
                      ? "border-red-200 bg-white shadow-sm ring-1 ring-red-100"
                      : "border-slate-200 bg-white hover:border-emerald-300 hover:shadow-md cursor-pointer"
                  }`}
                >
                  <div>
                    {/* Cabecera de la Mesa */}
                    <div
                      className={`p-3.5 flex items-center justify-between gap-2 flex-wrap border-b ${
                        table.occupied
                          ? "bg-red-50/80 dark:bg-red-900/50 border-red-100"
                          : "bg-emerald-50/50 dark:bg-emerald-900/50 border-slate-100"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-3 h-3 rounded-full ${
                            table.occupied
                              ? "bg-red-600 animate-pulse"
                              : "bg-emerald-500"
                          }`}
                        />
                        <h3 className="font-bold text-sm sm:text-base text-slate-900">
                          Mesa {table.number}
                        </h3>
                        {hasOrder &&
                          order?.tableNotes?.includes("Mesas unidas:") && (
                            <Badge className="bg-amber-100 text-amber-900 border-amber-300 text-[10px] font-bold">
                              {/\[Mesas unidas:\s*([^\]]+)\]/i
                                .exec(order.tableNotes)?.[0]
                                ?.replaceAll("[", "")
                                .replaceAll("]", "") ?? "Mesas unidas"}
                            </Badge>
                          )}
                        {hasOrder &&
                          (order?.isAnnexed ||
                            order?.tableNotes?.includes("Anexa a Mesa")) && (
                            <Badge className="bg-purple-100 text-purple-900 border-purple-300 text-[10px] font-bold">
                              {/\[Anexa a Mesa\s*\d+\]/i
                                .exec(order.tableNotes)?.[0]
                                ?.replaceAll("[", "")
                                .replaceAll("]", "") ?? "Mesa Anexa"}
                            </Badge>
                          )}
                      </div>

                      <div className="flex items-center gap-1.5">
                        <Badge
                          variant="secondary"
                          className="bg-white/80 text-[10px] font-semibold text-slate-600 border border-slate-200"
                        >
                          <Users className="w-3 h-3 mr-1 text-slate-400" />
                          Aforo {table.capacity}
                        </Badge>
                        <Badge
                          className={`text-[10px] font-bold border-none ${
                            table.occupied
                              ? "bg-red-600 text-white"
                              : "bg-emerald-600 text-white"
                          }`}
                        >
                          {table.occupied ? "Ocupada" : "Libre"}
                        </Badge>
                      </div>
                    </div>

                    {/* Cuerpo de la Mesa */}
                    <div className="p-3.5">
                      {hasOrder && order ? (
                        <div className="flex flex-col gap-2.5">
                          {/* Meta del pedido */}
                          <div className="flex items-center justify-between text-xs text-slate-500">
                            <span className="font-mono font-semibold text-slate-700">
                              {order.code}
                            </span>
                            <span className="flex items-center gap-1 text-[11px]">
                              <Clock className="w-3 h-3 text-slate-400" />
                              {new Date(order.orderedAt).toLocaleTimeString(
                                "es-PE",
                                {
                                  hour: "2-digit",
                                  minute: "2-digit",
                                },
                              )}
                            </span>
                          </div>

                          {/* Estado de cocina interactivo */}
                          <div className="flex items-center justify-between bg-slate-50 p-2 rounded-xl border border-slate-200/80">
                            <div className="flex items-center gap-1.5">
                              <ChefHat className="w-4 h-4 text-slate-500" />
                              <span className="text-xs font-semibold text-slate-700">
                                Cocina:
                              </span>
                            </div>
                            <div className="flex items-center gap-1">
                              {order.status === "Received" && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    changeKitchenStatus(order.id, "Preparing")
                                  }
                                  className="bg-blue-100 hover:bg-blue-200 text-blue-800 text-[11px] font-bold px-2 py-0.5 rounded-full transition-colors cursor-pointer"
                                  title="Pasar a Preparando"
                                >
                                  Recibido → Iniciar
                                </button>
                              )}
                              {order.status === "Preparing" && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    changeKitchenStatus(order.id, "Served")
                                  }
                                  className="bg-amber-100 hover:bg-amber-200 text-amber-900 text-[11px] font-bold px-2 py-0.5 rounded-full transition-colors cursor-pointer"
                                  title="Marcar como Servido"
                                >
                                  Preparando → Servir
                                </button>
                              )}
                              {order.status === "Served" && (
                                <span className="bg-emerald-100 text-emerald-800 text-[11px] font-bold px-2 py-0.5 rounded-full">
                                  ✓ Servido en Mesa
                                </span>
                              )}
                            </div>
                          </div>

                          {/* Observación de la mesa */}
                          {order.tableNotes && (
                            <p className="text-[11px] text-amber-800 bg-amber-50 px-2 py-1 rounded-lg border border-amber-200/60 italic line-clamp-1">
                              💬 &quot;{order.tableNotes}&quot;
                            </p>
                          )}

                          {/* Detalle rápido de platos */}
                          <div className="bg-slate-50 rounded-xl p-2.5 max-h-36 overflow-y-auto border border-slate-100 flex flex-col gap-1">
                            {order.items.map((item) => (
                              <div
                                key={`${order.id}-${item.productId ?? item.name}-${item.quantity}`}
                                className="flex items-center justify-between text-xs text-slate-700 py-0.5 border-b border-slate-200/50 last:border-none"
                              >
                                <span className="line-clamp-1 flex-1 pr-1">
                                  <strong className="text-red-700 mr-1.5 font-mono">
                                    {item.quantity}x
                                  </strong>
                                  {item.name}
                                  {item.notes && (
                                    <span className="text-[10px] text-amber-700 italic ml-1">
                                      ({item.notes})
                                    </span>
                                  )}
                                </span>
                                <span className="font-semibold shrink-0 ml-1">
                                  S/ {item.subtotal.toFixed(2)}
                                </span>
                              </div>
                            ))}
                          </div>

                          {/* Total Consumido */}
                          <div className="flex items-center justify-between pt-1 border-t border-slate-100">
                            <span className="text-xs font-bold text-slate-600">
                              Total Cuenta:
                            </span>
                            <span className="text-base font-extrabold text-red-700">
                              {formatCurrency(order.total)}
                            </span>
                          </div>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => openTakeTableOrder(table)}
                          className="w-full py-8 flex flex-col items-center justify-center gap-2 text-slate-400 hover:text-emerald-700 transition-colors cursor-pointer"
                        >
                          <div className="w-12 h-12 rounded-2xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                            <Plus className="w-6 h-6" />
                          </div>
                          <span className="text-xs font-bold text-slate-600">
                            Mesa Disponible
                          </span>
                          <span className="text-[11px] text-slate-400">
                            Toca para tomar comanda
                          </span>
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Botones de Acción al pie de la tarjeta */}
                  <div className="p-3 border-t border-slate-100 bg-slate-50/50 dark:bg-slate-800/50 flex flex-col gap-2">
                    {table.occupied && order ? (
                      <>
                        {/* Botón principal: Adicionar / Agregar más platos al pedido */}
                        <Button
                          onClick={() =>
                            openEditOrder({
                              id: order.id,
                              tableNote: order.tableNotes,
                              items: order.items,
                              orderType: "Mesa",
                              status: order.status,
                              table: { id: table.id, number: table.number },
                            })
                          }
                          className="w-full bg-red-700 hover:bg-red-800 text-white font-bold text-xs h-9 rounded-xl flex items-center justify-center gap-1.5 shadow-xs cursor-pointer"
                        >
                          <Plus className="w-4 h-4" />
                          <span>+ Adicionar / Agregar Platos</span>
                        </Button>

                        {/* Botón para Cobro Móvil desde el Mozo */}
                        <Button
                          onClick={() =>
                            openWaiterPayment({
                              id: order.id,
                              orderTableId: order.orderTableId,
                              code: order.code,
                              orderType: "Mesa",
                              orderedAt: order.orderedAt,
                              status: order.status,
                              table: { id: table.id, number: table.number },
                              notes: order.tableNotes,
                              items: order.items,
                              total: order.total,
                              editable: order.editable,
                            })
                          }
                          className="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs h-9 rounded-xl flex items-center justify-center gap-1.5 shadow-xs cursor-pointer"
                        >
                          <Smartphone className="w-4 h-4" />
                          <span>Cobrar en Mesa (Mozo)</span>
                        </Button>

                        <div className="grid grid-cols-2 gap-2">
                          {/* Ver Detalle Completo de la Comanda */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() =>
                              setViewOrderModal({
                                open: true,
                                order: {
                                  id: order.id,
                                  orderTableId: order.orderTableId,
                                  code: order.code,
                                  orderType: "Mesa",
                                  orderedAt: order.orderedAt,
                                  status: order.status,
                                  table: { id: table.id, number: table.number },
                                  notes: order.tableNotes,
                                  items: order.items,
                                  total: order.total,
                                  editable: order.editable,
                                },
                                tableName: `Mesa ${table.number}`,
                              })
                            }
                            className="text-xs font-semibold h-8 rounded-lg border-slate-300 text-slate-700 hover:bg-slate-100 cursor-pointer"
                          >
                            <Eye className="w-3.5 h-3.5 mr-1 text-slate-500" />
                            Ver Detalle
                          </Button>

                          {/* Enviar a Cobro en Ventanilla */}
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() =>
                              goToCounterPayment(
                                {
                                  id: order.id,
                                  orderTableId: order.orderTableId,
                                  code: order.code,
                                  orderType: "Mesa",
                                  orderedAt: order.orderedAt,
                                  status: order.status,
                                  table: { id: table.id, number: table.number },
                                  notes: order.tableNotes,
                                  items: order.items,
                                  total: order.total,
                                  editable: order.editable,
                                },
                                `Mesa ${table.number}`,
                              )
                            }
                            className="text-xs font-semibold h-8 rounded-lg border-slate-300 text-slate-700 hover:bg-slate-100 cursor-pointer"
                          >
                            <Receipt className="w-3.5 h-3.5 mr-1 text-slate-500" />
                            A Ventanilla
                          </Button>
                        </div>

                        {/* Cancelar Comanda con trazabilidad */}
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() =>
                            openCancelModal({
                              id: order.id,
                              orderTableId: order.orderTableId,
                              code: order.code,
                              orderType: "Mesa",
                              orderedAt: order.orderedAt,
                              status: order.status,
                              table: { id: table.id, number: table.number },
                              notes: order.tableNotes,
                              items: order.items,
                              total: order.total,
                              editable: order.editable,
                            })
                          }
                          className="w-full text-[11px] font-semibold h-7 rounded-lg text-rose-600 hover:text-rose-700 hover:bg-rose-50 cursor-pointer"
                        >
                          <XCircle className="w-3.5 h-3.5 mr-1 text-rose-500" />
                          Cancelar Comanda
                        </Button>
                      </>
                    ) : (
                      <Button
                        data-testid={`tomar-pedido-mesa-${table.number}`}
                        onClick={() => openTakeTableOrder(table)}
                        className="w-full bg-red-700 hover:bg-red-800 text-white font-bold text-xs h-8 rounded-xl flex items-center justify-center gap-1 shadow-xs cursor-pointer"
                      >
                        <Plus className="w-4 h-4" />
                        <span>Tomar Pedido</span>
                      </Button>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        </main>
  );
}
