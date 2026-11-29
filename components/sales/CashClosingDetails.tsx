"use client";

import { Input } from "@/components/ui/input";

import { CheckCircle2, Banknote, AlertCircle } from "lucide-react";

import { formatCurrency } from "@/lib/services/sales/tables.service";

import {
  type CashRegisterStatus,
  type CashDenominations,
} from "@/lib/services/sales/cash-register.service";
import { DenominationsCounter } from "@/components/restaurant/DenominationsCounter";

export type ActiveCashSession = NonNullable<
  CashRegisterStatus["activeSession"]
>;

export function cashDifferenceView(difference: number) {
  if (difference === 0) {
    return {
      panelClass: "bg-emerald-50 border-emerald-200 text-emerald-800",
      iconClass: "text-emerald-600",
      title: "Caja Cuadrada Perfecta",
      description: "El dinero contado coincide con el esperado.",
      amount: `+S/ ${difference.toFixed(2)}`,
    };
  }
  if (difference > 0) {
    return {
      panelClass: "bg-blue-50 border-blue-200 text-blue-800",
      iconClass: "text-blue-600",
      title: "Sobrante de Caja",
      description: "Hay más dinero en gaveta del registrado por el sistema.",
      amount: `+S/ ${difference.toFixed(2)}`,
    };
  }
  return {
    panelClass: "bg-rose-50 border-rose-200 text-rose-800",
    iconClass: "text-rose-600",
    title: "Faltante de Caja",
    description: "Hay menos dinero en gaveta del esperado por el sistema.",
    amount: `-S/ ${Math.abs(difference).toFixed(2)}`,
  };
}

export function cashDifferenceTextColor(difference: number): string {
  if (difference === 0) return "text-emerald-700";
  if (difference > 0) return "text-blue-700";
  return "text-rose-700";
}

export function cashDifferenceAuditLabel(difference: number): string {
  if (difference === 0) return "S/ 0.00 (Exacto)";
  if (difference > 0) return `+S/ ${difference.toFixed(2)} (Sobrante)`;
  return `-S/ ${Math.abs(difference).toFixed(2)} (Faltante)`;
}

export function CashClosingDetails({
  session,
  countedCashInput,
  closeDenominations,
  closeNotesInput,
  onDenominationsChange,
  onCountedCashChange,
  onNotesChange,
}: Readonly<{
  session: ActiveCashSession;
  countedCashInput: string;
  closeDenominations: CashDenominations;
  closeNotesInput: string;
  onDenominationsChange: (
    denominations: CashDenominations,
    total: number,
  ) => void;
  onCountedCashChange: (value: string) => void;
  onNotesChange: (value: string) => void;
}>) {
  const counted = Number.parseFloat(countedCashInput);
  const hasCounted = countedCashInput.trim() !== "" && Number.isFinite(counted);
  const difference = hasCounted
    ? Math.round((counted - session.expectedAmount) * 100) / 100
    : 0;
  const view = cashDifferenceView(difference);
  const DifferenceIcon = difference === 0 ? CheckCircle2 : AlertCircle;

  return (
    <div className="space-y-4 py-2 text-xs">
      <div className="grid grid-cols-2 gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-4">
        <div>
          <span className="block text-[10px] font-bold uppercase text-slate-400">
            Fondo Inicio
          </span>
          <span className="text-xs font-bold text-slate-700">
            {formatCurrency(session.initialAmount)}
          </span>
        </div>
        <div>
          <span className="block text-[10px] font-bold uppercase text-slate-400">
            Ventas Efectivo
          </span>
          <span className="text-xs font-bold text-emerald-600">
            +{formatCurrency(session.salesCash)}
          </span>
        </div>
        <div>
          <span className="block text-[10px] font-bold uppercase text-slate-400">
            Salidas Emerg.
          </span>
          <span className="text-xs font-bold text-rose-600">
            -{formatCurrency(session.totalExpenses || 0)}
          </span>
        </div>
        <div>
          <span className="block text-[10px] font-bold uppercase text-slate-400">
            Digital (Yape/POS)
          </span>
          <span className="text-xs font-bold text-blue-600">
            {formatCurrency(session.salesOther)}
          </span>
        </div>
        <div className="col-span-2 flex items-center justify-between border-t pt-2 sm:col-span-4">
          <span className="text-xs font-extrabold text-slate-800">
            Efectivo Real Esperado en Gaveta:
          </span>
          <span className="text-sm font-black text-red-700">
            {formatCurrency(session.expectedAmount)}
          </span>
        </div>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between">
          <h3 className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
            <Banknote className="h-4 w-4 text-emerald-600" />
            Conteo Físico de Billetes y Monedas
          </h3>
          <span className="text-[11px] text-slate-500">
            Total Contado:{" "}
            <strong className="font-extrabold text-red-700">
              S/ {countedCashInput || "0.00"}
            </strong>
          </span>
        </div>
        <DenominationsCounter
          value={closeDenominations}
          onChange={onDenominationsChange}
        />
      </div>

      <div className="pt-1">
        <label
          htmlFor="close-counted-cash"
          className="mb-1 block text-xs font-bold text-slate-700"
        >
          Efectivo Total Contado en Gaveta (S/.) *
        </label>
        <div className="relative">
          <span className="absolute left-3 top-2.5 text-xs font-bold text-slate-400">
            S/
          </span>
          <Input
            id="close-counted-cash"
            type="number"
            step="0.10"
            min="0"
            value={countedCashInput}
            onChange={(event) => onCountedCashChange(event.target.value)}
            placeholder="0.00"
            className="rounded-xl border-slate-200 bg-slate-50 pl-8 text-sm font-bold text-slate-800 focus:bg-white"
          />
        </div>
      </div>

      {hasCounted && (
        <div
          className={`flex items-center justify-between rounded-xl border p-3 ${view.panelClass}`}
        >
          <div className="flex items-center gap-2">
            <DifferenceIcon className={`h-4 w-4 ${view.iconClass}`} />
            <div>
              <div className="text-xs font-bold">{view.title}</div>
              <div className="text-[11px] opacity-80">{view.description}</div>
            </div>
          </div>
          <span className="block text-right text-xs font-extrabold">
            {view.amount}
          </span>
        </div>
      )}

      <div>
        <label
          htmlFor="close-cash-notes"
          className="mb-1 block text-xs font-bold text-slate-700"
        >
          Observaciones / Motivo de Discrepancia{" "}
          {difference !== 0 && hasCounted ? "(Recomendado)" : "(Opcional)"}
        </label>
        <textarea
          id="close-cash-notes"
          value={closeNotesInput}
          onChange={(event) => onNotesChange(event.target.value)}
          placeholder="Indique notas de cierre o justificación si existió faltante o sobrante..."
          rows={2}
          className="w-full rounded-xl border border-slate-200 p-2.5 text-xs focus:border-red-500 focus:outline-hidden focus:ring-2 focus:ring-red-500"
        />
      </div>
    </div>
  );
}
