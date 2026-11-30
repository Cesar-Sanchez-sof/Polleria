"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  CheckCircle2,
  RefreshCw,
  Printer,
  ShieldCheck,
  AlertCircle,
  Lock,
  Unlock,
  Coins,
  ArrowDownCircle,
} from "lucide-react";

import { formatCurrency } from "@/lib/services/sales/tables.service";

import { DenominationsCounter } from "@/components/restaurant/DenominationsCounter";

import type { SalesManagementController } from "@/components/sales/useSalesManagement";
import {
  CashClosingDetails,
  cashDifferenceAuditLabel,
  cashDifferenceTextColor,
} from "@/components/sales/CashClosingDetails";

export function SalesCashDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    tables,
    cashSessionState,
    openCashModal,
    setOpenCashModal,
    closeCashModal,
    setCloseCashModal,
    initialCashInput,
    setInitialCashInput,
    openNotesInput,
    setOpenNotesInput,
    countedCashInput,
    setCountedCashInput,
    closeNotesInput,
    setCloseNotesInput,
    savingCashSession,
    lastClosedAudit,
    auditModalOpen,
    setAuditModalOpen,
    openDenominations,
    setOpenDenominations,
    closeDenominations,
    setCloseDenominations,
    expenseModalOpen,
    setExpenseModalOpen,
    expenseAmount,
    setExpenseAmount,
    expenseReason,
    setExpenseReason,
    savingExpense,
    handleOpenCashSession,
    handleCloseCashSession,
    handleRegisterExpense,
  } = controller;
  return (
    <>
      <Dialog open={openCashModal} onOpenChange={setOpenCashModal}>
        <DialogContent className="w-[95vw] sm:max-w-2xl max-h-[90vh] overflow-y-auto bg-white rounded-2xl p-5 sm:p-6">
          <DialogHeader>
            <DialogTitle className="text-base font-bold text-slate-800 flex items-center justify-between pr-6">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-emerald-100 text-emerald-700 rounded-xl">
                  <Unlock className="w-5 h-5" />
                </div>
                <span>Apertura de Turno de Caja</span>
              </div>
              <Badge className="bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                Conectado a Contabilidad
              </Badge>
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-4 py-2 text-xs">
            <div className="p-3 bg-emerald-50/60 border border-emerald-200/80 rounded-xl text-emerald-900 flex items-start gap-2.5">
              <ShieldCheck className="w-4 h-4 text-emerald-600 mt-0.5 shrink-0" />
              <div>
                <p className="font-bold text-emerald-950">
                  {cashSessionState.register?.name || "Caja Principal - Salón"}
                </p>
                <p className="text-[11px] text-emerald-800 mt-0.5">
                  El arqueo inicial quedará registrado en el Libro Diario
                  contable (Asiento de Caja y Bancos) para el control del
                  contador.
                </p>
              </div>
            </div>

            {/* Contador Interactivo de Billetes y Monedas */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                  <Coins className="w-4 h-4 text-emerald-600" />
                  <span>Arqueo de Billetes y Monedas (Sencillo de Inicio)</span>
                </h3>
                <span className="text-[11px] text-slate-500">
                  Total calculado:{" "}
                  <strong className="text-emerald-700 font-extrabold">
                    S/ {initialCashInput}
                  </strong>
                </span>
              </div>

              <DenominationsCounter
                value={openDenominations}
                onChange={(updated, total) => {
                  setOpenDenominations(updated);
                  setInitialCashInput(total.toFixed(2));
                }}
              />
            </div>

            {/* Input Manual / Ajuste del Fondo */}
            <div className="pt-1">
              <label
                htmlFor="open-cash-amount"
                className="block text-xs font-bold text-slate-700 mb-1"
              >
                Monto Inicial Total en Gaveta (S/.)
              </label>
              <div className="relative">
                <span className="absolute left-3 top-2.5 text-xs font-bold text-slate-400">
                  S/
                </span>
                <Input
                  id="open-cash-amount"
                  type="number"
                  step="0.10"
                  min="0"
                  value={initialCashInput}
                  onChange={(e) => setInitialCashInput(e.target.value)}
                  placeholder="0.00"
                  className="pl-8 text-sm font-bold text-slate-800 rounded-xl bg-slate-50 border-slate-200 focus:bg-white"
                />
              </div>
              <p className="text-[11px] text-slate-400 mt-1">
                Puedes ajustar el total directamente o contar las unidades
                arriba.
              </p>
            </div>

            {/* Observaciones de Apertura */}
            <div>
              <label
                htmlFor="open-cash-notes"
                className="block text-xs font-bold text-slate-700 mb-1"
              >
                Observaciones de Apertura (Opcional)
              </label>
              <textarea
                id="open-cash-notes"
                value={openNotesInput}
                onChange={(e) => setOpenNotesInput(e.target.value)}
                placeholder="Ej. Recibido de administración para turno mañana..."
                rows={2}
                className="w-full text-xs rounded-xl border border-slate-200 p-2.5 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
              />
            </div>
          </div>

          <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setOpenCashModal(false)}
              disabled={savingCashSession}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleOpenCashSession}
              disabled={savingCashSession}
              className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
            >
              {savingCashSession ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1" />
                  <span>Aperturando...</span>
                </>
              ) : (
                <>
                  <Unlock className="w-3.5 h-3.5 mr-1" />
                  <span>Confirmar Apertura</span>
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={closeCashModal} onOpenChange={setCloseCashModal}>
        <DialogContent className="w-[95vw] sm:max-w-2xl max-h-[90vh] overflow-y-auto bg-white rounded-2xl p-5 sm:p-6">
          <DialogHeader>
            <DialogTitle className="text-base font-bold text-slate-800 flex items-center justify-between pr-6">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-red-100 text-red-700 rounded-xl">
                  <Lock className="w-5 h-5" />
                </div>
                <span>Cierre y Arqueo de Caja</span>
              </div>
              <Badge className="bg-red-100 text-red-800 text-[10px] font-bold">
                Asiento Contable SUNAT
              </Badge>
            </DialogTitle>
          </DialogHeader>

          {cashSessionState.activeSession && (
            <CashClosingDetails
              session={cashSessionState.activeSession}
              countedCashInput={countedCashInput}
              closeDenominations={closeDenominations}
              closeNotesInput={closeNotesInput}
              onDenominationsChange={(updated, total) => {
                setCloseDenominations(updated);
                setCountedCashInput(total.toFixed(2));
              }}
              onCountedCashChange={setCountedCashInput}
              onNotesChange={setCloseNotesInput}
            />
          )}

          <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCloseCashModal(false)}
              disabled={savingCashSession}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleCloseCashSession}
              disabled={savingCashSession || !countedCashInput.trim()}
              className="bg-red-700 hover:bg-red-800 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
            >
              {savingCashSession ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1" />
                  <span>Procesando Arqueo...</span>
                </>
              ) : (
                <>
                  <Lock className="w-3.5 h-3.5 mr-1" />
                  <span>Confirmar Cierre y Arqueo</span>
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={expenseModalOpen} onOpenChange={setExpenseModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-md bg-white rounded-2xl p-5 sm:p-6">
          <DialogHeader className="pb-2 border-b border-slate-200">
            <DialogTitle className="text-base font-bold text-amber-900 flex items-center gap-2">
              <div className="p-2 bg-amber-100 text-amber-700 rounded-xl">
                <ArrowDownCircle className="w-5 h-5" />
              </div>
              <span>Salida de Caja por Emergencia</span>
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-4 py-3 text-xs">
            {/* Alerta de Contabilidad */}
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-amber-900 flex items-start gap-2.5">
              <AlertCircle className="w-4 h-4 text-amber-600 mt-0.5 shrink-0" />
              <div>
                <p className="font-bold text-amber-950">
                  Descuento de Gaveta e Integración Contable
                </p>
                <p className="text-[11px] text-amber-800 mt-0.5">
                  El monto retirado se descontará del saldo esperado en caja y
                  generará automáticamente un asiento de gasto menor en el Libro
                  Diario para el contador.
                </p>
              </div>
            </div>

            {/* Saldo actual en gaveta */}
            {cashSessionState.activeSession && (
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between">
                <span className="text-slate-500 font-medium">
                  Saldo actual en gaveta:
                </span>
                <span className="text-sm font-black text-slate-800">
                  {formatCurrency(
                    cashSessionState.activeSession.expectedAmount,
                  )}
                </span>
              </div>
            )}

            {/* Input Monto */}
            <div>
              <label
                htmlFor="expense-amount"
                className="block text-xs font-bold text-slate-700 mb-1"
              >
                ¿Cuánto dinero sacaste? (S/.) *
              </label>
              <div className="relative">
                <span className="absolute left-3 top-2.5 text-xs font-bold text-slate-400">
                  S/
                </span>
                <Input
                  id="expense-amount"
                  type="number"
                  step="0.50"
                  min="0.10"
                  value={expenseAmount}
                  onChange={(e) => setExpenseAmount(e.target.value)}
                  placeholder="0.00"
                  className="pl-8 text-sm font-bold text-slate-800 rounded-xl bg-slate-50 border-slate-200 focus:bg-white"
                  autoFocus
                />
              </div>

              {/* Botones rápidos de monto */}
              <div className="flex gap-1.5 pt-2">
                {["10.00", "20.00", "30.00", "50.00", "100.00"].map(
                  (preset) => (
                    <button
                      key={preset}
                      type="button"
                      onClick={() => setExpenseAmount(preset)}
                      className="px-2.5 py-1 text-[11px] font-bold rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 transition-colors cursor-pointer border border-slate-200"
                    >
                      S/ {preset}
                    </button>
                  ),
                )}
              </div>
            </div>

            {/* Input Motivo */}
            <div>
              <label
                htmlFor="expense-reason"
                className="block text-xs font-bold text-slate-700 mb-1"
              >
                ¿Por qué lo sacaste? (Motivo o Justificación) *
              </label>
              <textarea
                id="expense-reason"
                value={expenseReason}
                onChange={(e) => setExpenseReason(e.target.value)}
                placeholder="Ej. Balón de gas de cocina se terminó, compra urgente de bolsas y envases, delivery de emergencia..."
                rows={3}
                className="w-full text-xs rounded-xl border border-slate-200 p-2.5 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500"
              />

              {/* Botones rápidos de motivos comunes */}
              <div className="flex flex-wrap gap-1.5 pt-1.5">
                {[
                  "Compra urgente de balón de gas",
                  "Compra de verduras e insumos frescos",
                  "Bolsas y envases descartables",
                  "Pago de delivery / transporte de emergencia",
                  "Mantenimiento o reparación urgente",
                ].map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setExpenseReason(preset)}
                    className="text-[10px] px-2 py-1 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 transition-colors cursor-pointer"
                  >
                    + {preset}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setExpenseModalOpen(false)}
              disabled={savingExpense}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={handleRegisterExpense}
              disabled={
                savingExpense || !expenseAmount || !expenseReason.trim()
              }
              className="bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
            >
              {savingExpense ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1" />
                  <span>Registrando...</span>
                </>
              ) : (
                <>
                  <ArrowDownCircle className="w-3.5 h-3.5 mr-1" />
                  <span>Confirmar Salida</span>
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={auditModalOpen} onOpenChange={setAuditModalOpen}>
        <DialogContent className="sm:max-w-md max-h-[90vh] overflow-y-auto bg-white rounded-2xl p-6">
          <DialogHeader>
            <DialogTitle className="text-base font-bold text-slate-800 flex items-center gap-2">
              <div className="p-2 bg-emerald-100 text-emerald-700 rounded-xl">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <span>Reporte de Cierre de Caja</span>
            </DialogTitle>
          </DialogHeader>

          {lastClosedAudit && (
            <div className="space-y-3 py-2 text-xs">
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 space-y-2">
                <div className="flex justify-between items-center pb-2 border-b border-slate-200">
                  <span className="font-extrabold text-slate-800">
                    {lastClosedAudit.registerName}
                  </span>
                  <Badge className="bg-slate-700 text-white text-[10px]">
                    CERRADA
                  </Badge>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Apertura:</span>
                  <span className="font-medium text-slate-800">
                    {new Date(lastClosedAudit.openedAt).toLocaleString()} (
                    {lastClosedAudit.openedBy})
                  </span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Cierre:</span>
                  <span className="font-medium text-slate-800">
                    {new Date(lastClosedAudit.closedAt).toLocaleString()} (
                    {lastClosedAudit.closedBy})
                  </span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Fondo Inicial:</span>
                  <span className="font-medium text-slate-800">
                    {formatCurrency(lastClosedAudit.initialAmount)}
                  </span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Ventas en Efectivo:</span>
                  <span className="font-semibold text-emerald-600">
                    +{formatCurrency(lastClosedAudit.salesCash)}
                  </span>
                </div>
                {Number(lastClosedAudit.totalExpenses) > 0 && (
                  <div className="flex justify-between text-slate-600">
                    <span>Salidas de Emergencia:</span>
                    <span className="font-semibold text-rose-600">
                      -{formatCurrency(lastClosedAudit.totalExpenses)}
                    </span>
                  </div>
                )}
                <div className="flex justify-between text-slate-600">
                  <span>Ventas Digitales:</span>
                  <span className="font-semibold text-blue-600">
                    {formatCurrency(lastClosedAudit.salesOther)}
                  </span>
                </div>
                <div className="flex justify-between font-bold text-slate-800 pt-1 border-t border-slate-200">
                  <span>Efectivo Esperado:</span>
                  <span>{formatCurrency(lastClosedAudit.expectedAmount)}</span>
                </div>
                <div className="flex justify-between font-bold text-slate-800">
                  <span>Efectivo Contado:</span>
                  <span>{formatCurrency(lastClosedAudit.countedAmount)}</span>
                </div>
                <div
                  className={`flex justify-between font-extrabold text-xs pt-1.5 border-t ${cashDifferenceTextColor(lastClosedAudit.difference)}`}
                >
                  <span>Diferencia (Arqueo):</span>
                  <span>
                    {cashDifferenceAuditLabel(lastClosedAudit.difference)}
                  </span>
                </div>
                {lastClosedAudit.denominationsSummary && (
                  <div className="text-[11px] text-slate-600 pt-2 border-t border-slate-200">
                    <span className="font-bold text-slate-700 block mb-0.5">
                      Desglose físico:
                    </span>
                    <span>{lastClosedAudit.denominationsSummary}</span>
                  </div>
                )}
                {lastClosedAudit.notesClosing && (
                  <div className="text-[11px] text-slate-500 pt-2 border-t border-slate-200 italic">
                    Notas: &ldquo;{lastClosedAudit.notesClosing}&rdquo;
                  </div>
                )}
                <div className="mt-2 pt-2 border-t border-emerald-200/60 bg-emerald-50/50 p-2 rounded-lg text-[10px] text-emerald-800 flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                  <span>
                    Asientos contables comunicados y registrados en el Libro
                    Diario para el contador.
                  </span>
                </div>
              </div>
            </div>
          )}

          <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => window.print()}
              className="text-xs font-semibold rounded-xl flex items-center gap-1.5"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>Imprimir</span>
            </Button>
            <Button
              size="sm"
              onClick={() => setAuditModalOpen(false)}
              className="bg-slate-800 hover:bg-slate-900 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
            >
              <span>Entendido y Cerrar</span>
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
