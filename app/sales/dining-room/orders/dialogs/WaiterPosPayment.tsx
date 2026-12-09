"use client";

import { Cpu, CreditCard, ShieldCheck } from "lucide-react";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { formatCurrency } from "@/lib/services/sales/tables.service";
import { CARD_SIM_BUTTON_CLASSES, renderCardSimContent } from "./orderDialogHelpers";

export function WaiterPosPayment({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const {
    waiterPaymentMethod,
    processingWaiterPayment,
    simulatingCard,
    cardSimStep,
    waiterCustomerName,
    handleSimulateCardPayment,
  } = controller;
  return (
    <>
      {/* MODO 1: TERMINAL POS VIRTUAL */}
      {waiterPaymentMethod === "pos" && (
        <div className="bg-linear-to-br from-blue-50/80 to-indigo-50/60 border border-blue-200 p-4 rounded-2xl flex flex-col items-center text-center gap-3.5 shadow-xs">
          {/* Tarjeta Visual de Lectura */}
          <div className="w-full max-w-sm bg-linear-to-r from-slate-900 via-blue-950 to-slate-900 text-white rounded-2xl p-4 shadow-lg border border-slate-700/60 relative overflow-hidden text-left">
            <div className="absolute right-3 top-3 opacity-20">
              <CreditCard className="w-20 h-20" />
            </div>
            <div className="flex justify-between items-center mb-4">
              <div className="flex items-center gap-1.5">
                <Cpu className="w-7 h-7 text-amber-400" />
                <span className="text-[10px] tracking-widest text-slate-300 font-semibold uppercase">
                  Chip EMV
                </span>
              </div>
              <span className="text-xs font-black tracking-widest text-blue-300">
                VISA / MASTERCARD
              </span>
            </div>
            <div className="text-base font-mono tracking-widest text-slate-200 mb-3">
              •••• •••• •••• 4242
            </div>
            <div className="flex justify-between items-end text-[10px] text-slate-300">
              <div>
                <span className="text-[8px] text-slate-400 uppercase block">Titular</span>
                <span className="font-semibold text-white">
                  {waiterCustomerName || "CLIENTE RESTAURANTE"}
                </span>
              </div>
              <div className="text-right">
                <span className="text-[8px] text-slate-400 uppercase block">Total a Cobrar</span>
                <span className="text-sm font-black text-emerald-400">
                  {formatCurrency(waiterPaymentOrder.total)}
                </span>
              </div>
            </div>
          </div>

          <div className="text-center max-w-md">
            <span className="text-xs font-bold text-blue-950 block">
              Terminal POS Físico o Virtual
            </span>
            <p className="text-[11px] text-blue-800 mt-0.5">
              Pasa la tarjeta física por tu POS (Niubiz, Izipay, etc.) o pulsa para simular la
              lectura de chip y confirmar el cobro.
            </p>
          </div>

          <div className="w-full max-w-md flex flex-col gap-2 pt-1">
            <button
              type="button"
              onClick={() => void handleSimulateCardPayment()}
              disabled={simulatingCard || processingWaiterPayment}
              className={`w-full py-3 px-4 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition-all shadow-sm cursor-pointer ${
                CARD_SIM_BUTTON_CLASSES[cardSimStep] ?? "bg-blue-600 hover:bg-blue-700 text-white"
              }`}
            >
              {renderCardSimContent(cardSimStep, waiterPaymentOrder.total)}
            </button>
          </div>

          <div className="flex items-center gap-1 text-[10px] font-bold text-blue-700 bg-white px-2.5 py-1 rounded-full border border-blue-200">
            <ShieldCheck className="w-3.5 h-3.5 text-blue-600" />
            <span>Terminal POS Físico Autorizado</span>
          </div>
        </div>
      )}
    </>
  );
}
