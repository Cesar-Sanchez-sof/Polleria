"use client";

import { Receipt, RefreshCw, Search } from "lucide-react";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatCurrency } from "@/lib/services/sales/tables.service";

export function WaiterAccountSummary({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const {
    waiterVoucherType,
    setWaiterVoucherType,
    waiterCustomerDoc,
    setWaiterCustomerDoc,
    waiterCustomerName,
    setWaiterCustomerName,
    lookingUpDoc,
    lookupIdentityDocument,
  } = controller;
  return (
    <>
      {/* ========================================================= */}
      {/* COLUMNA IZQUIERDA: RESUMEN DE CUENTA & COMPROBANTE FISCAL */}
      {/* ========================================================= */}
      <div className="md:col-span-5 flex flex-col gap-3.5">
        {/* Tarjeta de Importe Total */}
        <div className="bg-linear-to-br from-slate-900 via-slate-800 to-slate-900 text-white p-4 rounded-2xl text-center shadow-md border border-slate-700/60 relative overflow-hidden">
          <div className="absolute right-2 top-2 opacity-10">
            <Receipt className="w-20 h-20 text-emerald-400" />
          </div>
          <span className="text-[11px] text-slate-400 font-bold uppercase tracking-wider block">
            Total a Cobrar en Mesa
          </span>
          <span className="text-3xl sm:text-4xl font-extrabold text-emerald-400 tracking-tight">
            {formatCurrency(waiterPaymentOrder.total)}
          </span>
          <div className="flex items-center justify-center gap-2 mt-1 text-[11px] text-slate-300">
            <span className="font-mono bg-slate-800/80 px-2 py-0.5 rounded-md border border-slate-700/50">
              {waiterPaymentOrder.code}
            </span>
            <span>•</span>
            <span>
              {waiterPaymentOrder.items.length}{" "}
              {waiterPaymentOrder.items.length === 1 ? "producto" : "productos"}
            </span>
          </div>
        </div>

        {/* Detalle de Platos Consumidos */}
        <div className="bg-slate-50 rounded-2xl p-3 border border-slate-200">
          <div className="flex items-center justify-between text-xs font-bold text-slate-700 mb-2 pb-1 border-b border-slate-200">
            <span className="flex items-center gap-1.5">
              <Receipt className="w-3.5 h-3.5 text-slate-500" />
              <span>Detalle de Consumo:</span>
            </span>
            <span className="text-[11px] text-slate-400 font-medium">Subtotal</span>
          </div>

          <div className="max-h-36 sm:max-h-44 overflow-y-auto pr-1 flex flex-col gap-1.5 divide-y divide-slate-100">
            {waiterPaymentOrder.items.length === 0 ? (
              <p className="text-xs text-slate-400 py-2 text-center">Sin productos registrados</p>
            ) : (
              waiterPaymentOrder.items.map((it, index) => (
                <div
                  key={`${waiterPaymentOrder.id}-${it.id ?? `row-${index}`}`}
                  className="pt-1.5 first:pt-0 flex items-start justify-between text-xs"
                >
                  <div className="flex items-start gap-1.5 min-w-0 pr-2">
                    <span className="font-bold text-red-700 font-mono shrink-0">
                      {it.quantity}x
                    </span>
                    <div className="min-w-0">
                      <span className="text-slate-800 font-medium truncate block">
                        {it.name || (it as { dishName?: string }).dishName}
                      </span>
                      {it.notes && (
                        <span className="text-[10px] text-amber-700 italic block">
                          Nota: &quot;{it.notes}&quot;
                        </span>
                      )}
                    </div>
                  </div>
                  <span className="font-bold text-slate-900 font-mono shrink-0">
                    S/ {it.subtotal.toFixed(2)}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Selector de Comprobante: Boleta vs Factura */}
        <div>
          <span className="text-xs font-bold text-slate-700 block mb-1.5">
            Tipo de Comprobante en Mesa:
          </span>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => {
                setWaiterVoucherType("Boleta");
                setWaiterCustomerDoc("");
                setWaiterCustomerName("");
              }}
              className={`py-2 px-3 rounded-xl border text-xs font-bold cursor-pointer transition-all text-center ${
                waiterVoucherType === "Boleta"
                  ? "bg-emerald-50 border-emerald-500 text-emerald-900 ring-2 ring-emerald-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              Boleta de Venta
            </button>
            <button
              type="button"
              onClick={() => {
                setWaiterVoucherType("Factura");
                setWaiterCustomerDoc("");
                setWaiterCustomerName("");
              }}
              className={`py-2 px-3 rounded-xl border text-xs font-bold cursor-pointer transition-all text-center ${
                waiterVoucherType === "Factura"
                  ? "bg-amber-50 border-amber-500 text-amber-900 ring-2 ring-amber-500/20 shadow-xs"
                  : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
            >
              Factura Electrónica
            </button>
          </div>
        </div>

        {/* Datos del Cliente para Comprobante en Mesa (Boleta / Factura) */}
        <div
          className={`p-3 rounded-xl border flex flex-col gap-2.5 transition-all ${
            waiterVoucherType === "Factura"
              ? "bg-amber-50/80 border-amber-200"
              : "bg-emerald-50/60 border-emerald-200"
          }`}
        >
          <div>
            <div className="flex items-center justify-between mb-1">
              <label
                htmlFor="waiter-customer-doc"
                className={`text-[11px] font-bold block ${
                  waiterVoucherType === "Factura" ? "text-amber-900" : "text-emerald-900"
                }`}
              >
                {waiterVoucherType === "Factura"
                  ? "RUC de la Empresa (11 dígitos):"
                  : "DNI del Cliente (8 dígitos):"}
              </label>
              <span className="text-[10px] text-slate-500 font-medium">
                {waiterVoucherType === "Factura"
                  ? "Obligatorio"
                  : "Opcional (Vacío = Clientes Varios)"}
              </span>
            </div>
            <div className="flex gap-1.5">
              <Input
                id="waiter-customer-doc"
                type="text"
                maxLength={waiterVoucherType === "Factura" ? 11 : 8}
                placeholder={
                  waiterVoucherType === "Factura" ? "Ej: 20601234567" : "Ej: 47829103 (o en blanco)"
                }
                value={waiterCustomerDoc}
                onChange={(e) => {
                  const val = e.target.value.replaceAll(/\D/g, "");
                  setWaiterCustomerDoc(val);
                  if (waiterVoucherType === "Factura" && val.length === 11) {
                    void lookupIdentityDocument("ruc", val, "mozo");
                  } else if (waiterVoucherType === "Boleta" && val.length === 8) {
                    void lookupIdentityDocument("dni", val, "mozo");
                  }
                }}
                className="bg-white text-xs h-9 rounded-lg font-mono font-bold"
              />
              <Button
                type="button"
                size="sm"
                disabled={lookingUpDoc || !waiterCustomerDoc.trim()}
                onClick={() =>
                  void lookupIdentityDocument(
                    waiterVoucherType === "Factura" ? "ruc" : "dni",
                    waiterCustomerDoc,
                    "mozo",
                  )
                }
                className="bg-slate-800 hover:bg-slate-900 text-white text-[11px] h-9 px-2.5 rounded-lg shrink-0 cursor-pointer shadow-xs"
                title="Consultar en RENIEC / SUNAT con json.pe"
              >
                {lookingUpDoc ? (
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Search className="w-3.5 h-3.5" />
                )}
                <span className="ml-1 hidden sm:inline">
                  {waiterVoucherType === "Factura" ? "SUNAT" : "RENIEC"}
                </span>
              </Button>
            </div>
          </div>

          <div>
            <label
              htmlFor="waiter-customer-name"
              className={`text-[11px] font-bold block mb-1 ${
                waiterVoucherType === "Factura" ? "text-amber-900" : "text-emerald-900"
              }`}
            >
              {waiterVoucherType === "Factura" ? "Razón Social:" : "Nombre del Cliente:"}
            </label>
            <Input
              id="waiter-customer-name"
              type="text"
              placeholder={
                waiterVoucherType === "Factura"
                  ? "Ej: RESTAURANTES DEL PERÚ S.A.C."
                  : "CLIENTES VARIOS (por defecto)"
              }
              value={waiterCustomerName}
              onChange={(e) => setWaiterCustomerName(e.target.value)}
              className="bg-white text-xs h-9 rounded-lg font-medium"
            />
            {waiterVoucherType === "Boleta" && !waiterCustomerDoc.trim() && (
              <p className="text-[10px] text-slate-500 mt-1">
                💡 Si no se ingresa DNI ni nombre, se emitirá automáticamente como{" "}
                <strong>CLIENTES VARIOS</strong> (DNI: 00000000).
              </p>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
