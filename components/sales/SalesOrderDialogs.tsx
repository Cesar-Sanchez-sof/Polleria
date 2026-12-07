"use client";

import { AdaptiveSelect } from "@/components/ui/searchable-select";
import { sanitizePersonName } from "@/lib/utils/person-name";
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
  Utensils,
  Plus,
  CheckCircle2,
  Camera,
  Search,
  Trash2,
  Send,
  RefreshCw,
  Users,
  CreditCard,
  Cpu,
  Loader2,
  Receipt,
  Banknote,
  QrCode,
  Smartphone,
  Printer,
  ShieldCheck,
  Clock,
  CircleDollarSign,
  AlertCircle,
  FileText,
  Copy,
  XCircle,
  GlassWater,
} from "lucide-react";
import { toast } from "sonner";
import { formatCurrency } from "@/lib/services/sales/tables.service";

import { isBeverage } from "@/lib/utils/product-category";

import { generateDynamicYapeQR } from "@/lib/utils/yape-qr";
import type { SalesManagementController } from "@/components/sales/useSalesManagement";

function getOrderDialogTitle(
  isEditing: boolean,
  isTakeaway: boolean,
  tableNumber?: number,
): string {
  if (isEditing) return "Modificar Comanda Activa";
  if (isTakeaway) return "Nuevo Pedido Para Llevar (Ventanilla)";
  return `Comanda de Salón — Mesa ${tableNumber}`;
}

function getItemNoteBadgeClass(notes: string): string {
  const lower = notes.toLowerCase();
  if (lower.includes("helada")) {
    return "bg-blue-100 text-blue-800 border border-blue-200";
  }
  if (lower.includes("sin helar")) {
    return "bg-amber-100 text-amber-800 border border-amber-200";
  }
  return "text-amber-700 bg-amber-50";
}

const ORDER_STATUS_BADGE_CLASSES: Record<string, string> = {
  Served: "bg-cyan-600 text-white",
  Ready: "bg-purple-600 text-white",
  Preparing: "bg-amber-500 text-white",
};

const ORDER_STATUS_LABELS: Record<string, string> = {
  Served: "Servido",
  Ready: "Listo para servir",
  Preparing: "En Preparación",
};

const CARD_SIM_BUTTON_CLASSES: Record<string, string> = {
  reading: "bg-amber-500 text-white animate-pulse",
  approved: "bg-emerald-600 text-white",
};

function renderCardSimContent(cardSimStep: string, total: number) {
  if (cardSimStep === "reading") {
    return (
      <>
        <Loader2 className="w-4 h-4 animate-spin text-white" />
        <span>Leyendo Chip... Conectando con Pasarela...</span>
      </>
    );
  }
  if (cardSimStep === "approved") {
    return (
      <>
        <CheckCircle2 className="w-4 h-4 text-white" />
        <span>¡Cobro Aprobado! Finalizando venta...</span>
      </>
    );
  }
  return (
    <>
      <CreditCard className="w-4 h-4 text-white" />
      <span>💳 Simular Lectura de Tarjeta y Cobrar ({formatCurrency(total)})</span>
    </>
  );
}

function renderWaiterMixedBadge(
  isExact: boolean,
  difference: number,
) {
  if (isExact) {
    return (
      <Badge className="bg-emerald-600 text-white font-bold text-[10px]">
        ✓ 100% Cubierto
      </Badge>
    );
  }
  if (difference > 0) {
    return (
      <Badge className="bg-amber-600 text-white font-bold text-[10px]">
        Falta: S/ {difference.toFixed(2)}
      </Badge>
    );
  }
  return (
    <Badge className="bg-rose-600 text-white font-bold text-[10px]">
      Excede: S/ {Math.abs(difference).toFixed(2)}
    </Badge>
  );
}

export function SalesOrderDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  return (
    <>
      <OrderTakeDialog controller={controller} />
      <ViewOrderDialog controller={controller} />
      <WaiterPaymentDialog controller={controller} />
      <NewCustomerDialog controller={controller} />
      <NotesAndDrinkDialogs controller={controller} />
      <TicketAndCancelDialogs controller={controller} />
    </>
  );
}

function OrderTakeDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    tables,
    orderModalOpen,
    setOrderModalOpen,
    isEditing,
    selectedTable,
    additionalTables,
    setAdditionalTables,
    isTakeaway,
    tableNote,
    setTableNote,
    selectedCategory,
    setSelectedCategory,
    orderItems,
    setOrderItems,
    savingOrder,
    setNoteIndex,
    setNoteText,
    setNotesModalOpen,
    filteredProducts,
    orderTotal,
    addOrderItem,
    getProductMaxQty,
    orderedQtyOf,
    changeItemQuantity,
    deleteItem,
    saveOrder,
  } = controller;
  return (
      <Dialog open={orderModalOpen} onOpenChange={setOrderModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-2xl md:max-w-3xl max-h-[90vh] overflow-y-auto rounded-2xl p-4 sm:p-6 bg-white">
          <DialogHeader className="pb-3 border-b border-slate-200">
            <DialogTitle className="text-base font-bold text-slate-900 flex flex-col sm:flex-row sm:items-center justify-between gap-2 pr-8">
              <span className="flex items-center gap-2 min-w-0">
                <Utensils className="w-5 h-5 text-red-700 shrink-0" />
                <span className="truncate">
                  {getOrderDialogTitle(
                    isEditing,
                    isTakeaway,
                    selectedTable?.number,
                  )}
                </span>
              </span>
              <span className="text-xs font-mono font-bold text-red-700 bg-red-50 px-2 py-1 rounded-lg shrink-0 self-start sm:self-auto">
                Total: {formatCurrency(orderTotal)}
              </span>
            </DialogTitle>
          </DialogHeader>

          {/* Categorías y Filtro */}
          <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-2">
            {[
              { id: "todos", label: "Todos" },
              { id: "pollos", label: "Pollos a la Brasa" },
              { id: "adicionales", label: "Guarniciones" },
              { id: "bebidas", label: "Bebidas" },
              { id: "otros", label: "Otros" },
            ].map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => setSelectedCategory(cat.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold whitespace-nowrap transition-colors cursor-pointer ${
                  selectedCategory === cat.id
                    ? "bg-red-700 text-white shadow-xs"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {cat.label}
              </button>
            ))}
          </div>

          {/* Grid de productos de la carta */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 max-h-56 overflow-y-auto p-1 border rounded-xl bg-slate-50/50">
            {filteredProducts.map((product) => {
              const max = getProductMaxQty(product.id);
              const remaining =
                max === null ? null : max - orderedQtyOf(product.id);
              const soldOut = remaining !== null && remaining <= 0;
              return (
                <button
                  type="button"
                  key={product.id}
                  data-testid={`producto-${product.id}`}
                  disabled={soldOut}
                  onClick={() => addOrderItem(product)}
                  className={`text-left bg-white p-2.5 rounded-xl border border-slate-200 flex flex-col justify-between transition-all ${
                    soldOut
                      ? "opacity-50 cursor-not-allowed"
                      : "hover:border-red-400 hover:shadow-xs cursor-pointer"
                  }`}
                >
                  <div>
                    <h4 className="font-bold text-xs text-slate-900 line-clamp-1">
                      {product.name}
                    </h4>
                    <p className="text-[10px] text-slate-500 line-clamp-1 mt-0.5">
                      {product.description}
                    </p>
                  </div>
                  <div className="flex items-center justify-between mt-2 pt-1 border-t border-slate-100">
                    <span className="font-bold text-xs text-red-700">
                      S/ {product.price.toFixed(2)}
                    </span>
                    {soldOut ? (
                      <span className="text-[10px] font-bold text-rose-700 bg-rose-50 border border-rose-200 px-1.5 py-0.5 rounded-md">
                        Agotado
                      </span>
                    ) : (
                      <span className="text-[10px] font-bold text-white bg-red-700 px-1.5 py-0.5 rounded-md">
                        + Añadir{remaining !== null ? ` · ${remaining}` : ""}
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Resumen de Ítems Seleccionados */}
          <div className="mt-3">
            <span className="text-xs font-bold text-slate-700 block mb-1">
              Productos Seleccionados en la Comanda ({orderItems.length}
              {orderItems.length > 0
                ? ` · ${orderItems.reduce((sum, it) => sum + it.quantity, 0)} unid.`
                : ""}
              ):
            </span>
            {orderItems.length === 0 ? (
              <p className="text-xs text-slate-400 italic py-2 text-center">
                Toca cualquier producto de la lista superior para agregarlo.
              </p>
            ) : (
              <div className="flex flex-col gap-1.5 max-h-44 overflow-y-auto pr-1">
                {orderItems.map((item, idx) => (
                  <div
                    key={`${item.productId}-${item.notes ?? ""}-${item.unitPrice}`}
                    className="flex items-center justify-between bg-slate-50 p-2 rounded-xl border border-slate-200 text-xs"
                  >
                    <div className="flex-1 mr-2">
                      <span className="font-bold text-slate-900 block line-clamp-1">
                        {item.name}
                      </span>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-[11px] text-slate-500">
                          Unit: S/ {item.unitPrice.toFixed(2)}
                        </span>
                        {getProductMaxQty(item.productId) !== null && (
                          <span
                            className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                              orderedQtyOf(item.productId) >=
                              (getProductMaxQty(item.productId) ?? 0)
                                ? "bg-rose-50 text-rose-700 border border-rose-200"
                                : "bg-slate-100 text-slate-600"
                            }`}
                            title="Máximo de unidades que se pueden vender según el stock en cocina"
                          >
                            Máx. {getProductMaxQty(item.productId)}
                          </span>
                        )}
                        {item.notes && (
                          <span
                            className={`text-[10px] font-bold px-1.5 py-0.5 rounded flex items-center gap-1 ${getItemNoteBadgeClass(item.notes)}`}
                          >
                            {item.notes.toLowerCase().includes("helada") &&
                              "❄️"}
                            {item.notes.toLowerCase().includes("sin helar") &&
                              "🥤"}
                            {item.notes}
                          </span>
                        )}
                        {isBeverage(item.name) && (
                          <button
                            type="button"
                            onClick={() => {
                              const isCold = (item.notes || "")
                                .toLowerCase()
                                .includes("helada");
                              const newTemp = isCold ? "Sin helar" : "Helada";
                              setOrderItems((prev) =>
                                prev.map((it, i) =>
                                  i === idx ? { ...it, notes: newTemp } : it,
                                ),
                              );
                              toast.info(`Temperatura cambiada a: ${newTemp}`);
                            }}
                            className="text-[10px] text-blue-600 hover:underline cursor-pointer font-semibold"
                            title="Alternar entre Helada y Sin helar"
                          >
                            {(item.notes || "").toLowerCase().includes("helada")
                              ? "Cambiar a Sin helar"
                              : "Cambiar a Helada"}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            setNoteIndex(idx);
                            setNoteText(item.notes);
                            setNotesModalOpen(true);
                          }}
                          className="text-[10px] text-slate-500 hover:underline cursor-pointer"
                        >
                          Nota
                        </button>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <div className="flex items-center gap-1 bg-white border border-slate-200 rounded-lg p-0.5">
                        <button
                          type="button"
                          onClick={() => changeItemQuantity(idx, -1)}
                          className="w-6 h-6 rounded bg-slate-100 hover:bg-slate-200 text-xs font-bold text-slate-700 flex items-center justify-center cursor-pointer"
                        >
                          -
                        </button>
                        <span className="w-6 text-center font-bold font-mono">
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          onClick={() => changeItemQuantity(idx, 1)}
                          disabled={
                            getProductMaxQty(item.productId) !== null &&
                            orderedQtyOf(item.productId) >=
                              (getProductMaxQty(item.productId) ?? 0)
                          }
                          className="w-6 h-6 rounded bg-slate-100 hover:bg-slate-200 text-xs font-bold text-slate-700 flex items-center justify-center cursor-pointer disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          +
                        </button>
                      </div>

                      <span className="font-extrabold text-slate-900 w-16 text-right font-mono">
                        S/ {(item.unitPrice * item.quantity).toFixed(2)}
                      </span>

                      <button
                        type="button"
                        onClick={() => deleteItem(idx)}
                        className="p-1 text-slate-400 hover:text-red-600 cursor-pointer"
                        title="Eliminar plato"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Observación general */}
          <div className="mt-2">
            <label htmlFor="order-table-note" className="text-xs font-bold text-slate-700 block mb-1">
              Observaciones de la Comanda / Mesa:
            </label>
            <Input
              id="order-table-note"
              placeholder="Ej: Mesa con niños pequeños, traer servilletas extra, etc."
              value={tableNote}
              onChange={(e) => setTableNote(e.target.value)}
              className="bg-slate-50 text-xs h-8 rounded-lg"
            />
          </div>

          {/* Selección de Mesas Unidas (cuando el cliente ocupa más de 1 mesa) */}
          {!isTakeaway && !isEditing && selectedTable && (
            <div className="mt-2 p-2.5 rounded-xl border border-slate-200 bg-slate-50/70">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-slate-500" />
                  <span>
                    Unir mesa(s) adicional(es) para este cliente (Opcional):
                  </span>
                </span>
                {additionalTables.length > 0 && (
                  <Badge className="bg-amber-100 text-amber-900 border-amber-300 text-[10px] font-bold">
                    +{additionalTables.length} unida(s)
                  </Badge>
                )}
              </div>
              <div className="flex items-center gap-1.5 flex-wrap">
                {tables
                  .filter((m) => !m.occupied && m.id !== selectedTable.id)
                  .map((m) => {
                    const isSelected = additionalTables.includes(m.id);
                    return (
                      <button
                        key={m.id}
                        type="button"
                        onClick={() => {
                          setAdditionalTables((prev) =>
                            isSelected
                              ? prev.filter((id) => id !== m.id)
                              : [...prev, m.id],
                          );
                        }}
                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition-all cursor-pointer ${
                          isSelected
                            ? "bg-amber-500 text-white border-amber-600 shadow-xs ring-2 ring-amber-300"
                            : "bg-white text-slate-700 border-slate-200 hover:bg-slate-100"
                        }`}
                      >
                        + Mesa {m.number} (Aforo {m.capacity})
                      </button>
                    );
                  })}
                {tables.filter((m) => !m.occupied && m.id !== selectedTable.id)
                  .length === 0 && (
                  <span className="text-[11px] text-slate-400 italic">
                    No hay otras tables disponibles en el salón para unir.
                  </span>
                )}
              </div>
            </div>
          )}

          <DialogFooter className="flex gap-2 mt-4 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setOrderModalOpen(false)}
              className="text-xs font-semibold rounded-xl"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              data-testid="enviar-cocina-btn"
              onClick={() => void saveOrder()}
              disabled={savingOrder || orderItems.length === 0}
              className="bg-red-700 hover:bg-red-800 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
            >
              {savingOrder ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Enviando...</span>
                </>
              ) : (
                <>
                  <Send className="w-3.5 h-3.5" />
                  <span>
                    {isEditing
                      ? "Guardar Cambios"
                      : "Confirmar y Enviar a Cocina"}
                  </span>
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
  );
}

function ViewOrderDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const { viewOrderModal, setViewOrderModal, openEditOrder } = controller;
  return (
      <Dialog
        open={viewOrderModal.open}
        onOpenChange={(open) =>
          setViewOrderModal((prev) => ({ ...prev, open }))
        }
      >
        <DialogContent className="w-[95vw] sm:max-w-lg rounded-2xl p-4 sm:p-6 bg-white">
          <DialogHeader className="pb-3 border-b border-slate-200">
            <DialogTitle className="text-base font-bold text-slate-900 flex items-center justify-between pr-8">
              <span className="flex items-center gap-2">
                <Utensils className="w-5 h-5 text-red-700" />
                <span>
                  {viewOrderModal.tableName ||
                    (viewOrderModal.order?.table
                      ? `Mesa #${viewOrderModal.order.table.number}`
                      : "Pedido")}
                </span>
              </span>
              {viewOrderModal.order && (
                <Badge
                  className={
                    ORDER_STATUS_BADGE_CLASSES[viewOrderModal.order.status] ??
                    "bg-blue-600 text-white"
                  }
                >
                  {ORDER_STATUS_LABELS[viewOrderModal.order.status] ??
                    "Recibido"}
                </Badge>
              )}
            </DialogTitle>
          </DialogHeader>

          {viewOrderModal.order && (
            <div className="flex flex-col gap-4 mt-2">
              <div className="flex items-center justify-between text-xs text-slate-500 bg-slate-50 p-2.5 rounded-xl border border-slate-200">
                <span className="font-mono font-bold text-slate-800">
                  Comanda: {viewOrderModal.order.code}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5 text-slate-400" />
                  {new Date(viewOrderModal.order.orderedAt).toLocaleTimeString(
                    "es-PE",
                    {
                      hour: "2-digit",
                      minute: "2-digit",
                    },
                  )}
                </span>
              </div>

              {viewOrderModal.order.notes && (
                <div className="text-xs bg-amber-50 border border-amber-200/80 p-2.5 rounded-xl text-amber-900">
                  <strong className="block text-[11px] uppercase tracking-wider text-amber-800 mb-0.5">
                    Observación de la Mesa:
                  </strong>
                  &quot;{viewOrderModal.order.notes}&quot;
                </div>
              )}

              <div>
                <span className="text-xs font-bold text-slate-800 block mb-2">
                  Platos y Productos Ordenados (
                  {viewOrderModal.order.items.length}):
                </span>
                <div className="flex flex-col gap-1.5 max-h-56 overflow-y-auto pr-1">
                  {viewOrderModal.order.items.map((it) => (
                    <div
                      key={`${it.productId ?? it.name}-${it.quantity}-${it.unitPrice}`}
                      className="flex items-center justify-between bg-slate-50 p-2.5 rounded-xl border border-slate-200 text-xs"
                    >
                      <div className="flex-1 mr-2">
                        <span className="font-bold text-slate-900 block">
                          <span className="text-red-700 mr-1.5 font-mono">
                            {it.quantity}x
                          </span>
                          {it.name || (it as any).productName}
                        </span>
                        <div className="flex items-center gap-2 mt-0.5 text-[11px] text-slate-500">
                          <span>Unitario: S/ {it.unitPrice.toFixed(2)}</span>
                          {it.notes && (
                            <span className="text-[10px] text-amber-700 bg-amber-100/60 px-1.5 py-0.2 rounded italic">
                              &quot;{it.notes}&quot;
                            </span>
                          )}
                        </div>
                      </div>
                      <span className="font-bold text-slate-900 font-mono text-sm shrink-0">
                        S/ {it.subtotal.toFixed(2)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-slate-100 p-3 rounded-xl border border-slate-200 flex flex-col gap-1 text-xs">
                <div className="flex justify-between text-slate-600">
                  <span>Subtotal Base (sin IGV):</span>
                  <span className="font-semibold">
                    S/ {(viewOrderModal.order.total / 1.18).toFixed(2)}
                  </span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>IGV (18% incluido):</span>
                  <span className="font-semibold">
                    S/{" "}
                    {(
                      viewOrderModal.order.total -
                      viewOrderModal.order.total / 1.18
                    ).toFixed(2)}
                  </span>
                </div>
                <div className="flex justify-between text-slate-900 font-extrabold text-base pt-1 border-t border-slate-200 mt-1">
                  <span>TOTAL DE LA CUENTA:</span>
                  <span className="text-red-700">
                    {formatCurrency(viewOrderModal.order.total)}
                  </span>
                </div>
              </div>

              <DialogFooter className="flex gap-2 pt-2 border-t border-slate-200">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    setViewOrderModal((prev) => ({ ...prev, open: false }))
                  }
                  className="text-xs font-semibold rounded-xl"
                >
                  Cerrar
                </Button>
                <Button
                  size="sm"
                  onClick={() => {
                    const order = viewOrderModal.order;
                    setViewOrderModal({ open: false, order: null });
                    if (order) {
                      openEditOrder({
                        id: order.id,
                        tableNote: order.notes,
                        items: order.items,
                        orderType: order.orderType,
                        status: order.status,
                        table: order.table,
                      });
                    }
                  }}
                  className="bg-red-700 hover:bg-red-800 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>+ Adicionar más platos</span>
                </Button>
              </DialogFooter>
            </div>
          )}
        </DialogContent>
      </Dialog>
  );
}

function WaiterPaymentDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    paymentTypes,
    restaurantConfig,
    yapeOperationCode,
    setYapeOperationCode,
    waiterYapeProofImage,
    setWaiterYapeProofImage,
    waiterPaymentModalOpen,
    setWaiterPaymentModalOpen,
    waiterPaymentOrder,
    waiterPaymentMethod,
    setWaiterPaymentMethod,
    waiterPaymentParts,
    waiterAmountGiven,
    setWaiterAmountGiven,
    processingWaiterPayment,
    simulatingCard,
    cardSimStep,
    waiterVoucherType,
    setWaiterVoucherType,
    waiterCustomerDoc,
    setWaiterCustomerDoc,
    waiterCustomerName,
    setWaiterCustomerName,
    lookingUpDoc,
    lookupIdentityDocument,
    waiterChangeDue,
    waiterYapeQr,
    addPaymentPart,
    removePaymentPart,
    updatePaymentPart,
    autofillRemaining,
    handleSimulateCardPayment,
    executeWaiterPayment,
  } = controller;
  return (
      <Dialog
        open={waiterPaymentModalOpen}
        onOpenChange={setWaiterPaymentModalOpen}
      >
        <DialogContent className="w-[96vw] sm:max-w-xl md:max-w-4xl lg:max-w-5xl xl:max-w-6xl max-h-[92vh] overflow-y-auto rounded-3xl p-4 sm:p-6 bg-white shadow-2xl">
          <DialogHeader className="pb-3 border-b border-slate-200">
            <DialogTitle className="text-base sm:text-lg font-bold text-slate-900 flex items-center justify-between pr-8">
              <span className="flex items-center gap-2">
                <Smartphone className="w-5 h-5 text-emerald-600" />
                <span>Cobro Móvil / Mozo</span>
                <span className="hidden sm:inline-block text-xs font-normal text-slate-400">
                  • Facturación y Cierre de Mesa
                </span>
              </span>
              {waiterPaymentOrder?.table && (
                <Badge className="bg-red-700 hover:bg-red-800 text-white font-bold text-xs sm:text-sm px-3 py-1 rounded-xl shadow-xs">
                  Mesa {waiterPaymentOrder.table.number}
                </Badge>
              )}
            </DialogTitle>
          </DialogHeader>

          {waiterPaymentOrder && (
            <div className="flex flex-col gap-4 mt-2">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-start">
                {/* ========================================================= */}
                {/* COLUMNA IZQUIERDA: RESUMEN DE CUENTA & COMPROBANTE FISCAL */}
                {/* ========================================================= */}
                <div className="md:col-span-5 flex flex-col gap-3.5">
                  {/* Tarjeta de Importe Total */}
                  <div className="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white p-4 rounded-2xl text-center shadow-md border border-slate-700/60 relative overflow-hidden">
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
                        {waiterPaymentOrder.items.length === 1
                          ? "producto"
                          : "productos"}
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
                      <span className="text-[11px] text-slate-400 font-medium">
                        Subtotal
                      </span>
                    </div>

                    <div className="max-h-36 sm:max-h-44 overflow-y-auto pr-1 flex flex-col gap-1.5 divide-y divide-slate-100">
                      {waiterPaymentOrder.items.length === 0 ? (
                        <p className="text-xs text-slate-400 py-2 text-center">
                          Sin productos registrados
                        </p>
                      ) : (
                        waiterPaymentOrder.items.map((it) => (
                          <div
                            key={`${it.productId ?? it.name}-${it.quantity}-${it.subtotal}`}
                            className="pt-1.5 first:pt-0 flex items-start justify-between text-xs"
                          >
                            <div className="flex items-start gap-1.5 min-w-0 pr-2">
                              <span className="font-bold text-red-700 font-mono shrink-0">
                                {it.quantity}x
                              </span>
                              <div className="min-w-0">
                                <span className="text-slate-800 font-medium truncate block">
                                  {it.name || (it as any).dishName}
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
                            waiterVoucherType === "Factura"
                              ? "text-amber-900"
                              : "text-emerald-900"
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
                            waiterVoucherType === "Factura"
                              ? "Ej: 20601234567"
                              : "Ej: 47829103 (o en blanco)"
                          }
                          value={waiterCustomerDoc}
                          onChange={(e) => {
                            const val = e.target.value.replaceAll(/\D/g, "");
                            setWaiterCustomerDoc(val);
                            if (
                              waiterVoucherType === "Factura" &&
                              val.length === 11
                            ) {
                              void lookupIdentityDocument("ruc", val, "mozo");
                            } else if (
                              waiterVoucherType === "Boleta" &&
                              val.length === 8
                            ) {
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
                            {waiterVoucherType === "Factura"
                              ? "SUNAT"
                              : "RENIEC"}
                          </span>
                        </Button>
                      </div>
                    </div>

                    <div>
                      <label
                        htmlFor="waiter-customer-name"
                        className={`text-[11px] font-bold block mb-1 ${
                          waiterVoucherType === "Factura"
                            ? "text-amber-900"
                            : "text-emerald-900"
                        }`}
                      >
                        {waiterVoucherType === "Factura"
                          ? "Razón Social:"
                          : "Nombre del Cliente:"}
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
                      {waiterVoucherType === "Boleta" &&
                        !waiterCustomerDoc.trim() && (
                          <p className="text-[10px] text-slate-500 mt-1">
                            💡 Si no se ingresa DNI ni nombre, se emitirá
                            automáticamente como{" "}
                            <strong>CLIENTES VARIOS</strong> (DNI: 00000000).
                          </p>
                        )}
                    </div>
                  </div>
                </div>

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

                  {/* MODO 1: TERMINAL POS VIRTUAL */}
                  {waiterPaymentMethod === "pos" && (
                    <div className="bg-gradient-to-br from-blue-50/80 to-indigo-50/60 border border-blue-200 p-4 rounded-2xl flex flex-col items-center text-center gap-3.5 shadow-xs">
                      {/* Tarjeta Visual de Lectura */}
                      <div className="w-full max-w-sm bg-gradient-to-r from-slate-900 via-blue-950 to-slate-900 text-white rounded-2xl p-4 shadow-lg border border-slate-700/60 relative overflow-hidden text-left">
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
                            <span className="text-[8px] text-slate-400 uppercase block">
                              Titular
                            </span>
                            <span className="font-semibold text-white">
                              {waiterCustomerName || "CLIENTE RESTAURANTE"}
                            </span>
                          </div>
                          <div className="text-right">
                            <span className="text-[8px] text-slate-400 uppercase block">
                              Total a Cobrar
                            </span>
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
                          Pasa la tarjeta física por tu POS (Niubiz, Izipay,
                          etc.) o pulsa para simular la lectura de chip y
                          confirmar el cobro.
                        </p>
                      </div>

                      <div className="w-full max-w-md flex flex-col gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => void handleSimulateCardPayment()}
                          disabled={simulatingCard || processingWaiterPayment}
                          className={`w-full py-3 px-4 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition-all shadow-sm cursor-pointer ${
                            CARD_SIM_BUTTON_CLASSES[cardSimStep] ??
                            "bg-blue-600 hover:bg-blue-700 text-white"
                          }`}
                        >
                          {renderCardSimContent(
                            cardSimStep,
                            waiterPaymentOrder.total,
                          )}
                        </button>
                      </div>

                      <div className="flex items-center gap-1 text-[10px] font-bold text-blue-700 bg-white px-2.5 py-1 rounded-full border border-blue-200">
                        <ShieldCheck className="w-3.5 h-3.5 text-blue-600" />
                        <span>Terminal POS Físico Autorizado</span>
                      </div>
                    </div>
                  )}

                  {/* MODO 2: YAPE DIRECTO (QR Y NÚMERO) */}
                  {waiterPaymentMethod === "yape" && (
                    <div className="bg-purple-50/70 border border-purple-200 p-4 rounded-2xl flex flex-col gap-3.5">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 items-start">
                        {/* Subcolumna 1: Datos de Cobro */}
                        <div className="flex flex-col gap-3">
                          <div className="bg-white border border-purple-200 rounded-xl p-3 flex flex-col gap-2.5 text-left shadow-2xs">
                            <div className="flex items-center justify-between border-b border-purple-100 pb-2">
                              <span className="text-[11px] font-bold text-slate-500">
                                Monto Exacto:
                              </span>
                              <div className="flex items-center gap-1.5">
                                <span className="text-base font-black text-purple-900">
                                  {formatCurrency(waiterPaymentOrder.total)}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => {
                                    void navigator.clipboard.writeText(
                                      String(waiterPaymentOrder.total),
                                    );
                                    toast.success(
                                      "Monto copiado al portapapeles.",
                                    );
                                  }}
                                  className="p-1 hover:bg-purple-100 rounded text-purple-700 cursor-pointer"
                                  title="Copiar monto"
                                >
                                  <Copy className="w-3.5 h-3.5" />
                                </button>
                              </div>
                            </div>

                            <div className="flex items-center justify-between border-b border-purple-100 pb-2">
                              <span className="text-[11px] font-bold text-slate-500">
                                Número Yape:
                              </span>
                              <div className="flex items-center gap-1.5">
                                <span className="text-sm font-mono font-black text-purple-900">
                                  {waiterYapeQr?.phoneDisplay ||
                                    waiterYapeQr?.phoneClean ||
                                    "954 316 272"}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => {
                                    void navigator.clipboard.writeText(
                                      waiterYapeQr?.phoneClean || "954316272",
                                    );
                                    toast.success("Número de celular copiado.");
                                  }}
                                  className="p-1 hover:bg-purple-100 rounded text-purple-700 cursor-pointer"
                                  title="Copiar celular"
                                >
                                  <Copy className="w-3.5 h-3.5" />
                                </button>
                              </div>
                            </div>

                            <div className="flex items-center justify-between">
                              <span className="text-[11px] font-bold text-slate-500">
                                Titular de la Cuenta:
                              </span>
                              <span className="text-xs font-bold text-slate-800">
                                {waiterYapeQr?.merchantName ||
                                  "El Buen Sabor a la Brasa"}
                              </span>
                            </div>
                          </div>

                          {/* Campo Opcional Código de Operación */}
                          <div className="bg-white border border-purple-200 rounded-xl p-3 flex flex-col gap-1.5 text-left shadow-2xs">
                            <label htmlFor="waiter-yape-op-code" className="text-[11px] font-bold text-purple-950 block">
                              Código de Operación / Aprobación (Opcional):
                            </label>
                            <Input
                              id="waiter-yape-op-code"
                              type="text"
                              maxLength={8}
                              placeholder="Ej: 123456 (del comprobante Yape)"
                              value={yapeOperationCode}
                              onChange={(e) =>
                                setYapeOperationCode(
                                  e.target.value.replaceAll(/\D/g, ""),
                                )
                              }
                              className="bg-purple-50/40 text-xs h-9 rounded-lg font-mono font-bold border-purple-200"
                            />
                            <span className="text-[10px] text-slate-400">
                              Útil para cuadre de caja y auditoría contable.
                            </span>
                          </div>

                          {/* Tarjeta de Toma de Foto del Comprobante Yape (Evidencia S3) */}
                          <div className="bg-white border-2 border-purple-300 rounded-xl p-3 flex flex-col gap-2 text-left shadow-2xs">
                            <div className="flex items-center justify-between">
                              <span className="text-[11px] font-bold text-purple-950 flex items-center gap-1.5">
                                <Camera className="w-3.5 h-3.5 text-purple-700" />
                                <span>Foto Comprobante (Evidencia S3)</span>
                              </span>
                              {waiterYapeProofImage && (
                                <Badge className="bg-emerald-600 text-white text-[9.5px] font-bold px-1.5 py-0.2">
                                  ✓ Capturada
                                </Badge>
                              )}
                            </div>
                            <p className="text-[10px] text-slate-500 leading-tight">
                              Toma una foto de la pantalla de Yape del cliente.
                              Se archivará en AWS S3 vinculada a su boleta.
                            </p>

                            {!waiterYapeProofImage ? (
                              <label
                                htmlFor="waiter-camera-input"
                                className="w-full py-2.5 px-3 bg-purple-700 hover:bg-purple-800 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-2 cursor-pointer shadow-xs transition-colors"
                              >
                                <Camera className="w-4 h-4" />
                                <span>
                                  📸 Tomar Foto con Cámara / Subir Captura
                                </span>
                                <input
                                  id="waiter-camera-input"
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
                                        setWaiterYapeProofImage(b64);
                                        toast.success(
                                          "Foto del comprobante Yape capturada con éxito.",
                                        );
                                      }
                                    };
                                    reader.readAsDataURL(file);
                                  }}
                                />
                              </label>
                            ) : (
                              <div className="flex items-center gap-2.5 p-2 bg-purple-50 rounded-xl border border-purple-200">
                                {/* eslint-disable-next-line @next/next/no-img-element */}
                                <img
                                  src={waiterYapeProofImage}
                                  alt="Foto comprobante Yape"
                                  className="w-14 h-14 object-cover rounded-lg border border-purple-300 shadow-2xs shrink-0"
                                />
                                <div className="flex-1 flex flex-col gap-0.5 min-w-0">
                                  <span className="text-[11px] font-bold text-purple-950 truncate">
                                    Foto de comprobante lista
                                  </span>
                                  <span className="text-[9.5px] text-slate-500">
                                    Se anexará a la boleta en S3 al validar
                                    cobro
                                  </span>
                                  <div className="flex items-center gap-2 mt-0.5">
                                    <label
                                      htmlFor="waiter-camera-input-replace"
                                      className="text-[10px] text-purple-700 font-bold hover:underline cursor-pointer"
                                    >
                                      <span>Cambiar foto</span>
                                      <input
                                        id="waiter-camera-input-replace"
                                        type="file"
                                        accept="image/*"
                                        capture="environment"
                                        className="hidden"
                                        onChange={(e) => {
                                          const file = e.target.files?.[0];
                                          if (!file) return;
                                          const reader = new FileReader();
                                          reader.onload = (ev) => {
                                            const b64 = ev.target
                                              ?.result as string;
                                            if (b64) {
                                              setWaiterYapeProofImage(b64);
                                              toast.success(
                                                "Foto reemplazada correctamente.",
                                              );
                                            }
                                          };
                                          reader.readAsDataURL(file);
                                        }}
                                      />
                                    </label>
                                    <button
                                      type="button"
                                      onClick={() =>
                                        setWaiterYapeProofImage("")
                                      }
                                      className="text-[10px] text-rose-600 font-bold hover:underline cursor-pointer"
                                    >
                                      Quitar
                                    </button>
                                  </div>
                                </div>
                              </div>
                            )}
                          </div>
                        </div>

                        {/* Subcolumna 2: QR Oficial y Botón de Confirmación */}
                        {waiterYapeQr && (
                          <div className="bg-white border-2 border-purple-300 rounded-2xl p-3.5 shadow-xs flex flex-col items-center gap-2.5 text-center">
                            <div className="flex items-center justify-between w-full border-b border-purple-100 pb-1.5">
                              <span className="text-[11px] font-black text-purple-950 flex items-center gap-1.5">
                                <QrCode className="w-4 h-4 text-purple-700" />
                                {waiterYapeQr.isCustomImage
                                  ? "QR OFICIAL EMPRESA"
                                  : "CÓDIGO YAPE DIRECTO"}
                              </span>
                              <span className="text-xs font-black text-purple-700 bg-purple-100 px-2 py-0.5 rounded-lg">
                                {waiterYapeQr.amountFormatted}
                              </span>
                            </div>

                            {/* eslint-disable-next-line @next/next/no-img-element */}
                            <img
                              src={waiterYapeQr.qrImageUrl}
                              alt="QR Oficial Yape"
                              className="w-44 h-44 rounded-xl border border-purple-100 bg-white p-1 object-contain shadow-xs"
                            />

                            <span className="text-[10.5px] text-purple-950 font-black block px-1">
                              📷 Escanea desde tu app Yape o transfiere al{" "}
                              {waiterYapeQr.phoneDisplay ||
                                waiterYapeQr.phoneClean}
                            </span>

                            <button
                              type="button"
                              disabled={processingWaiterPayment}
                              onClick={() => void executeWaiterPayment()}
                              className="w-full py-2.5 px-3 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-xs cursor-pointer transition-all mt-1 bg-gradient-to-r from-purple-700 to-indigo-700 hover:from-purple-800 hover:to-indigo-800 text-white"
                            >
                              {processingWaiterPayment ? (
                                <RefreshCw className="w-4 h-4 animate-spin" />
                              ) : (
                                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                              )}
                              <span>Confirmar Cobro Yape y Liberar Mesa</span>
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  )}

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
                          placeholder={`Ej: ${waiterPaymentOrder.total}`}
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
                            onClick={() =>
                              setWaiterAmountGiven(
                                String(waiterPaymentOrder.total),
                              )
                            }
                            className="px-2.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold cursor-pointer shadow-2xs transition-colors"
                          >
                            Exacto
                          </button>
                        </div>
                      </div>

                      <div className="flex justify-between items-center p-3 bg-white border border-emerald-200 rounded-xl text-xs mt-1">
                        <div>
                          <span className="font-bold text-emerald-950 block">
                            Vuelto a devolver:
                          </span>
                          <span className="text-[10.5px] text-slate-500">
                            Entregado: S/{" "}
                            {Number(waiterAmountGiven || 0).toFixed(2)}
                          </span>
                        </div>
                        <span className="font-extrabold text-emerald-700 text-xl font-mono">
                          S/ {waiterChangeDue.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  )}

                  {/* MODO 4: PAGAR EN PARTES EN MESA */}
                  {waiterPaymentMethod === "mixto" && (
                    <div className="bg-amber-50/80 p-3.5 sm:p-4 rounded-2xl border border-amber-200 flex flex-col gap-3">
                      <div className="flex items-center justify-between pb-1.5 border-b border-amber-200/70">
                        <span className="text-xs font-bold text-amber-950 flex items-center gap-1.5">
                          <CircleDollarSign className="w-4 h-4 text-amber-600" />
                          <span>Pagar en Partes en Mesa</span>
                        </span>
                        <span className="text-xs font-bold text-amber-900">
                          Total: {formatCurrency(waiterPaymentOrder.total)}
                        </span>
                      </div>

                      <div className="flex flex-col gap-2.5 max-h-[58vh] sm:max-h-[500px] overflow-y-auto pr-1">
                        {waiterPaymentParts.map((part, index) => {
                          const selectedPaymentType = paymentTypes.find(
                            (t) => t.id === part.paymentTypeId,
                          );
                          const isYape = selectedPaymentType?.name
                            .toLowerCase()
                            .includes("yape");
                          const partAmountNum = Number(part.amount) || 0;

                          const waiterPartYapeQr =
                            isYape && partAmountNum > 0 && waiterPaymentOrder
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
                                  orderCode: `${waiterPaymentOrder.code}-P${index + 1}`,
                                  customQrImageUrl:
                                    restaurantConfig?.yapeQrImageUrl,
                                })
                              : null;

                          const otherSum = waiterPaymentParts
                            .filter((p) => p.id !== part.id)
                            .reduce((s, p) => s + (Number(p.amount) || 0), 0);
                          const remainingForThis = Math.max(
                            0,
                            Math.round(
                              (waiterPaymentOrder.total - otherSum) * 100,
                            ) / 100,
                          );

                          return (
                            <div
                              key={part.id}
                              className="bg-white p-2.5 rounded-xl border border-amber-200 flex flex-col gap-2"
                            >
                              <div className="flex items-center gap-2">
                                <span className="w-5 h-5 rounded-md bg-amber-100 text-amber-900 text-[10px] font-bold flex items-center justify-center shrink-0">
                                  #{index + 1}
                                </span>
                                <AdaptiveSelect
                                  value={part.paymentTypeId}
                                  onChange={(e) =>
                                    updatePaymentPart(
                                      part.id,
                                      "paymentTypeId",
                                      Number(e.target.value),
                                      "mozo",
                                    )
                                  }
                                  className="flex-1 h-8 text-xs font-semibold bg-slate-50 border border-slate-200 rounded-lg px-2"
                                >
                                  {paymentTypes.map((tp) => (
                                    <option key={tp.id} value={tp.id}>
                                      {tp.name}
                                    </option>
                                  ))}
                                </AdaptiveSelect>
                                <div className="w-24 relative shrink-0">
                                  <span className="absolute left-2 top-1/2 -translate-y-1/2 text-[10px] font-bold text-slate-400">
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
                                        "mozo",
                                      )
                                    }
                                    className="h-8 pl-6 text-xs font-bold rounded-lg bg-slate-50"
                                  />
                                </div>
                                {remainingForThis > 0 &&
                                  Number(part.amount) !== remainingForThis && (
                                    <button
                                      type="button"
                                      onClick={() =>
                                        autofillRemaining(
                                          part.id,
                                          waiterPaymentOrder.total,
                                          "mozo",
                                        )
                                      }
                                      className="text-[10px] font-bold px-1.5 py-1 bg-amber-100 hover:bg-amber-200 text-amber-900 rounded transition-colors cursor-pointer shrink-0"
                                      title="Asignar restante"
                                    >
                                      = S/{remainingForThis.toFixed(2)}
                                    </button>
                                  )}
                                {waiterPaymentParts.length > 2 && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      removePaymentPart(part.id, "mozo")
                                    }
                                    className="p-1 text-slate-400 hover:text-rose-600 cursor-pointer shrink-0"
                                  >
                                    <Trash2 className="w-3.5 h-3.5" />
                                  </button>
                                )}
                              </div>

                              {/* QR Yape Oficial adaptado para esta parte */}
                              {isYape &&
                                partAmountNum > 0 &&
                                waiterPartYapeQr && (
                                  <div className="p-3 bg-gradient-to-br from-purple-50 to-indigo-50/70 border border-purple-200 rounded-xl flex flex-col sm:flex-row items-center sm:items-start gap-3 text-center sm:text-left mt-1.5 shadow-2xs">
                                    <div className="p-1.5 bg-white border border-purple-200 rounded-xl shadow-xs shrink-0 flex flex-col items-center">
                                      {/* eslint-disable-next-line @next/next/no-img-element */}
                                      <img
                                        src={waiterPartYapeQr.qrImageUrl}
                                        alt={`QR Yape Parte #${index + 1}`}
                                        className="w-32 h-32 sm:w-36 sm:h-36 object-contain rounded-lg bg-white p-0.5"
                                      />
                                      <span className="text-[10px] text-purple-900 font-black mt-1">
                                        {waiterPartYapeQr.amountFormatted}
                                      </span>
                                    </div>
                                    <div className="flex-1 flex flex-col gap-1.5 min-w-0">
                                      <div className="flex items-center justify-center sm:justify-start gap-1.5 flex-wrap">
                                        <span className="px-2 py-0.5 rounded text-[9px] font-black bg-purple-600 text-white shadow-2xs">
                                          QR YAPE PARTE #{index + 1}
                                        </span>
                                        <span className="text-xs font-black text-purple-950">
                                          Monto: {formatCurrency(partAmountNum)}
                                        </span>
                                        {waiterPartYapeQr.isCustomImage && (
                                          <span className="text-[9px] bg-emerald-100 text-emerald-800 font-bold px-1.5 py-0.2 rounded-full">
                                            ✓ QR Oficial
                                          </span>
                                        )}
                                      </div>
                                      <p className="text-[11px] text-purple-900 leading-snug">
                                        El cliente debe escanear con su app Yape
                                        y transferir{" "}
                                        <strong>
                                          {formatCurrency(partAmountNum)}
                                        </strong>
                                        .
                                      </p>
                                      <div className="p-2 bg-white rounded-lg border border-purple-100 text-[10.5px] flex flex-col gap-1 shadow-2xs text-left">
                                        <div className="flex items-center justify-between">
                                          <span className="text-slate-500 font-medium">
                                            Celular:
                                          </span>
                                          <div className="flex items-center gap-1">
                                            <span className="font-mono font-bold text-purple-950">
                                              {waiterPartYapeQr.phoneDisplay ||
                                                waiterPartYapeQr.phoneClean}
                                            </span>
                                            <button
                                              type="button"
                                              onClick={() => {
                                                void navigator.clipboard.writeText(
                                                  waiterPartYapeQr.phoneClean,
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
                                            {waiterPartYapeQr.merchantName}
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

                      {/* Evidencia fotográfica Yape en Pago en Partes en Mesa */}
                      {waiterPaymentParts.some((p) => {
                        const tp = paymentTypes.find(
                          (t) => t.id === p.paymentTypeId,
                        );
                        return tp?.name.toLowerCase().includes("yape");
                      }) && (
                        <div className="bg-white border-2 border-purple-200 rounded-xl p-2.5 flex flex-col gap-1.5 shadow-2xs">
                          <div className="flex items-center justify-between">
                            <span className="text-[11px] font-bold text-purple-950 flex items-center gap-1">
                              <Camera className="w-3.5 h-3.5 text-purple-700" />
                              <span>Foto Comprobante Yape (Evidencia S3):</span>
                            </span>
                            {waiterYapeProofImage && (
                              <Badge className="bg-emerald-600 text-white text-[9px] font-bold px-1.5 py-0.2">
                                ✓ Capturada
                              </Badge>
                            )}
                          </div>
                          {!waiterYapeProofImage ? (
                            <label
                              htmlFor="waiter-parts-camera-input"
                              className="py-1.5 px-3 bg-purple-100 hover:bg-purple-200 text-purple-900 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
                            >
                              <Camera className="w-3.5 h-3.5" />
                              <span>📸 Tomar Foto al Comprobante Yape</span>
                              <input
                                id="waiter-parts-camera-input"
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
                                      setWaiterYapeProofImage(b64);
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
                                src={waiterYapeProofImage}
                                alt="Foto comprobante"
                                className="w-10 h-10 object-cover rounded-md border border-purple-300 shrink-0"
                              />
                              <div className="flex-1 min-w-0 flex items-center justify-between text-[10px]">
                                <span className="text-slate-600 font-medium truncate">
                                  Foto lista para anexar en S3
                                </span>
                                <button
                                  type="button"
                                  onClick={() => setWaiterYapeProofImage("")}
                                  className="text-rose-600 font-bold hover:underline ml-2 cursor-pointer"
                                >
                                  Quitar
                                </button>
                              </div>
                            </div>
                          )}
                        </div>
                      )}

                      <div className="flex items-center justify-between pt-1">
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => addPaymentPart("mozo")}
                          className="text-xs font-bold text-amber-900 border-amber-300 hover:bg-amber-100/70 h-7 rounded-lg cursor-pointer"
                        >
                          <Plus className="w-3 h-3 mr-1" />
                          <span>Agregar parte</span>
                        </Button>
                      </div>

                      {/* Balance en mesa */}
                      {(() => {
                        const covered =
                          Math.round(
                            waiterPaymentParts.reduce(
                              (s, p) => s + (Number(p.amount) || 0),
                              0,
                            ) * 100,
                          ) / 100;
                        const difference =
                          Math.round(
                            (waiterPaymentOrder.total - covered) * 100,
                          ) / 100;
                        const isExact =
                          Math.abs(difference) <= 0.05 && covered > 0;

                        return (
                          <div className="bg-white p-2.5 rounded-xl border border-amber-200 text-xs flex items-center justify-between">
                            <span>
                              Suma: <strong>S/ {covered.toFixed(2)}</strong>
                            </span>
                            {renderWaiterMixedBadge(isExact, difference)}
                          </div>
                        );
                      })()}
                    </div>
                  )}
                </div>
              </div>

              {/* Botones de Acción Globales del Modal */}
              <DialogFooter className="flex flex-col-reverse sm:flex-row sm:justify-end gap-2 pt-3 mt-1 border-t border-slate-200">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setWaiterPaymentModalOpen(false)}
                  className="text-xs font-semibold rounded-xl h-10 px-4 cursor-pointer"
                >
                  Cancelar
                </Button>
                <Button
                  size="sm"
                  onClick={() => void executeWaiterPayment()}
                  disabled={processingWaiterPayment}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs h-10 rounded-xl px-5 flex items-center justify-center gap-1.5 cursor-pointer shadow-xs"
                >
                  {processingWaiterPayment ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" />
                      <span>Cobrando y Liberando Mesa...</span>
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Confirmar Cobro y Liberar Mesa</span>
                    </>
                  )}
                </Button>
              </DialogFooter>
            </div>
          )}
        </DialogContent>
      </Dialog>
  );
}

function NewCustomerDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    newCustomerModalOpen,
    setNewCustomerModalOpen,
    newCustomerType,
    setNewCustomerType,
    newCustomerDoc,
    setNewCustomerDoc,
    newCustomerName,
    setNewCustomerName,
    newCustomerLastName,
    setNewCustomerLastName,
    newCustomerPhone,
    setNewCustomerPhone,
    savingCustomer,
    lookingUpDoc,
    lookupIdentityDocument,
    registerNewCustomer,
  } = controller;
  return (
      <Dialog
        open={newCustomerModalOpen}
        onOpenChange={setNewCustomerModalOpen}
      >
        <DialogContent className="w-[95vw] sm:max-w-md rounded-2xl p-4 sm:p-6 bg-white">
          <DialogHeader className="pb-3 border-b border-slate-200">
            <DialogTitle className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Users className="w-5 h-5 text-red-700" />
              <span>Registrar Nuevo Cliente</span>
            </DialogTitle>
          </DialogHeader>

          <div className="flex flex-col gap-3 mt-2">
            <div>
              <span className="text-xs font-bold text-slate-700 block mb-1">
                Tipo de Persona:
              </span>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setNewCustomerType("Natural")}
                  className={`py-2 rounded-xl text-xs font-bold border transition-colors cursor-pointer ${
                    newCustomerType === "Natural"
                      ? "bg-red-700 text-white border-red-700"
                      : "bg-slate-50 border-slate-200 text-slate-700"
                  }`}
                >
                  Persona Natural (DNI)
                </button>
                <button
                  type="button"
                  onClick={() => setNewCustomerType("Legal")}
                  className={`py-2 rounded-xl text-xs font-bold border transition-colors cursor-pointer ${
                    newCustomerType === "Legal"
                      ? "bg-red-700 text-white border-red-700"
                      : "bg-slate-50 border-slate-200 text-slate-700"
                  }`}
                >
                  Persona Jurídica (RUC)
                </button>
              </div>
            </div>

            <div>
              <label htmlFor="new-customer-doc" className="text-xs font-bold text-slate-700 block mb-1">
                {newCustomerType === "Natural"
                  ? "DNI (8 dígitos):"
                  : "RUC (11 dígitos):"}
              </label>
              <div className="flex gap-1.5">
                <Input
                  id="new-customer-doc"
                  placeholder={
                    newCustomerType === "Natural"
                      ? "Ej: 47829103"
                      : "Ej: 20601234567"
                  }
                  value={newCustomerDoc}
                  inputMode="numeric"
                  maxLength={newCustomerType === "Natural" ? 8 : 11}
                  onChange={(e) => setNewCustomerDoc(e.target.value)}
                  className="bg-slate-50 text-xs h-9 rounded-xl"
                />
                <Button
                  type="button"
                  size="sm"
                  disabled={lookingUpDoc}
                  onClick={() =>
                    void lookupIdentityDocument(
                      newCustomerType === "Natural" ? "dni" : "ruc",
                      newCustomerDoc,
                      "nuevo_cliente",
                    )
                  }
                  className="bg-slate-800 hover:bg-slate-900 text-white text-xs h-9 px-3 rounded-xl shrink-0 cursor-pointer shadow-xs"
                  title="Consultar en RENIEC / SUNAT con json.pe"
                >
                  {lookingUpDoc ? (
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Search className="w-3.5 h-3.5" />
                  )}
                  <span className="ml-1">Consultar</span>
                </Button>
              </div>
            </div>

            <div>
              <label htmlFor="new-customer-name" className="text-xs font-bold text-slate-700 block mb-1">
                {newCustomerType === "Natural" ? "Nombres:" : "Razón Social:"}
              </label>
              <Input
                id="new-customer-name"
                placeholder={
                  newCustomerType === "Natural"
                    ? "Ej: Juan Carlos"
                    : "Ej: INVERSIONES GASTRONÓMICAS PERÚ S.A.C."
                }
                value={newCustomerName}
                onChange={(e) => setNewCustomerName(newCustomerType === "Natural" ? sanitizePersonName(e.target.value) : e.target.value)}
                className="bg-slate-50 text-xs h-9 rounded-xl"
              />
            </div>

            {newCustomerType === "Natural" && (
              <div>
                <label htmlFor="new-customer-lastname" className="text-xs font-bold text-slate-700 block mb-1">
                  Apellidos:
                </label>
                <Input
                  id="new-customer-lastname"
                  placeholder="Ej: Pérez Rodríguez"
                  value={newCustomerLastName}
                  onChange={(e) => setNewCustomerLastName(sanitizePersonName(e.target.value))}
                  className="bg-slate-50 text-xs h-9 rounded-xl"
                />
              </div>
            )}

            <div>
              <label htmlFor="new-customer-phone" className="text-xs font-bold text-slate-700 block mb-1">
                Teléfono / Celular (Opcional):
              </label>
              <Input
                id="new-customer-phone"
                placeholder="Ej: 987654321"
                value={newCustomerPhone}
                type="tel"
                onChange={(e) => setNewCustomerPhone(e.target.value)}
                className="bg-slate-50 text-xs h-9 rounded-xl"
              />
            </div>

            <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200 mt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setNewCustomerModalOpen(false)}
                className="text-xs font-semibold rounded-xl"
              >
                Cancelar
              </Button>
              <Button
                size="sm"
                onClick={() => void registerNewCustomer()}
                disabled={savingCustomer}
                className="bg-red-700 hover:bg-red-800 text-white font-bold text-xs h-9 rounded-xl flex items-center gap-1.5 cursor-pointer shadow-xs"
              >
                {savingCustomer ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    <span>Guardando...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Guardar Cliente</span>
                  </>
                )}
              </Button>
            </DialogFooter>
          </div>
        </DialogContent>
      </Dialog>
  );
}

function NotesAndDrinkDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    setOrderItems,
    notesModalOpen,
    setNotesModalOpen,
    noteIndex,
    noteText,
    setNoteText,
    drinkTempModalOpen,
    setDrinkTempModalOpen,
    pendingDrinkProduct,
    setPendingDrinkProduct,
    drinkExtraNotes,
    setDrinkExtraNotes,
    confirmDrinkTemperature,
  } = controller;
  return (
    <>
      <Dialog open={notesModalOpen} onOpenChange={setNotesModalOpen}>
        <DialogContent className="w-[90vw] sm:max-w-sm rounded-2xl p-4 bg-white">
          <DialogHeader>
            <DialogTitle className="text-sm font-bold text-slate-900">
              Observación para el Plato
            </DialogTitle>
          </DialogHeader>
          <div className="py-2">
            <Input
              placeholder="Ej: Papas bien doradas, sin mayonesa, etc."
              value={noteText}
              onChange={(e) => setNoteText(e.target.value)}
              className="bg-slate-50 text-xs h-9 rounded-xl"
            />
          </div>
          <DialogFooter className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setNotesModalOpen(false)}
              className="text-xs"
            >
              Cancelar
            </Button>
            <Button
              size="sm"
              onClick={() => {
                if (noteIndex !== null) {
                  setOrderItems((prev) =>
                    prev.map((it, i) =>
                      i === noteIndex ? { ...it, notes: noteText } : it,
                    ),
                  );
                }
                setNotesModalOpen(false);
              }}
              className="bg-red-700 hover:bg-red-800 text-white text-xs font-bold"
            >
              Guardar Nota
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog
        open={drinkTempModalOpen}
        onOpenChange={(open) => {
          if (!open) {
            setDrinkTempModalOpen(false);
            setPendingDrinkProduct(null);
            setDrinkExtraNotes("");
          }
        }}
      >
        <DialogContent className="w-[95vw] sm:max-w-md rounded-2xl p-5 border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-xl">
          <DialogHeader className="pb-2 border-b border-slate-100 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-400 flex items-center justify-center shrink-0">
                <GlassWater className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <DialogTitle className="text-base font-extrabold text-slate-900 dark:text-white leading-tight">
                  ¿Cómo desea la bebida?
                </DialogTitle>
                <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                  {pendingDrinkProduct
                    ? pendingDrinkProduct.name
                    : "Seleccione temperatura"}
                </p>
              </div>
            </div>
          </DialogHeader>

          <div className="space-y-4 my-2">
            <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
              Seleccione la preferencia para el despacho del mozo y servicio de
              mesa:
            </p>

            <div className="grid grid-cols-2 gap-3">
              {/* Opción 1: Helada */}
              <button
                type="button"
                onClick={() => confirmDrinkTemperature("Helada")}
                className="group p-4 rounded-2xl border-2 border-blue-200 dark:border-blue-900 hover:border-blue-500 bg-blue-50/70 dark:bg-blue-950/30 hover:bg-blue-100/80 text-left transition-all cursor-pointer shadow-xs flex flex-col justify-between"
              >
                <div className="flex items-center justify-between">
                  <span className="text-2xl">❄️</span>
                  <Badge className="bg-blue-600 text-white font-bold text-[10px]">
                    Refrigerada
                  </Badge>
                </div>
                <div className="mt-3">
                  <span className="font-black text-sm text-blue-950 dark:text-blue-200 block group-hover:text-blue-700">
                    HELADA
                  </span>
                  <span className="text-[11px] text-blue-700/80 dark:text-blue-400 block mt-0.5">
                    Bien fría de refrigerador
                  </span>
                </div>
              </button>

              {/* Opción 2: Sin helar */}
              <button
                type="button"
                onClick={() => confirmDrinkTemperature("Sin helar")}
                className="group p-4 rounded-2xl border-2 border-amber-200 dark:border-amber-900 hover:border-amber-500 bg-amber-50/70 dark:bg-amber-950/30 hover:bg-amber-100/80 text-left transition-all cursor-pointer shadow-xs flex flex-col justify-between"
              >
                <div className="flex items-center justify-between">
                  <span className="text-2xl">🥤</span>
                  <Badge className="bg-amber-600 text-white font-bold text-[10px]">
                    Al Tiempo
                  </Badge>
                </div>
                <div className="mt-3">
                  <span className="font-black text-sm text-amber-950 dark:text-amber-200 block group-hover:text-amber-700">
                    SIN HELAR
                  </span>
                  <span className="text-[11px] text-amber-700/80 dark:text-amber-400 block mt-0.5">
                    Temperatura ambiente
                  </span>
                </div>
              </button>
            </div>

            {/* Observación extra opcional */}
            <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
              <label
                htmlFor="drink-extra-notes"
                className="text-[11px] font-bold text-slate-600 dark:text-slate-400 block mb-1"
              >
                Observación adicional de despacho (opcional):
              </label>
              <Input
                id="drink-extra-notes"
                value={drinkExtraNotes}
                onChange={(e) => setDrinkExtraNotes(e.target.value)}
                placeholder="Ej: con vasos con hielo, sin hielo, con limón..."
                className="h-8 text-xs rounded-xl bg-slate-50 dark:bg-slate-950/50"
              />
            </div>
          </div>

          <DialogFooter className="mt-1 pt-2 border-t border-slate-100 dark:border-slate-800">
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setDrinkTempModalOpen(false);
                setPendingDrinkProduct(null);
                setDrinkExtraNotes("");
              }}
              className="text-xs rounded-xl cursor-pointer"
            >
              Cancelar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

