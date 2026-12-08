"use client";

import { AdaptiveSelect } from "@/components/ui/searchable-select";
import { Card } from "@/components/ui/card";

import { AdvancedFilterBar } from "@/components/shared/AdvancedFilterBar";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  NativeSelect,
  NativeSelectOption,
} from "@/components/ui/native-select";

import {
  Utensils,
  Plus,
  Eye,
  CheckCircle2,
  Camera,
  Search,
  Trash2,
  ShoppingBag,
  RefreshCw,
  CreditCard,
  Loader2,
  Receipt,
  Banknote,
  QrCode,
  CircleDollarSign,
  AlertCircle,
  Copy,
  Lock,
  Unlock,
  ArrowDownCircle,
} from "lucide-react";
import { toast } from "sonner";
import { formatCurrency } from "@/lib/services/sales/tables.service";

import { INITIAL_DENOMINATIONS } from "@/lib/services/sales/cash-register.service";

import { generateDynamicYapeQR } from "@/lib/utils/yape-qr";
import type { SalesManagementController } from "@/components/sales/useSalesManagement";

export function SalesCashierTab({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    activeTab,
    filtersOpen,
    paymentTypes,
    restaurantConfig,
    counterSearch,
    setCounterSearch,
    counterTypeFilter,
    setCounterTypeFilter,
    yapeOperationCode,
    setYapeOperationCode,
    counterYapeProofImage,
    setCounterYapeProofImage,
    tableNote,
    setViewOrderModal,
    orderToCharge,
    invoiceQuantities,
    setInvoiceQuantities,
    counterReceiptNumber,
    paymentSource,
    paymentMethod,
    setPaymentMethod,
    amountGiven,
    setAmountGiven,
    paymentParts,
    voucherType,
    setVoucherType,
    customerDoc,
    setCustomerDoc,
    customerName,
    setCustomerName,
    processingSale,
    cashSessionState,
    cashChecked,
    setOpenCashModal,
    setCloseCashModal,
    setInitialCashInput,
    setOpenNotesInput,
    setCountedCashInput,
    setCloseNotesInput,
    setOpenDenominations,
    setCloseDenominations,
    setExpenseModalOpen,
    setExpenseAmount,
    setExpenseReason,
    lookingUpDoc,
    lookupIdentityDocument,
    counterPaymentTotal,
    counterBreakdown,
    counterChangeDue,
    counterYapeQr,
    uncollectedPayments,
    filteredCounterPayments,
    openEditOrder,
    addPaymentPart,
    removePaymentPart,
    updatePaymentPart,
    autofillRemaining,
    selectCounterOrder,
    executeCounterPayment,
  } = controller;
  return (
    <>
      {activeTab === "cashier" && (
        <main className="flex-1 w-full min-w-0 p-3 sm:p-6 flex flex-col gap-5">
          {/* BANNER DE CONTROL DE APERTURA / CIERRE DE CAJA */}
          <Card
            className={`p-4 rounded-2xl border transition-all ${
              !cashChecked
                ? "bg-slate-50 border-slate-200 shadow-xs"
                : cashSessionState.isOpened
                  ? "bg-gradient-to-r from-emerald-50/70 via-white to-slate-50 border-emerald-200 dark:from-emerald-800/70 dark:via-slate-800 dark:to-slate-900 shadow-xs"
                  : "bg-gradient-to-r from-amber-50/80 via-white to-red-50/40 border-amber-300 shadow-xs"
            }`}
          >
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="flex items-start sm:items-center gap-3">
                <div
                  className={`p-2.5 rounded-xl flex items-center justify-center ${
                    !cashChecked
                      ? "bg-slate-400 text-white shadow-sm"
                      : cashSessionState.isOpened
                        ? "bg-emerald-600 text-white shadow-sm"
                        : "bg-amber-500 text-white shadow-sm"
                  }`}
                >
                  {!cashChecked ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : cashSessionState.isOpened ? (
                    <Unlock className="w-5 h-5" />
                  ) : (
                    <Lock className="w-5 h-5" />
                  )}
                </div>
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-extrabold text-slate-800">
                      {cashSessionState.register?.name ||
                        "Caja Principal - Salón"}
                    </span>
                    <Badge
                      className={
                        !cashChecked
                          ? "bg-slate-500 hover:bg-slate-500 text-white text-[11px] font-bold"
                          : cashSessionState.isOpened
                            ? "bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold"
                            : "bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-bold"
                      }
                    >
                      {!cashChecked
                        ? "VERIFICANDO..."
                        : cashSessionState.isOpened
                          ? "TURNO ABIERTO"
                          : "TURNO CERRADO"}
                    </Badge>
                    {cashSessionState.activeSession && (
                      <span className="text-xs text-slate-500 font-medium">
                        Cajero:{" "}
                        <strong className="text-slate-700">
                          {cashSessionState.activeSession.openedBy ||
                            "Cajero Principal"}
                        </strong>
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {!cashChecked
                      ? "Comprobando si el turno de caja está abierto..."
                      : cashSessionState.isOpened
                        ? `Turno iniciado a las ${new Date(
                            cashSessionState.activeSession?.openedAt ||
                              Date.now(),
                          ).toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit",
                          })} • Listo para emisión de Boletas y Facturas.`
                        : "La caja se encuentra cerrada. Debe realizar la apertura de turno antes de cobrar comandas."}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 flex-wrap justify-end">
                {cashSessionState.isOpened &&
                  cashSessionState.activeSession && (
                    <div className="hidden sm:flex items-center gap-3 px-3 py-1.5 bg-white rounded-xl border border-slate-200 text-xs shadow-2xs">
                      <div>
                        <div className="text-[10px] text-slate-400 font-bold uppercase">
                          Fondo Apertura
                        </div>
                        <div className="font-extrabold text-slate-700">
                          {formatCurrency(
                            cashSessionState.activeSession.initialAmount,
                          )}
                        </div>
                      </div>
                      <div className="h-6 w-px bg-slate-200" />
                      <div>
                        <div className="text-[10px] text-slate-400 font-bold uppercase">
                          Ventas Efectivo
                        </div>
                        <div className="font-extrabold text-emerald-600">
                          +
                          {formatCurrency(
                            cashSessionState.activeSession.salesCash,
                          )}
                        </div>
                      </div>
                      {Number(cashSessionState.activeSession.totalExpenses) >
                        0 && (
                        <>
                          <div className="h-6 w-px bg-slate-200" />
                          <div>
                            <div className="text-[10px] text-rose-500 font-bold uppercase">
                              Salidas Emerg.
                            </div>
                            <div className="font-extrabold text-rose-600">
                              -
                              {formatCurrency(
                                cashSessionState.activeSession.totalExpenses,
                              )}
                            </div>
                          </div>
                        </>
                      )}
                      <div className="h-6 w-px bg-slate-200" />
                      <div>
                        <div className="text-[10px] text-slate-400 font-bold uppercase">
                          Digital (Yape/POS)
                        </div>
                        <div className="font-extrabold text-blue-600">
                          {formatCurrency(
                            cashSessionState.activeSession.salesOther,
                          )}
                        </div>
                      </div>
                      <div className="h-6 w-px bg-slate-200" />
                      <div>
                        <div className="text-[10px] text-slate-400 font-bold uppercase">
                          Efectivo en Gaveta
                        </div>
                        <div className="font-extrabold text-red-700">
                          {formatCurrency(
                            cashSessionState.activeSession.expectedAmount,
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                {!cashChecked ? null : cashSessionState.isOpened ? (
                  <div className="flex items-center gap-2">
                    <Button
                      onClick={() => {
                        setExpenseAmount("");
                        setExpenseReason("");
                        setExpenseModalOpen(true);
                      }}
                      variant="outline"
                      className="border-amber-300 hover:bg-amber-50 text-amber-800 font-bold text-xs rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
                    >
                      <ArrowDownCircle className="w-3.5 h-3.5 text-amber-600" />
                      <span>Salida de Emergencia</span>
                    </Button>
                    <Button
                      onClick={() => {
                        setCountedCashInput("");
                        setCloseNotesInput("");
                        setCloseDenominations(INITIAL_DENOMINATIONS);
                        setCloseCashModal(true);
                      }}
                      variant="outline"
                      className="border-red-300 hover:bg-red-50 text-red-700 dark:text-red-300 font-bold text-xs rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
                    >
                      <Lock className="w-3.5 h-3.5" />
                      <span>Cerrar / Arqueo de Caja</span>
                    </Button>
                  </div>
                ) : (
                  <Button
                    onClick={() => {
                      setInitialCashInput("0.00");
                      setOpenNotesInput("");
                      setOpenDenominations(INITIAL_DENOMINATIONS);
                      setOpenCashModal(true);
                    }}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl flex items-center gap-1.5 shadow-xs cursor-pointer"
                  >
                    <Unlock className="w-3.5 h-3.5" />
                    <span>Abrir Turno de Caja</span>
                  </Button>
                )}
              </div>
            </div>
          </Card>

          {/* Tarjeta de Salidas y Movimientos de Emergencia de la Caja */}
          {cashSessionState.isOpened &&
            cashSessionState.activeSession?.movements &&
            cashSessionState.activeSession.movements.length > 0 && (
              <Card className="bg-amber-50/50 border border-amber-200/80 rounded-2xl p-4 shadow-xs">
                <div className="flex items-center justify-between pb-2 mb-2 border-b border-amber-200/80">
                  <div className="flex items-center gap-2">
                    <ArrowDownCircle className="w-4 h-4 text-amber-700" />
                    <span className="text-xs font-bold text-amber-950">
                      Salidas de Emergencia y Egresos de Caja (
                      {cashSessionState.activeSession.movements.length})
                    </span>
                  </div>
                  <span className="text-xs font-black text-rose-700">
                    Total Retirado: -S/{" "}
                    {cashSessionState.activeSession.totalExpenses.toFixed(2)}
                  </span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
                  {cashSessionState.activeSession.movements.map((movement) => (
                    <div
                      key={`mov-${movement.id}`}
                      className="p-2.5 rounded-xl bg-white border border-amber-200 text-xs flex flex-col justify-between shadow-2xs"
                    >
                      <div>
                        <div className="flex items-center justify-between font-bold">
                          <span className="text-rose-700 font-extrabold">
                            -S/ {movement.amount.toFixed(2)}
                          </span>
                          <span className="text-[10px] text-slate-400 font-normal">
                            {new Date(movement.createdAt).toLocaleTimeString(
                              [],
                              {
                                hour: "2-digit",
                                minute: "2-digit",
                              },
                            )}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-700 mt-1 font-medium">
                          {movement.reason}
                        </p>
                      </div>
                      <div className="mt-2 pt-1 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-400">
                        <span className="text-emerald-700 font-semibold">
                          Asiento Contable ✔
                        </span>
                        <span>Caja Chica</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            )}

          {filtersOpen && (
            <AdvancedFilterBar
              search={counterSearch}
              onSearchChange={setCounterSearch}
              searchPlaceholder="Buscar mesa, comanda o producto..."
              activeFilterCount={Number(counterTypeFilter !== "todos")}
              hasActiveFilters={
                Boolean(counterSearch.trim()) || counterTypeFilter !== "todos"
              }
              onClear={() => {
                setCounterSearch("");
                setCounterTypeFilter("todos");
              }}
              resultCount={filteredCounterPayments.length}
              itemLabel={`de ${uncollectedPayments.length} cuentas`}
            >
              <label className="flex min-w-[145px] flex-col gap-1 text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Origen
                <NativeSelect
                  value={counterTypeFilter}
                  onChange={(e) =>
                    setCounterTypeFilter(
                      e.target.value as typeof counterTypeFilter,
                    )
                  }
                  className="h-9 rounded-lg text-xs"
                >
                  <NativeSelectOption value="todos">Todas</NativeSelectOption>
                  <NativeSelectOption value="Mesa">Mesa</NativeSelectOption>
                  <NativeSelectOption value="Llevar">
                    Para llevar
                  </NativeSelectOption>
                </NativeSelect>
              </label>
            </AdvancedFilterBar>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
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
                  <div className="flex flex-col gap-2 max-h-[460px] overflow-y-auto pr-1">
                    {filteredCounterPayments.map((c) => {
                      const isSelected = orderToCharge?.id === c.orderId;
                      return (
                        <div
                          key={`${c.orderId}-${c.identifier}`}
                          data-testid={`cuenta-pendiente-${c.identifier.toLowerCase().replace(/\s+/g, "-")}`}
                          onClick={() => {
                            selectCounterOrder(c.orderObj, c.identifier);
                          }}
                          className={`p-3 rounded-xl border text-xs cursor-pointer transition-all ${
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
                          <div className="bg-white/80 p-2 rounded-lg border border-slate-200/60 flex flex-col gap-1">
                            {c.items.map((it, idx) => (
                              <div
                                key={idx}
                                className="flex justify-between items-center text-[11px]"
                              >
                                <span className="truncate pr-2">
                                  <strong className="text-red-700 font-mono mr-1">
                                    {it.quantity}x
                                  </strong>
                                  {it.name || (it as any).productName}
                                  {it.notes && (
                                    <span className="text-[10px] text-amber-700 italic ml-1">
                                      ({it.notes})
                                    </span>
                                  )}
                                </span>
                                <span className="font-semibold shrink-0 text-slate-700">
                                  S/ {it.subtotal.toFixed(2)}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </Card>
            </div>

            {/* Columna Derecha: Proceso de Cobro y Facturación en Ventanilla */}
            <div className="lg:col-span-7 flex flex-col gap-4">
              <Card className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-xs">
                <h3 className="text-sm font-bold text-slate-800 mb-4 pb-2 border-b border-slate-200 flex items-center justify-between">
                  <span className="flex items-center gap-2">
                    <Receipt className="w-4 h-4 text-red-700" />
                    <span>2. Facturación y Medio de Pago en Ventanilla</span>
                  </span>
                  {orderToCharge && (
                    <Badge className="bg-red-700 text-white font-bold text-xs">
                      {paymentSource} · comprobante {counterReceiptNumber}
                    </Badge>
                  )}
                </h3>

                {!orderToCharge ? (
                  <div className="py-16 text-center text-slate-400 flex flex-col items-center justify-center gap-2">
                    <Receipt className="w-12 h-12 text-slate-300" />
                    <span className="text-sm font-semibold text-slate-600">
                      Selecciona una cuenta en la columna izquierda
                    </span>
                    <p className="text-xs text-slate-400">
                      Elige la mesa o pedido para llevar que deseas facturar y
                      cobrar.
                    </p>
                  </div>
                ) : (
                  <div className="flex flex-col gap-4">
                    {/* Desglose de Productos */}
                    <div className="bg-slate-50 rounded-xl p-3 border border-slate-200 text-xs">
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-bold text-slate-800">
                          Productos disponibles ({orderToCharge.items.length}):
                        </span>
                        <div className="flex items-center gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() =>
                              openEditOrder({
                                id: orderToCharge.id,
                                tableNote: orderToCharge.notes,
                                items: orderToCharge.items,
                                orderType: orderToCharge.orderType,
                                status: orderToCharge.status,
                                table: orderToCharge.table,
                              })
                            }
                            className="h-7 text-[11px] font-bold text-red-700 border-red-200 hover:bg-red-50 rounded-lg cursor-pointer"
                          >
                            <Plus className="w-3.5 h-3.5 mr-1" />+ Adicionar
                            Platos
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            onClick={() =>
                              setViewOrderModal({
                                open: true,
                                order: orderToCharge,
                                tableName: paymentSource,
                              })
                            }
                            className="h-7 text-[11px] font-semibold text-slate-600 hover:text-slate-900 rounded-lg cursor-pointer"
                          >
                            <Eye className="w-3.5 h-3.5 mr-1" />
                            Ver Todo
                          </Button>
                        </div>
                      </div>
                      <div className="flex flex-col gap-1 max-h-44 overflow-y-auto pr-1">
                        {orderToCharge.items.map((it, idx) => (
                          <div
                            key={idx}
                            className="flex justify-between py-1.5 border-b border-slate-200/50 last:border-none text-slate-700"
                          >
                            <div className="flex flex-col min-w-0 pr-2">
                              <span className="font-medium">
                                {it.name || (it as any).productName}
                              </span>
                              <span className="text-[10px] text-muted-foreground">
                                Pendiente: {it.remainingQuantity ?? it.quantity}{" "}
                                · Para este comprobante:
                              </span>
                              {it.notes && (
                                <span className="text-[10px] text-amber-700 italic">
                                  Nota: &quot;{it.notes}&quot;
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2 shrink-0">
                              <Input
                                aria-label={`Cantidad de ${it.name} para este comprobante`}
                                type="number"
                                min={0}
                                max={it.remainingQuantity ?? it.quantity}
                                step={1}
                                disabled={
                                  processingSale ||
                                  counterReceiptNumber === 2 ||
                                  it.id === undefined
                                }
                                value={
                                  it.id === undefined
                                    ? 0
                                    : (invoiceQuantities[it.id] ?? 0)
                                }
                                onChange={(event) => {
                                  const value = Number(event.target.value);
                                  const maximum =
                                    it.remainingQuantity ?? it.quantity;
                                  const itemId = it.id;
                                  if (
                                    Number.isInteger(value) &&
                                    value >= 0 &&
                                    value <= maximum &&
                                    itemId !== undefined
                                  ) {
                                    setInvoiceQuantities((current) => ({
                                      ...current,
                                      [itemId]: value,
                                    }));
                                  }
                                }}
                                className="h-8 w-16 bg-white text-center"
                              />
                              <span className="font-bold text-slate-900">
                                S/{" "}
                                {(
                                  (it.id === undefined
                                    ? 0
                                    : (invoiceQuantities[it.id] ?? 0)) *
                                  it.unitPrice
                                ).toFixed(2)}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                      {counterPaymentTotal < orderToCharge.total &&
                        counterReceiptNumber === 1 && (
                          <p className="mt-2 text-[11px] text-amber-800">
                            Las unidades restantes se cobrarán en el segundo
                            comprobante.
                          </p>
                        )}
                    </div>

                    {/* Tipo de Comprobante Fiscal */}
                    <div>
                      <label className="text-xs font-bold text-slate-700 block mb-1.5">
                        Tipo de Comprobante:
                      </label>
                      <div className="grid grid-cols-2 gap-2">
                        {(["Boleta", "Factura"] as const).map((type) => (
                          <button
                            key={type}
                            type="button"
                            onClick={() => {
                              setVoucherType(type);
                              if (
                                type === "Factura" &&
                                (!customerDoc || customerDoc.length !== 11)
                              ) {
                                setCustomerDoc("20601234567");
                                setCustomerName("EMPRESA GASTRONÓMICA S.A.C.");
                              }
                            }}
                            className={`py-2 px-3 rounded-xl text-xs font-bold border transition-all cursor-pointer ${
                              voucherType === type
                                ? "bg-red-700 text-white border-red-700 shadow-xs"
                                : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                            }`}
                          >
                            {type}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Datos del Cliente */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-slate-50 p-3 rounded-xl border border-slate-200">
                      <div>
                        <div className="flex items-center justify-between mb-1">
                          <label className="text-[11px] font-bold text-slate-700 block">
                            {voucherType === "Factura"
                              ? "RUC del Cliente (11 dígitos):"
                              : "DNI del Cliente (8 dígitos):"}
                          </label>
                          <span className="text-[10px] text-slate-500 font-medium">
                            {voucherType === "Factura"
                              ? "Obligatorio"
                              : "Opcional (Vacío = Clientes Varios)"}
                          </span>
                        </div>
                        <div className="flex gap-1.5">
                          <Input
                            maxLength={voucherType === "Factura" ? 11 : 8}
                            placeholder={
                              voucherType === "Factura"
                                ? "Ej: 20601234567"
                                : "Ej: 47829103"
                            }
                            value={customerDoc}
                            onChange={(e) => {
                              const val = e.target.value.replace(/\D/g, "");
                              setCustomerDoc(val);
                              if (
                                voucherType === "Factura" &&
                                val.length === 11
                              ) {
                                lookupIdentityDocument("ruc", val, "caja");
                              } else if (
                                voucherType === "Boleta" &&
                                val.length === 8
                              ) {
                                lookupIdentityDocument("dni", val, "caja");
                              }
                            }}
                            className="bg-white text-xs h-9 rounded-lg font-mono font-medium"
                          />
                          <Button
                            type="button"
                            size="sm"
                            disabled={lookingUpDoc || !customerDoc.trim()}
                            onClick={() =>
                              lookupIdentityDocument(
                                voucherType === "Factura" ? "ruc" : "dni",
                                customerDoc,
                                "caja",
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
                              {voucherType === "Factura" ? "SUNAT" : "RENIEC"}
                            </span>
                          </Button>
                        </div>
                      </div>

                      <div>
                        <label className="text-[11px] font-bold text-slate-700 block mb-1">
                          {voucherType === "Factura"
                            ? "Razón Social:"
                            : "Nombre del Cliente:"}
                        </label>
                        <Input
                          placeholder={
                            voucherType === "Factura"
                              ? "EMPRESA S.A.C."
                              : "CLIENTES VARIOS (por defecto)"
                          }
                          value={customerName}
                          onChange={(e) => setCustomerName(e.target.value)}
                          className="bg-white text-xs h-9 rounded-lg font-medium"
                        />
                      </div>
                    </div>

                    {/* Selección de Método de Pago */}
                    <div>
                      <label className="text-xs font-bold text-slate-700 block mb-1.5">
                        Método de Pago:
                      </label>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                        <button
                          type="button"
                          onClick={() => setPaymentMethod("efectivo")}
                          className={`p-3 rounded-xl border flex flex-col items-center gap-1 text-xs font-bold transition-all cursor-pointer ${
                            paymentMethod === "efectivo"
                              ? "bg-emerald-50 border-emerald-500 text-emerald-800 ring-2 ring-emerald-500/20"
                              : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <Banknote className="w-5 h-5 text-emerald-600" />
                          <span>Efectivo</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => setPaymentMethod("yape")}
                          className={`p-3 rounded-xl border flex flex-col items-center gap-1 text-xs font-bold transition-all cursor-pointer ${
                            paymentMethod === "yape"
                              ? "bg-purple-50 border-purple-500 text-purple-800 ring-2 ring-purple-500/20"
                              : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <QrCode className="w-5 h-5 text-purple-600" />
                          <span>Yape QR</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => setPaymentMethod("pos")}
                          className={`p-3 rounded-xl border flex flex-col items-center gap-1 text-xs font-bold transition-all cursor-pointer ${
                            paymentMethod === "pos"
                              ? "bg-blue-50 border-blue-500 text-blue-800 ring-2 ring-blue-500/20"
                              : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <CreditCard className="w-5 h-5 text-blue-600" />
                          <span>Tarjeta / POS</span>
                        </button>

                        <button
                          type="button"
                          onClick={() => setPaymentMethod("mixto")}
                          className={`p-3 rounded-xl border flex flex-col items-center gap-1 text-xs font-bold transition-all cursor-pointer ${
                            paymentMethod === "mixto"
                              ? "bg-amber-50 border-amber-500 text-amber-800 ring-2 ring-amber-500/20"
                              : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <CircleDollarSign className="w-5 h-5 text-amber-600" />
                          <span>Pagar en Partes</span>
                        </button>
                      </div>
                    </div>

                    {/* Campo de vuelto para pago en efectivo */}
                    {paymentMethod === "efectivo" && (
                      <div className="bg-emerald-50/70 p-3.5 rounded-xl border border-emerald-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div>
                          <label className="text-xs font-bold text-emerald-900 block mb-1">
                            Monto Entregado por el Cliente:
                          </label>
                          <div className="flex items-center gap-2">
                            <Input
                              type="number"
                              step="any"
                              placeholder={`Ej: ${counterPaymentTotal}`}
                              value={amountGiven}
                              onChange={(e) => setAmountGiven(e.target.value)}
                              className="bg-white text-xs h-9 w-36 rounded-lg font-bold"
                            />
                            <div className="flex gap-1">
                              {[20, 50, 100, 200].map((banknote) => (
                                <button
                                  key={banknote}
                                  type="button"
                                  onClick={() =>
                                    setAmountGiven(String(banknote))
                                  }
                                  className="px-2 py-1 bg-white border border-emerald-300 rounded text-[11px] font-bold text-emerald-800 hover:bg-emerald-100 cursor-pointer"
                                >
                                  S/{banknote}
                                </button>
                              ))}
                            </div>
                          </div>
                        </div>

                        <div className="text-right">
                          <span className="text-[11px] font-bold text-emerald-800 block">
                            Vuelto a Entregar:
                          </span>
                          <span className="text-xl font-extrabold text-emerald-700">
                            S/ {counterChangeDue.toFixed(2)}
                          </span>
                        </div>
                      </div>
                    )}

                    {/* Modo Yape Directo en Ventanilla / Caja */}
                    {paymentMethod === "yape" &&
                      counterYapeQr &&
                      orderToCharge && (
                        <div className="bg-purple-50/80 p-4 rounded-2xl border-2 border-purple-200 flex flex-col gap-3">
                          <div className="flex flex-col md:flex-row items-center gap-4">
                            <div className="p-2.5 bg-white border-2 border-purple-300 rounded-2xl shadow-xs shrink-0 flex flex-col items-center gap-1.5">
                              {/* eslint-disable-next-line @next/next/no-img-element */}
                              <img
                                src={counterYapeQr.qrImageUrl}
                                alt="QR de Cobro Yape"
                                className="w-36 h-36 rounded-xl bg-white p-1 object-contain border border-purple-100"
                              />
                              <span className="text-[11px] text-purple-900 font-black">
                                {counterYapeQr.amountFormatted}
                              </span>
                              <span className="text-[9.5px] text-slate-500 font-medium">
                                📷 Escanear con app Yape
                              </span>
                            </div>

                            <div className="flex flex-col gap-2 text-xs text-purple-950 text-left flex-1">
                              <div className="flex items-center gap-2">
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-black bg-purple-600 text-white shadow-2xs">
                                  YAPE COBRO DIRECTO
                                </span>
                                <span className="font-extrabold text-purple-900">
                                  {formatCurrency(counterPaymentTotal)}
                                </span>
                                {counterYapeQr.isCustomImage && (
                                  <span className="text-[10px] bg-emerald-100 text-emerald-800 font-bold px-2 py-0.5 rounded-full">
                                    ✓ QR Oficial
                                  </span>
                                )}
                              </div>

                              <div className="bg-white p-2.5 rounded-xl border border-purple-200 flex flex-col gap-1.5 shadow-2xs">
                                <div className="flex items-center justify-between">
                                  <span className="text-[11px] text-slate-500 font-medium">
                                    Celular Yape:
                                  </span>
                                  <div className="flex items-center gap-1.5">
                                    <span className="font-mono font-bold text-purple-900">
                                      {counterYapeQr.phoneDisplay ||
                                        counterYapeQr.phoneClean}
                                    </span>
                                    <button
                                      type="button"
                                      onClick={() => {
                                        navigator.clipboard.writeText(
                                          counterYapeQr.phoneClean,
                                        );
                                        toast.success(
                                          "Número de celular copiado.",
                                        );
                                      }}
                                      className="p-1 hover:bg-purple-100 rounded text-purple-700"
                                      title="Copiar celular"
                                    >
                                      <Copy className="w-3.5 h-3.5" />
                                    </button>
                                  </div>
                                </div>

                                <div className="flex items-center justify-between border-t border-purple-100 pt-1">
                                  <span className="text-[11px] text-slate-500 font-medium">
                                    Titular:
                                  </span>
                                  <span className="font-bold text-slate-800">
                                    {counterYapeQr.merchantName}
                                  </span>
                                </div>
                              </div>

                              {counterYapeQr.phoneClean === "987654321" && (
                                <p className="text-[10.5px] text-amber-800 bg-amber-50 border border-amber-200 p-1.5 rounded-lg">
                                  ⚠️ Configura tu número o imagen de QR oficial
                                  en{" "}
                                  <strong>
                                    Restaurante → Configuración → Datos de
                                    Empresa
                                  </strong>
                                  .
                                </p>
                              )}

                              <div>
                                <label className="text-[10.5px] font-bold text-slate-600 block mb-0.5">
                                  Código de Operación (Opcional):
                                </label>
                                <Input
                                  type="text"
                                  maxLength={8}
                                  placeholder="Ej: 123456 (4 u 8 dígitos del comprobante)"
                                  value={yapeOperationCode}
                                  onChange={(e) =>
                                    setYapeOperationCode(
                                      e.target.value.replace(/\D/g, ""),
                                    )
                                  }
                                  className="bg-white text-xs h-8 rounded-lg font-mono font-bold"
                                />
                              </div>

                              {/* Toma de foto / comprobante Yape en Caja */}
                              <div className="bg-white p-2.5 rounded-xl border border-purple-200 flex flex-col gap-1.5 shadow-2xs">
                                <div className="flex items-center justify-between">
                                  <span className="text-[10.5px] font-bold text-slate-700 flex items-center gap-1">
                                    <Camera className="w-3.5 h-3.5 text-purple-700" />
                                    <span>
                                      Foto Comprobante (Evidencia S3):
                                    </span>
                                  </span>
                                  {counterYapeProofImage && (
                                    <Badge className="bg-emerald-600 text-white text-[9px] font-bold px-1.5 py-0.2">
                                      ✓ Capturada
                                    </Badge>
                                  )}
                                </div>
                                {!counterYapeProofImage ? (
                                  <label
                                    htmlFor="counter-camera-input"
                                    className="py-1.5 px-2.5 bg-purple-100 hover:bg-purple-200 text-purple-900 rounded-lg text-[11px] font-bold flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
                                  >
                                    <Camera className="w-3.5 h-3.5" />
                                    <span>📸 Tomar Foto / Subir Captura</span>
                                    <input
                                      id="counter-camera-input"
                                      type="file"
                                      accept="image/*"
                                      capture="environment"
                                      className="hidden"
                                      onChange={(e) => {
                                        const file = e.target.files?.[0];
                                        if (!file) return;
                                        if (file.size > 5 * 1024 * 1024) {
                                          toast.error(
                                            "La imagen no debe superar los 5MB.",
                                          );
                                          return;
                                        }
                                        const reader = new FileReader();
                                        reader.onload = (ev) => {
                                          const b64 = ev.target
                                            ?.result as string;
                                          if (b64) {
                                            setCounterYapeProofImage(b64);
                                            toast.success(
                                              "Foto del comprobante capturada.",
                                            );
                                          }
                                        };
                                        reader.readAsDataURL(file);
                                      }}
                                    />
                                  </label>
                                ) : (
                                  <div className="flex items-center gap-2 p-1.5 bg-purple-50 rounded-lg border border-purple-200">
                                    {/* eslint-disable-next-line @next/next/no-img-element */}
                                    <img
                                      src={counterYapeProofImage}
                                      alt="Foto comprobante"
                                      className="w-10 h-10 object-cover rounded-md border border-purple-300 shrink-0"
                                    />
                                    <div className="flex-1 min-w-0 flex items-center justify-between text-[10px]">
                                      <span className="text-slate-600 font-medium truncate">
                                        Foto lista para S3
                                      </span>
                                      <button
                                        type="button"
                                        onClick={() =>
                                          setCounterYapeProofImage("")
                                        }
                                        className="text-rose-600 font-bold hover:underline ml-2"
                                      >
                                        Quitar
                                      </button>
                                    </div>
                                  </div>
                                )}
                              </div>
                            </div>
                          </div>
                        </div>
                      )}

                    {/* Modo Tarjeta POS Físico en Ventanilla / Caja */}
                    {paymentMethod === "pos" && (
                      <div className="bg-gradient-to-br from-blue-50 to-indigo-50/70 border border-blue-200 p-4 rounded-2xl flex flex-col items-center text-center gap-3 shadow-xs">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 rounded-xl bg-blue-600 text-white flex items-center justify-center shadow-xs">
                            <CreditCard className="w-5 h-5" />
                          </div>
                          <div className="text-left">
                            <span className="text-xs font-bold text-blue-950 block">
                              Terminal Tarjeta POS Físico
                            </span>
                            <span className="text-[10px] text-blue-700">
                              Total a cobrar:{" "}
                              <strong>
                                {formatCurrency(counterPaymentTotal)}
                              </strong>
                            </span>
                          </div>
                        </div>

                        <div className="w-full bg-white border border-blue-200 rounded-xl p-3 text-left text-xs text-blue-950 flex flex-col gap-1.5 shadow-2xs max-w-md">
                          <p className="text-[11px] text-slate-600">
                            Pasa la tarjeta de débito o crédito por tu terminal
                            POS físico (Izipay, Niubiz, etc.). Una vez
                            verificado el voucher impreso del POS, presiona{" "}
                            <strong>
                              &quot;Cobrar y Emitir Comprobante&quot;
                            </strong>
                            .
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Configuración de Pagar en Partes (Múltiples Medios de Pago) */}
                    {paymentMethod === "mixto" && (
                      <div className="bg-amber-50/70 p-4 rounded-2xl border border-amber-200 flex flex-col gap-3">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 pb-2 border-b border-amber-200/80">
                          <div>
                            <div className="text-xs font-bold text-amber-950 flex items-center gap-1.5">
                              <CircleDollarSign className="w-4 h-4 text-amber-600" />
                              <span>
                                Pagar en Partes (Múltiples Medios de Pago)
                              </span>
                            </div>
                            <p className="text-[11px] text-amber-800">
                              Divide el total de la cuenta en 2 o más partes con
                              cualquier medio de pago (Efectivo, Yape, Tarjeta
                              POS).
                            </p>
                          </div>
                          <div className="text-xs font-bold text-slate-800 bg-white px-3 py-1 rounded-xl border border-amber-200 shrink-0 self-start sm:self-auto">
                            Total de la Cuenta:{" "}
                            <span className="text-red-700 text-sm font-extrabold">
                              {formatCurrency(counterPaymentTotal)}
                            </span>
                          </div>
                        </div>

                        {/* Listado dinámico de partes de pago */}
                        <div className="flex flex-col gap-2.5 max-h-[58vh] sm:max-h-[500px] overflow-y-auto pr-1">
                          {paymentParts.map((part, index) => {
                            const selectedPaymentType = paymentTypes.find(
                              (t) => t.id === part.paymentTypeId,
                            );
                            const isCash = selectedPaymentType?.name
                              .toLowerCase()
                              .includes("efectivo");
                            const isYape = selectedPaymentType?.name
                              .toLowerCase()
                              .includes("yape");
                            const partAmountNum = Number(part.amount) || 0;

                            const partYapeQr =
                              isYape && partAmountNum > 0 && orderToCharge
                                ? generateDynamicYapeQR({
                                    phone:
                                      restaurantConfig?.yapePhone ||
                                      restaurantConfig?.phone ||
                                      "954316272",
                                    amount: partAmountNum,
                                    merchantName:
                                      restaurantConfig?.yapeName ||
                                      restaurantConfig?.commercialName ||
                                      "Polleria",
                                    orderCode: `${orderToCharge.code}-P${index + 1}`,
                                    customQrImageUrl:
                                      restaurantConfig?.yapeQrImageUrl,
                                  })
                                : null;

                            // Calcular cuánto falta considerando las otras partes
                            const otherSum = paymentParts
                              .filter((p) => p.id !== part.id)
                              .reduce((s, p) => s + (Number(p.amount) || 0), 0);
                            const remainingForThis = Math.max(
                              0,
                              Math.round(
                                (counterPaymentTotal - otherSum) * 100,
                              ) / 100,
                            );

                            return (
                              <div
                                key={part.id}
                                className="bg-white p-2.5 rounded-xl border border-amber-200/90 shadow-2xs flex flex-col gap-2"
                              >
                                <div className="flex items-center gap-2">
                                  <span className="w-6 h-6 rounded-lg bg-amber-100 text-amber-900 text-xs font-bold flex items-center justify-center shrink-0">
                                    #{index + 1}
                                  </span>

                                  {/* Selector de método de pago */}
                                  <div className="flex-1 min-w-[130px]">
                                    <AdaptiveSelect
                                      value={part.paymentTypeId}
                                      onChange={(e) =>
                                        updatePaymentPart(
                                          part.id,
                                          "paymentTypeId",
                                          Number(e.target.value),
                                          "caja",
                                        )
                                      }
                                      className="w-full h-8 text-xs font-semibold bg-slate-50 border border-slate-200 rounded-lg px-2 focus:ring-1 focus:ring-amber-500 focus:outline-none"
                                    >
                                      {paymentTypes.map((tp) => (
                                        <option key={tp.id} value={tp.id}>
                                          {tp.name}
                                        </option>
                                      ))}
                                    </AdaptiveSelect>
                                  </div>

                                  {/* Input del monto de la parte */}
                                  <div className="w-32 shrink-0 relative">
                                    <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[11px] font-bold text-slate-400">
                                      S/
                                    </span>
                                    <Input
                                      type="number"
                                      step="any"
                                      placeholder="0.00"
                                      value={part.amount}
                                      onChange={(e) =>
                                        updatePaymentPart(
                                          part.id,
                                          "monto",
                                          e.target.value,
                                          "caja",
                                        )
                                      }
                                      className="h-8 pl-7 text-xs font-bold text-slate-900 rounded-lg bg-slate-50"
                                    />
                                  </div>

                                  {/* Botón rápido para autocompletar lo que resta para esta parte */}
                                  {remainingForThis > 0 &&
                                    Number(part.amount) !==
                                      remainingForThis && (
                                      <button
                                        type="button"
                                        onClick={() =>
                                          autofillRemaining(
                                            part.id,
                                            counterPaymentTotal,
                                            "caja",
                                          )
                                        }
                                        className="text-[10px] font-bold px-2 py-1.5 bg-amber-100 hover:bg-amber-200 text-amber-900 rounded-lg transition-colors cursor-pointer shrink-0 hidden sm:inline"
                                        title={`Asignar el saldo restante de S/ ${remainingForThis.toFixed(2)}`}
                                      >
                                        = S/ {remainingForThis.toFixed(2)}
                                      </button>
                                    )}

                                  {/* Botón eliminar parte (si hay más de 2) */}
                                  {paymentParts.length > 2 && (
                                    <button
                                      type="button"
                                      onClick={() =>
                                        removePaymentPart(part.id, "caja")
                                      }
                                      className="p-1.5 text-slate-400 hover:text-rose-600 rounded-lg transition-colors cursor-pointer shrink-0"
                                      title="Eliminar esta parte"
                                    >
                                      <Trash2 className="w-4 h-4" />
                                    </button>
                                  )}
                                </div>

                                {/* Helper para Efectivo: Vuelto si el cliente entrega un billete más grande */}
                                {isCash && Number(part.amount) > 0 && (
                                  <div className="flex items-center gap-2 pt-1 border-t border-slate-100 text-[11px] text-slate-600">
                                    <span className="text-[10px] text-slate-500 font-semibold">
                                      ¿Cliente paga con billete mayor?
                                    </span>
                                    <div className="flex items-center gap-1.5">
                                      <Input
                                        type="number"
                                        step="any"
                                        placeholder="Billete (ej: 20)"
                                        value={part.cashGiven || ""}
                                        onChange={(e) =>
                                          updatePaymentPart(
                                            part.id,
                                            "cashGiven",
                                            e.target.value,
                                            "caja",
                                          )
                                        }
                                        className="h-6 w-24 text-[10px] rounded px-1.5 bg-slate-50"
                                      />
                                      {Number(part.cashGiven) >
                                        Number(part.amount) && (
                                        <span className="text-emerald-700 font-bold text-[10px]">
                                          Vuelto: S/{" "}
                                          {(
                                            Number(part.cashGiven) -
                                            Number(part.amount)
                                          ).toFixed(2)}
                                        </span>
                                      )}
                                    </div>
                                  </div>
                                )}

                                {/* Helper para Yape: QR Oficial / Adaptado para esta parte */}
                                {isYape && partAmountNum > 0 && partYapeQr && (
                                  <div className="p-3 bg-gradient-to-br from-purple-50 to-indigo-50/70 border border-purple-200 rounded-xl flex flex-col sm:flex-row items-center sm:items-start gap-3.5 pt-2.5 text-center sm:text-left shadow-2xs">
                                    <div className="p-1.5 bg-white border border-purple-300 rounded-xl shadow-xs shrink-0 flex flex-col items-center">
                                      {/* eslint-disable-next-line @next/next/no-img-element */}
                                      <img
                                        src={partYapeQr.qrImageUrl}
                                        alt={`QR Yape Parte #${index + 1}`}
                                        className="w-28 h-28 sm:w-32 sm:h-32 object-contain rounded-lg bg-white p-0.5"
                                      />
                                      <span className="text-[10px] text-purple-900 font-black mt-1">
                                        {partYapeQr.amountFormatted}
                                      </span>
                                    </div>
                                    <div className="flex flex-col gap-1.5 text-left text-xs text-purple-950 flex-1 min-w-0">
                                      <div className="flex items-center justify-center sm:justify-start gap-1.5 flex-wrap">
                                        <span className="px-2 py-0.5 rounded-full text-[9px] font-black bg-purple-600 text-white shadow-2xs">
                                          YAPE PARTE #{index + 1}
                                        </span>
                                        <span className="font-extrabold text-purple-900 text-xs">
                                          Monto: S/ {partAmountNum.toFixed(2)}
                                        </span>
                                        {partYapeQr.isCustomImage && (
                                          <span className="text-[9.5px] bg-emerald-100 text-emerald-800 font-bold px-1.5 py-0.2 rounded-full">
                                            ✓ QR Oficial
                                          </span>
                                        )}
                                      </div>
                                      <p className="text-[11px] text-purple-800 leading-snug">
                                        El comensal #{index + 1} debe escanear
                                        el QR desde su app Yape e ingresar el
                                        monto exacto de{" "}
                                        <strong>
                                          S/ {partAmountNum.toFixed(2)}
                                        </strong>
                                        .
                                      </p>
                                      <div className="p-2 bg-white rounded-lg border border-purple-100 text-[10.5px] flex flex-col gap-1 shadow-2xs">
                                        <div className="flex items-center justify-between">
                                          <span className="text-slate-500 font-medium">
                                            Celular Yape:
                                          </span>
                                          <div className="flex items-center gap-1">
                                            <span className="font-mono font-bold text-purple-950">
                                              {partYapeQr.phoneDisplay ||
                                                partYapeQr.phoneClean}
                                            </span>
                                            <button
                                              type="button"
                                              onClick={() => {
                                                navigator.clipboard.writeText(
                                                  partYapeQr.phoneClean,
                                                );
                                                toast.success(
                                                  "Celular copiado.",
                                                );
                                              }}
                                              className="p-0.5 hover:bg-purple-100 rounded text-purple-700 cursor-pointer"
                                              title="Copiar celular"
                                            >
                                              <Copy className="w-3 h-3" />
                                            </button>
                                          </div>
                                        </div>
                                        <div className="flex items-center justify-between border-t border-purple-50 pt-1">
                                          <span className="text-slate-500 font-medium">
                                            Titular:
                                          </span>
                                          <span className="font-bold text-slate-800 truncate">
                                            {partYapeQr.merchantName}
                                          </span>
                                        </div>
                                      </div>
                                    </div>
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>

                        {/* Evidencia fotográfica Yape en Pago en Partes (Caja) */}
                        {paymentParts.some((p) => {
                          const tp = paymentTypes.find(
                            (t) => t.id === p.paymentTypeId,
                          );
                          return tp?.name.toLowerCase().includes("yape");
                        }) && (
                          <div className="bg-white border-2 border-purple-200 rounded-xl p-2.5 flex flex-col gap-1.5 shadow-2xs">
                            <div className="flex items-center justify-between">
                              <span className="text-[11px] font-bold text-purple-950 flex items-center gap-1">
                                <Camera className="w-3.5 h-3.5 text-purple-700" />
                                <span>
                                  Foto Comprobante Yape (Evidencia S3):
                                </span>
                              </span>
                              {counterYapeProofImage && (
                                <Badge className="bg-emerald-600 text-white text-[9px] font-bold px-1.5 py-0.2">
                                  ✓ Capturada
                                </Badge>
                              )}
                            </div>
                            {!counterYapeProofImage ? (
                              <label
                                htmlFor="counter-parts-camera-input"
                                className="py-1.5 px-3 bg-purple-100 hover:bg-purple-200 text-purple-900 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
                              >
                                <Camera className="w-3.5 h-3.5" />
                                <span>📸 Tomar Foto al Comprobante Yape</span>
                                <input
                                  id="counter-parts-camera-input"
                                  type="file"
                                  accept="image/*"
                                  capture="environment"
                                  className="hidden"
                                  onChange={(e) => {
                                    const file = e.target.files?.[0];
                                    if (!file) return;
                                    if (file.size > 5 * 1024 * 1024) {
                                      toast.error(
                                        "La imagen no debe superar los 5MB.",
                                      );
                                      return;
                                    }
                                    const reader = new FileReader();
                                    reader.onload = (ev) => {
                                      const b64 = ev.target?.result as string;
                                      if (b64) {
                                        setCounterYapeProofImage(b64);
                                        toast.success(
                                          "Foto del comprobante capturada.",
                                        );
                                      }
                                    };
                                    reader.readAsDataURL(file);
                                  }}
                                />
                              </label>
                            ) : (
                              <div className="flex items-center gap-2 p-1.5 bg-purple-50 rounded-lg border border-purple-200">
                                {/* eslint-disable-next-line @next/next/no-img-element */}
                                <img
                                  src={counterYapeProofImage}
                                  alt="Foto comprobante"
                                  className="w-10 h-10 object-cover rounded-md border border-purple-300 shrink-0"
                                />
                                <div className="flex-1 min-w-0 flex items-center justify-between text-[10px]">
                                  <span className="text-slate-600 font-medium truncate">
                                    Foto lista para anexar en S3
                                  </span>
                                  <button
                                    type="button"
                                    onClick={() => setCounterYapeProofImage("")}
                                    className="text-rose-600 font-bold hover:underline ml-2 cursor-pointer"
                                  >
                                    Quitar
                                  </button>
                                </div>
                              </div>
                            )}
                          </div>
                        )}

                        {/* Botón para agregar una nueva parte */}
                        <div className="flex items-center justify-between pt-1">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => addPaymentPart("caja")}
                            className="text-xs font-bold text-amber-900 border-amber-300 hover:bg-amber-100/70 h-8 rounded-xl cursor-pointer"
                          >
                            <Plus className="w-3.5 h-3.5 mr-1" />
                            <span>Agregar otra forma de pago</span>
                          </Button>

                          <span className="text-[10px] text-amber-800 hidden sm:inline">
                            Ingresa montos hasta cubrir el 100% de la cuenta.
                          </span>
                        </div>

                        {/* Balance y validación en tiempo real */}
                        {(() => {
                          const covered =
                            Math.round(
                              paymentParts.reduce(
                                (sum, p) => sum + (Number(p.amount) || 0),
                                0,
                              ) * 100,
                            ) / 100;
                          const difference =
                            Math.round((counterPaymentTotal - covered) * 100) /
                            100;
                          const isExact =
                            Math.abs(difference) <= 0.05 && covered > 0;
                          const percent =
                            counterPaymentTotal > 0
                              ? Math.min(
                                  100,
                                  Math.round(
                                    (covered / counterPaymentTotal) * 100,
                                  ),
                                )
                              : 0;

                          return (
                            <div className="bg-white p-3 rounded-xl border border-amber-200 flex flex-col gap-2 text-xs">
                              {/* Barra visual de progreso */}
                              <div>
                                <div className="flex justify-between text-[11px] font-semibold text-slate-600 mb-1">
                                  <span>Progreso del Pago: {percent}%</span>
                                  <span>
                                    Suma de Partes:{" "}
                                    <strong className="text-slate-900">
                                      S/ {covered.toFixed(2)}
                                    </strong>{" "}
                                    de{" "}
                                    <strong className="text-red-700">
                                      {formatCurrency(counterPaymentTotal)}
                                    </strong>
                                  </span>
                                </div>
                                <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden flex">
                                  <div
                                    className={`h-full transition-all duration-300 ${
                                      isExact
                                        ? "bg-emerald-500"
                                        : difference > 0
                                          ? "bg-amber-500"
                                          : "bg-rose-500"
                                    }`}
                                    style={{
                                      width: `${Math.min(100, percent)}%`,
                                    }}
                                  />
                                </div>
                              </div>

                              <div className="flex items-center justify-between pt-1 border-t border-slate-100">
                                {isExact ? (
                                  <div className="flex items-center gap-1.5 text-emerald-700 font-bold">
                                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                                    <span>
                                      ¡Excelente! Cuenta 100% cubierta con las
                                      partes indicadas.
                                    </span>
                                  </div>
                                ) : difference > 0 ? (
                                  <div className="flex items-center gap-1.5 text-amber-800 font-bold">
                                    <AlertCircle className="w-4 h-4 text-amber-600" />
                                    <span>
                                      Falta cubrir: S/ {difference.toFixed(2)}
                                    </span>
                                  </div>
                                ) : (
                                  <div className="flex items-center gap-1.5 text-rose-700 font-bold">
                                    <AlertCircle className="w-4 h-4 text-rose-600" />
                                    <span>
                                      Las partes exceden el total por: S/{" "}
                                      {Math.abs(difference).toFixed(2)}
                                    </span>
                                  </div>
                                )}

                                {isExact ? (
                                  <Badge className="bg-emerald-600 text-white font-bold text-[10px]">
                                    Listo para cobrar
                                  </Badge>
                                ) : (
                                  <Badge
                                    variant="outline"
                                    className="text-[10px] text-slate-500"
                                  >
                                    Ajuste requerido
                                  </Badge>
                                )}
                              </div>
                            </div>
                          );
                        })()}
                      </div>
                    )}

                    {/* Totales con desglose de IGV (18%) */}
                    <div className="bg-slate-100 p-3.5 rounded-xl border border-slate-200 flex flex-col gap-1 text-xs">
                      <div className="flex justify-between text-slate-600">
                        <span>Subtotal Base Imponible:</span>
                        <span className="font-semibold">
                          S/ {counterBreakdown.subtotal.toFixed(2)}
                        </span>
                      </div>
                      <div className="flex justify-between text-slate-600">
                        <span>IGV (18% incluido):</span>
                        <span className="font-semibold">
                          S/ {counterBreakdown.igv.toFixed(2)}
                        </span>
                      </div>
                      <div className="flex justify-between text-slate-900 font-extrabold text-base pt-1 border-t border-slate-200 mt-1">
                        <span>TOTAL A PAGAR:</span>
                        <span className="text-red-700">
                          {formatCurrency(counterPaymentTotal)}
                        </span>
                      </div>
                    </div>

                    {/* Botón de Confirmación y Cierre de Venta */}
                    <Button
                      data-testid="cobrar-emitir-btn"
                      onClick={executeCounterPayment}
                      disabled={processingSale}
                      className="w-full bg-red-700 hover:bg-red-800 text-white font-bold text-sm h-11 rounded-xl flex items-center justify-center gap-2 shadow-md cursor-pointer"
                    >
                      {processingSale ? (
                        <>
                          <RefreshCw className="w-4 h-4 animate-spin" />
                          <span>Procesando Venta y Liberando Mesa...</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 className="w-5 h-5" />
                          <span>Emitir Comprobante y Cobrar en Ventanilla</span>
                        </>
                      )}
                    </Button>
                  </div>
                )}
              </Card>
            </div>
          </div>
        </main>
      )}
    </>
  );
}
