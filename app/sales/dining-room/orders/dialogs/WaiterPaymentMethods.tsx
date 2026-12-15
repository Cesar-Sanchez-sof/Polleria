"use client";

import { Banknote, CircleDollarSign, CreditCard, QrCode } from "lucide-react";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { WaiterCashPayment } from "./WaiterCashPayment";
import { WaiterMixedPayment } from "./WaiterMixedPayment";
import { WaiterPosPayment } from "./WaiterPosPayment";
import { WaiterYapePayment } from "./WaiterYapePayment";

export function WaiterPaymentMethods({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const { waiterPaymentMethod, setWaiterPaymentMethod } = controller;
  return (
    <>
      {/* ========================================================= */}
      {/* COLUMNA DERECHA: MEDIOS DE PAGO & TERMINAL INTERACTIVO */}
      {/* ========================================================= */}
      <div className="md:col-span-7 flex flex-col gap-3.5">
        {/* Selector de Método de Cobro Móvil */}
        <div>
          <span className="text-xs font-bold text-slate-700 block mb-1.5">
            Selecciona Medio de Pago en Mesa:
          </span>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <button
              type="button"
              onClick={() => setWaiterPaymentMethod("pos")}
              className={`p-3 rounded-xl border flex flex-col items-center justify-center gap-1.5 text-xs font-bold cursor-pointer transition-all ${
                waiterPaymentMethod === "pos"
                  ? "bg-blue-50 border-blue-500 text-blue-900 ring-2 ring-blue-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              <CreditCard className="w-5 h-5 text-blue-600" />
              <span>Tarjeta POS</span>
            </button>

            <button
              type="button"
              onClick={() => setWaiterPaymentMethod("yape")}
              className={`p-3 rounded-xl border flex flex-col items-center justify-center gap-1.5 text-xs font-bold cursor-pointer transition-all ${
                waiterPaymentMethod === "yape"
                  ? "bg-purple-50 border-purple-500 text-purple-900 ring-2 ring-purple-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              <QrCode className="w-5 h-5 text-purple-600" />
              <span>Yape QR</span>
            </button>

            <button
              type="button"
              onClick={() => setWaiterPaymentMethod("efectivo")}
              className={`p-3 rounded-xl border flex flex-col items-center justify-center gap-1.5 text-xs font-bold cursor-pointer transition-all ${
                waiterPaymentMethod === "efectivo"
                  ? "bg-emerald-50 border-emerald-500 text-emerald-900 ring-2 ring-emerald-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              <Banknote className="w-5 h-5 text-emerald-600" />
              <span>Efectivo</span>
            </button>

            <button
              type="button"
              onClick={() => setWaiterPaymentMethod("mixto")}
              className={`p-3 rounded-xl border flex flex-col items-center justify-center gap-1.5 text-xs font-bold cursor-pointer transition-all ${
                waiterPaymentMethod === "mixto"
                  ? "bg-amber-50 border-amber-500 text-amber-900 ring-2 ring-amber-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              <CircleDollarSign className="w-5 h-5 text-amber-600" />
              <span>En Partes</span>
            </button>
          </div>
        </div>

        <WaiterPosPayment controller={controller} order={waiterPaymentOrder} />
        <WaiterYapePayment controller={controller} order={waiterPaymentOrder} />
        <WaiterCashPayment controller={controller} order={waiterPaymentOrder} />
        <WaiterMixedPayment controller={controller} order={waiterPaymentOrder} />
      </div>
    </>
  );
}