function TicketAndCancelDialogs({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    restaurantConfig,
    cancelModalOpen,
    setCancelModalOpen,
    orderToCancel,
    cancelReason,
    setCancelReason,
    cancelUser,
    setCancelUser,
    cancellingOrder,
    ticketModalOpen,
    setTicketModalOpen,
    issuedVoucher,
    issuedVoucherItems,
    executeCancellation,
  } = controller;
  return (
    <>
      <Dialog open={ticketModalOpen} onOpenChange={setTicketModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-sm max-h-[90vh] overflow-y-auto rounded-2xl p-4 bg-white print:p-0 print:border-none print:shadow-none print:max-w-none">
          <DialogHeader className="pb-2 border-b border-slate-200 no-print">
            <DialogTitle className="text-sm font-bold text-slate-900 flex items-center justify-between pr-8">
              <span className="flex items-center gap-1.5">
                <Receipt className="w-4 h-4 text-emerald-600" />
                <span>Comprobante Emitido</span>
              </span>
              <Badge className="bg-emerald-100 text-emerald-800 font-mono text-[10px]">
                {issuedVoucher?.fullCode}
              </Badge>
            </DialogTitle>
          </DialogHeader>

          {/* Formato 80mm Térmico optimizado para Ticketera POS */}
          <div
            id="ticket-termico"
            className="ticket-termico-print bg-slate-50 p-4 rounded-xl border border-slate-200 font-mono text-[11px] text-slate-800 flex flex-col gap-2"
          >
            <div className="text-center pb-2 border-b border-dashed border-slate-300">
              <h2 className="font-extrabold text-sm text-slate-900 uppercase">
                {restaurantConfig?.commercialName ||
                  restaurantConfig?.name ||
                  "POLLERÍA RESTAURANTE"}
              </h2>
              <p className="text-[10px] text-slate-500">
                RUC: {restaurantConfig?.ruc || "20608976543"}
              </p>
              <p className="text-[10px] text-slate-500">
                {restaurantConfig?.address || "Av. Gastronómica 123"}{" "}
                {restaurantConfig?.city
                  ? `- ${restaurantConfig.city}`
                  : "- Lima, Perú"}
              </p>
            </div>

            <div className="flex flex-col gap-0.5 text-[10px] text-slate-600 pb-2 border-b border-dashed border-slate-300">
              <div className="flex justify-between">
                <span>COMPROBANTE:</span>
                <span className="font-bold text-slate-900">
                  {issuedVoucher?.voucherType}
                </span>
              </div>
              <div className="flex justify-between">
                <span>NÚMERO:</span>
                <span className="font-bold text-slate-900">
                  {issuedVoucher?.fullCode}
                </span>
              </div>
              <div className="flex justify-between">
                <span>FECHA:</span>
                <span>
                  {issuedVoucher?.issuedAt
                    ? new Date(issuedVoucher.issuedAt).toLocaleString("es-PE")
                    : ""}
                </span>
              </div>
              <div className="flex justify-between">
                <span>CLIENTE:</span>
                <span className="font-bold">
                  {issuedVoucher?.customer?.firstName || "CLIENTE GENERAL"}
                </span>
              </div>
              <div className="flex justify-between">
                <span>DOC:</span>
                <span>
                  {issuedVoucher?.customer?.documentNumber || "00000000"}
                </span>
              </div>
              <div className="flex justify-between">
                <span>ORIGEN:</span>
                <span>{issuedVoucher?.origin}</span>
              </div>
            </div>

            {/* Ítems */}
            <div className="flex flex-col gap-1 pb-2 border-b border-dashed border-slate-300">
              {issuedVoucherItems.map(({ item: it, key }) => (
                <div key={key} className="flex justify-between text-[10px]">
                  <span className="line-clamp-1">
                    {it.quantity}x {it.name}
                  </span>
                  <span className="font-semibold">
                    S/ {Number(it.subtotal ?? 0).toFixed(2)}
                  </span>
                </div>
              ))}
            </div>

            {/* Totales */}
            <div className="flex flex-col gap-0.5 text-[10px] pb-2 border-b border-dashed border-slate-300">
              <div className="flex justify-between">
                <span>OP. GRAVADA:</span>
                <span>S/ {(issuedVoucher?.subtotal ?? 0).toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span>I.G.V. (18%):</span>
                <span>S/ {(issuedVoucher?.igv ?? 0).toFixed(2)}</span>
              </div>
              <div className="flex justify-between font-extrabold text-xs text-slate-900 pt-1">
                <span>TOTAL A PAGAR:</span>
                <span>S/ {(issuedVoucher?.total ?? 0).toFixed(2)}</span>
              </div>
            </div>

            <div className="flex flex-col gap-0.5 text-[10px]">
              <div className="flex justify-between">
                <span>MÉTODO DE PAGO:</span>
                <span className="font-bold">
                  {issuedVoucher?.paymentMethod}
                </span>
              </div>
              {issuedVoucher?.change ? (
                <div className="flex justify-between text-emerald-800 font-bold">
                  <span>VUELTO:</span>
                  <span>S/ {issuedVoucher.change.toFixed(2)}</span>
                </div>
              ) : null}
            </div>

            <div className="text-center text-[9px] text-slate-500 pt-2 border-t border-dashed border-slate-300 italic">
              <p>
                {restaurantConfig?.ticketFooter ||
                  "¡GRACIAS POR SU PREFERENCIA!"}
              </p>
              <p className="not-italic text-[8px] text-slate-400 mt-0.5">
                Representación impresa de Ticket Térmico 80mm
              </p>
            </div>
          </div>

          <DialogFooter className="flex flex-wrap gap-2 pt-2 border-t border-slate-200 no-print">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setTicketModalOpen(false)}
              className="text-xs font-semibold rounded-xl"
            >
              Cerrar
            </Button>
            {issuedVoucher?.s3Url && (
              <a
                href={`/api/sales/voucher/${issuedVoucher.id}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-xl border border-blue-200 bg-blue-50 hover:bg-blue-100 text-blue-700 transition-colors shadow-2xs"
                title="Ver archivo del comprobante en S3"
              >
                <FileText className="w-3.5 h-3.5 text-blue-600" />
                <span>Ver / Descargar S3</span>
              </a>
            )}
            <Button
              size="sm"
              onClick={() => window.print()}
              className="bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-xl flex items-center gap-1 cursor-pointer"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>Imprimir en Ticketera</span>
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={cancelModalOpen} onOpenChange={setCancelModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-md rounded-2xl p-5 bg-white">
          <DialogHeader className="pb-3 border-b border-slate-200">
            <DialogTitle className="text-base font-bold text-rose-700 flex items-center gap-2">
              <XCircle className="w-5 h-5 text-rose-600" />
              <span>Cancelar Comanda #{orderToCancel?.code}</span>
            </DialogTitle>
          </DialogHeader>

          <div className="py-3 flex flex-col gap-4">
            {/* Aviso informativo de reglas del negocio */}
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-900 flex flex-col gap-1.5">
              <div className="font-bold flex items-center gap-1.5 text-rose-800">
                <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
                <span>Acción irreversible bajo auditoría</span>
              </div>
              <ul className="list-disc pl-5 space-y-0.5 text-[11px] text-rose-800">
                <li>
                  El pedido pasará inmediatamente a estado{" "}
                  <strong>Cancelado</strong>.
                </li>
                <li>
                  Si ocupaba mesa(s), <strong>quedarán disponibles</strong> de
                  inmediato.
                </li>
                <li>
                  Se devolverá al stock el inventario descontado por los
                  productos del pedido.
                </li>
                <li>
                  <strong>No generará ventas ni movimientos contables</strong>.
                </li>
              </ul>
            </div>

            {/* Datos del pedido a cancelar */}
            {orderToCancel && (
              <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-xs flex flex-col gap-1">
                <div className="flex justify-between font-semibold text-slate-800">
                  <span>
                    Origen:{" "}
                    {orderToCancel.orderType === "Mesa" && orderToCancel.table
                      ? `Mesa ${orderToCancel.table.number}`
                      : "Para Llevar"}
                  </span>
                  <span className="text-red-700 font-bold">
                    Total: {formatCurrency(orderToCancel.total)}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500">
                  Items:{" "}
                  {orderToCancel.items
                    .map((i) => `${i.quantity}x ${i.name}`)
                    .join(", ")}
                </div>
              </div>
            )}

            {/* Usuario responsable */}
            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="cancel-user"
                className="text-xs font-bold text-slate-700"
              >
                Usuario / Mozo Responsable:
              </label>
              <Input
                id="cancel-user"
                value={cancelUser}
                onChange={(e) => setCancelUser(e.target.value)}
                placeholder="Nombre del mozo o supervisor"
                className="h-9 text-xs rounded-xl"
              />
            </div>

            {/* Motivo de la cancelación (Obligatorio) */}
            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="cancel-reason"
                className="text-xs font-bold text-slate-700 flex items-center justify-between"
              >
                <span>Motivo de Cancelación:</span>
                <span className="text-rose-600 text-[10px] font-semibold">
                  * Requerido
                </span>
              </label>
              <textarea
                id="cancel-reason"
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                placeholder="Indique detalladamente el motivo de la cancelación..."
                rows={3}
                className="w-full text-xs rounded-xl border border-slate-200 p-2.5 focus:outline-none focus:ring-2 focus:ring-rose-500 focus:border-rose-500"
              />

              {/* Botones rápidos de motivos comunes */}
              <div className="flex flex-wrap gap-1.5 pt-1">
                {[
                  "Cliente desistió de esperar",
                  "Error al registrar comanda",
                  "Cliente se retiró del salón",
                  "Pedido duplicado",
                ].map((reason) => (
                  <button
                    key={reason}
                    type="button"
                    onClick={() => setCancelReason(reason)}
                    className="text-[10px] px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 transition-colors cursor-pointer"
                  >
                    + {reason}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <DialogFooter className="flex gap-2 pt-3 border-t border-slate-200">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCancelModalOpen(false)}
              disabled={cancellingOrder}
              className="text-xs font-semibold rounded-xl"
            >
              Regresar
            </Button>
            <Button
              size="sm"
              onClick={() => void executeCancellation()}
              disabled={cancellingOrder || !cancelReason.trim()}
              className="bg-rose-700 hover:bg-rose-800 text-white text-xs font-bold rounded-xl flex items-center gap-1 cursor-pointer"
            >
              {cancellingOrder ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1" />
                  <span>Cancelando...</span>
                </>
              ) : (
                <>
                  <XCircle className="w-3.5 h-3.5 mr-1" />
                  <span>Confirmar Cancelación</span>
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
