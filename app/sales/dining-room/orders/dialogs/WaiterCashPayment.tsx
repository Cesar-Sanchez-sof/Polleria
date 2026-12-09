"use client";

import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Input } from "@/components/ui/input";

export function WaiterCashPayment({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const { waiterPaymentMethod, waiterAmountGiven, setWaiterAmountGiven, waiterChangeDue } =
    controller;
  return (
    <>
      {/* MODO 3: EFECTIVO CON VUELTO RÁPIDO */}
      {waiterPaymentMethod === "efectivo" && (
        <div className="bg-emerald-50/70 border border-emerald-200 p-4 rounded-2xl flex flex-col gap-3">
          <label htmlFor="waiter-amount-given" className="text-xs font-bold text-emerald-950 block">
            Monto entregado por el comensal:
          </label>
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
            <Input
              id="waiter-amount-given"
              type="number"
              step="any"
              placeholder={`Ej: ${waiterPaymentOrder.total.toFixed(2)}`}
              value={waiterAmountGiven}
              onChange={(e) => setWaiterAmountGiven(e.target.value)}
              className="bg-white text-sm h-10 rounded-xl font-bold flex-1"
            />
            <div className="flex flex-wrap gap-1.5 shrink-0">
              {[20, 50, 100, 200].map((b) => (
                <button
                  key={b}
                  type="button"
                  onClick={() => setWaiterAmountGiven(String(b))}
                  className="px-2.5 py-1.5 bg-white border border-emerald-300 hover:bg-emerald-100/70 rounded-lg text-xs font-bold text-emerald-900 cursor-pointer shadow-2xs transition-colors"
                >
                  S/ {b}
                </button>
              ))}
              <button
                type="button"
                onClick={() => setWaiterAmountGiven(waiterPaymentOrder.total.toFixed(2))}
                className="px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold cursor-pointer shadow-2xs transition-colors"
              >
                Exacto
              </button>
            </div>
          </div>

          <div className="flex justify-between items-center p-3 bg-white border border-emerald-200 rounded-xl text-xs mt-1">
            <div>
              <span className="font-bold text-emerald-950 block">Vuelto a devolver:</span>
              <span className="text-[10.5px] text-slate-500">
                Entregado: S/ {Number(waiterAmountGiven || 0).toFixed(2)}
              </span>
            </div>
            <span className="font-extrabold text-emerald-700 text-xl font-mono">
              S/ {waiterChangeDue.toFixed(2)}
            </span>
          </div>
        </div>
      )}
    </>
  );
}
