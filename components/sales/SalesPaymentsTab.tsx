"use client";

import { Card } from "@/components/ui/card";

import { StatCard } from "@/components/shared/StatCard";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import {
  Utensils,
  CheckCircle2,
  ShoppingBag,
  Receipt,
  Smartphone,
  AlertCircle,
  DollarSign,
  XCircle,
} from "lucide-react";

import { formatCurrency } from "@/lib/services/sales/tables.service";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesPaymentsTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    uncollectedPayments,
    totalReceivable,
    openCancelModal,
    goToCounterPayment,
    openWaiterPayment,
  } = controller;
  return (
    <>
      {activeTab === "payments" && (
        <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          {/* Banner de Resumen de Cuentas por Cobrar */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <StatCard
              tone="amber"
              icon={<AlertCircle />}
              label="Pedidos no cobrados"
              value={uncollectedPayments.length}
              unit="Pendientes"
            />
            <StatCard
              tone="brand"
              icon={<DollarSign />}
              label="Importe Total No Realizado"
              value={formatCurrency(totalReceivable)}
            />
          </div>

          {/* Listado de Comandas Pendientes */}
          <Card className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-xs">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 mb-4">
              <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-amber-600" />
                <span>Detalle de Pedidos no cobrados</span>
              </h3>
              <span className="text-xs text-slate-500">
                Actualizado en tiempo real
              </span>
            </div>

            {uncollectedPayments.length === 0 ? (
              <div className="py-12 text-center flex flex-col items-center justify-center gap-2 text-slate-400">
                <CheckCircle2 className="w-12 h-12 text-emerald-500" />
                <span className="text-sm font-bold text-slate-700">
                  ¡Al día! No hay cobros pendientes de realizar
                </span>
                <p className="text-xs text-slate-500">
                  Todas las mesas y pedidos para llevar se encuentran cobrados y
                  cerrados.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {uncollectedPayments.map((charge) => (
                  <Card
                    key={`${charge.orderId}-${charge.identifier}`}
                    className="rounded-xl border border-slate-200 bg-slate-50/50 dark:bg-slate-800/50 p-4 flex flex-col justify-between hover:shadow-md transition-shadow"
                  >
                    <div className="flex flex-col gap-2.5">
                      <div className="flex items-center justify-between">
                        <span className="font-extrabold text-sm text-slate-900 flex items-center gap-1.5">
                          {charge.type === "Mesa" ? (
                            <Utensils className="w-4 h-4 text-red-700" />
                          ) : (
                            <ShoppingBag className="w-4 h-4 text-amber-600" />
                          )}
                          {charge.identifier}
                        </span>
                        <Badge
                          className={`text-[10px] font-bold border-none ${
                            charge.kitchenStatus === "Served"
                              ? "bg-cyan-100 text-cyan-800"
                              : charge.kitchenStatus === "Ready"
                                ? "bg-purple-100 text-purple-800"
                                : charge.kitchenStatus === "Preparing"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-blue-100 text-blue-800"
                          }`}
                        >
                          {charge.kitchenStatus === "Served"
                            ? "Servido"
                            : charge.kitchenStatus === "Ready"
                              ? "Listo para servir"
                              : charge.kitchenStatus === "Preparing"
                                ? "Preparando"
                                : charge.kitchenStatus === "Received"
                                  ? "Recibido"
                                  : charge.kitchenStatus}
                        </Badge>
                      </div>

                      <div className="text-xs text-slate-500 flex items-center justify-between">
                        <span className="font-mono">{charge.code}</span>
                        <span>
                          {new Date(charge.orderedAt).toLocaleTimeString(
                            "es-PE",
                            {
                              hour: "2-digit",
                              minute: "2-digit",
                            },
                          )}
                        </span>
                      </div>

                      {/* Ítems pedidos */}
                      <div className="bg-white p-2.5 rounded-lg border border-slate-200/80 max-h-24 overflow-y-auto text-xs text-slate-700 flex flex-col gap-1">
                        {charge.items.map((it, idx) => (
                          <div key={idx} className="flex justify-between">
                            <span className="line-clamp-1">
                              {it.quantity}x {it.name}
                            </span>
                            <span className="font-semibold ml-2">
                              S/ {it.subtotal.toFixed(2)}
                            </span>
                          </div>
                        ))}
                      </div>

                      <div className="flex items-center justify-between pt-1">
                        <span className="text-xs font-bold text-slate-600">
                          Total a Cobrar:
                        </span>
                        <span className="text-base font-extrabold text-red-700">
                          {formatCurrency(charge.total)}
                        </span>
                      </div>
                    </div>

                    {/* Botones de cobro directo y cancelación */}
                    <div className="flex items-center gap-2 mt-4 pt-3 border-t border-slate-200">
                      {charge.type === "Mesa" && (
                        <Button
                          size="sm"
                          onClick={() => openWaiterPayment(charge.orderObj)}
                          className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold h-8 rounded-lg cursor-pointer"
                        >
                          <Smartphone className="w-3.5 h-3.5 mr-1" />
                          Cobro Mozo
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          goToCounterPayment(charge.orderObj, charge.identifier)
                        }
                        className="flex-1 text-xs font-bold h-8 rounded-lg border-slate-300 hover:bg-slate-100 cursor-pointer"
                      >
                        <Receipt className="w-3.5 h-3.5 mr-1 text-slate-600" />
                        Ventanilla
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => openCancelModal(charge.orderObj)}
                        title="Cancelar comanda"
                        className="text-xs font-bold h-8 px-2 rounded-lg text-rose-600 hover:bg-rose-50 cursor-pointer"
                      >
                        <XCircle className="w-4 h-4" />
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </Card>
        </main>
      )}
    </>
  );
}
