"use client";

import { ShoppingBag, Utensils } from "lucide-react";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { formatCurrency } from "@/lib/services/sales/tables.service";
import styles from "./PendingAccountsList.module.css";

export function PendingAccountsList({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const { uncollectedPayments, filteredCounterPayments, orderToCharge, selectCounterOrder } =
    controller;
  return (
    <>
      {/* Columna Izquierda: Selección de Comanda a Cobrar */}
      <div className="lg:col-span-5 flex flex-col gap-4">
        <Card className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs">
          <h3 className="text-sm font-bold text-slate-800 mb-3 flex items-center justify-between">
            <span>1. Seleccionar Cuenta a Cobrar</span>
            <Badge variant="outline" className="text-[10px]">
              {uncollectedPayments.length} Pendientes
            </Badge>
          </h3>

          {filteredCounterPayments.length === 0 ? (
            <div className="py-8 text-center text-xs text-slate-400">
              {uncollectedPayments.length === 0
                ? "No hay comandas activas pendientes de cobro."
                : "No hay cuentas que coincidan con los filtros."}
            </div>
          ) : (
            <div className="flex flex-col gap-2 max-h-115 overflow-y-auto pr-1">
              {filteredCounterPayments.map((c) => {
                const isSelected = orderToCharge?.id === c.orderId;
                return (
                  <button
                    type="button"
                    key={`${c.orderId}-${c.identifier}`}
                    data-testid={`cuenta-pendiente-${c.identifier.toLowerCase().replaceAll(/\s+/g, "-")}`}
                    onClick={() => {
                      selectCounterOrder(c.orderObj, c.identifier);
                    }}
                    className={`w-full text-left p-3 rounded-xl border text-xs cursor-pointer transition-all ${
                      isSelected
                        ? "bg-red-50/80 border-red-500 ring-2 ring-red-500/20 shadow-xs"
                        : "bg-slate-50 border-slate-200 hover:border-slate-300 hover:bg-slate-100/70"
                    }`}
                  >
                    <div className="flex items-center justify-between font-bold text-slate-900 mb-1">
                      <span className="flex items-center gap-1.5">
                        {c.type === "Mesa" ? (
                          <Utensils className="w-3.5 h-3.5 text-red-700" />
                        ) : (
                          <ShoppingBag className="w-3.5 h-3.5 text-amber-600" />
                        )}
                        {c.identifier}
                      </span>
                      <span className="text-red-700 font-extrabold text-sm">
                        {formatCurrency(c.total)}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-500 flex justify-between mb-1.5">
                      <span>Comanda {c.code}</span>
                      <span>{c.items.length} productos</span>
                    </div>

                    {/* Vista previa de lo ordenado para control de caja */}
                    <div
                      className={`${styles.productPreview} flex flex-col gap-1 rounded-lg border border-slate-200/60 bg-white/80 p-2`}
                    >
                      {c.items.map((it, index) => (
                        <div
                          key={`${c.orderId}-${it.id ?? `row-${index}`}`}
                          className="flex justify-between items-center text-[11px]"
                        >
                          <span className="truncate pr-2 text-slate-800 dark:text-slate-100">
                            <strong className="mr-1 font-mono text-red-700 dark:text-rose-300">
                              {it.quantity}x
                            </strong>
                            {it.name || ("productName" in it ? it.productName : undefined)}
                            {it.notes && (
                              <span className="ml-1 text-[10px] italic text-amber-700 dark:text-amber-300">
                                ({it.notes})
                              </span>
                            )}
                          </span>
                          <span className="shrink-0 font-semibold text-slate-700 dark:text-slate-200">
                            S/ {it.subtotal.toFixed(2)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
