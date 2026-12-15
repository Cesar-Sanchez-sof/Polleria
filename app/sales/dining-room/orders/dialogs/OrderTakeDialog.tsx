"use client";

import { RefreshCw, Send, Trash2, Users, Utensils } from "lucide-react";
import { toast } from "sonner";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { formatCurrency } from "@/lib/services/sales/tables.service";
import { isBeverage } from "@/lib/utils/product-category";
import { sanitizeOrderNote } from "@/lib/utils/text-input";
import { getItemNoteBadgeClass, getOrderDialogTitle } from "./orderDialogHelpers";

export function OrderTakeDialog({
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
                {getOrderDialogTitle(isEditing, isTakeaway, selectedTable?.number)}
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
            const remaining = max === null ? null : max - orderedQtyOf(product.id);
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
                  <h4 className="font-bold text-xs text-slate-900 line-clamp-1">{product.name}</h4>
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
                  key={`draft-${idx}`}
                  className="flex items-center justify-between bg-slate-50 p-2 rounded-xl border border-slate-200 text-xs"
                >
                  <div className="flex-1 mr-2">
                    <span className="font-bold text-slate-900 block line-clamp-1">{item.name}</span>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="text-[11px] text-slate-500">
                        Unit: S/ {item.unitPrice.toFixed(2)}
                      </span>
                      {getProductMaxQty(item.productId) !== null && (
                        <span
                          className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                            orderedQtyOf(item.productId) >= (getProductMaxQty(item.productId) ?? 0)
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
                          {item.notes.toLowerCase().includes("helada") && "❄️"}
                          {item.notes.toLowerCase().includes("sin helar") && "🥤"}
                          {item.notes}
                        </span>
                      )}
                      {isBeverage(item.name) && (
                        <button
                          type="button"
                          onClick={() => {
                            const isCold = (item.notes || "").toLowerCase().includes("helada");
                            const newTemp = isCold ? "Sin helar" : "Helada";
                            setOrderItems((prev) =>
                              prev.map((it, i) => (i === idx ? { ...it, notes: newTemp } : it)),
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
                      <span className="w-6 text-center font-bold font-mono">{item.quantity}</span>
                      <button
                        type="button"
                        onClick={() => changeItemQuantity(idx, 1)}
                        disabled={
                          getProductMaxQty(item.productId) !== null &&
                          orderedQtyOf(item.productId) >= (getProductMaxQty(item.productId) ?? 0)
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
            placeholder="Ej: Mesa con niños pequeños, traer servilletas extra (solo letras y números)"
            value={tableNote}
            onChange={(e) => setTableNote(sanitizeOrderNote(e.target.value))}
            className="bg-slate-50 text-xs h-8 rounded-lg"
          />
        </div>

        {/* Selección de Mesas Unidas (cuando el cliente ocupa más de 1 mesa) */}
        {!isTakeaway && !isEditing && selectedTable && (
          <div className="mt-2 p-2.5 rounded-xl border border-slate-200 bg-slate-50/70">
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                <Users className="w-3.5 h-3.5 text-slate-500" />
                <span>Unir mesa(s) adicional(es) para este cliente (Opcional):</span>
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
                          isSelected ? prev.filter((id) => id !== m.id) : [...prev, m.id],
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
              {tables.filter((m) => !m.occupied && m.id !== selectedTable.id).length === 0 && (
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
                <span>{isEditing ? "Guardar Cambios" : "Confirmar y Enviar a Cocina"}</span>
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
