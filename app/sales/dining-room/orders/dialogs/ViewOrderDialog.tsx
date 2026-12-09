"use client";

import { Clock, Plus, Utensils } from "lucide-react";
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
import { formatCurrency } from "@/lib/services/sales/tables.service";
import { ORDER_STATUS_BADGE_CLASSES, ORDER_STATUS_LABELS } from "./orderDialogHelpers";

export function ViewOrderDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const { viewOrderModal, setViewOrderModal, openEditOrder } = controller;
  return (
    <Dialog
      open={viewOrderModal.open}
      onOpenChange={(open) => setViewOrderModal((prev) => ({ ...prev, open }))}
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
                {ORDER_STATUS_LABELS[viewOrderModal.order.status] ?? "Recibido"}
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
                {new Date(viewOrderModal.order.orderedAt).toLocaleTimeString("es-PE", {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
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
                Platos y Productos Ordenados ({viewOrderModal.order.items.length}):
              </span>
              <div className="flex flex-col gap-1.5 max-h-56 overflow-y-auto pr-1">
                {viewOrderModal.order.items.map((it, index) => (
                  <div
                    key={it.id ?? `row-${index}`}
                    className="flex items-center justify-between bg-slate-50 p-2.5 rounded-xl border border-slate-200 text-xs"
                  >
                    <div className="flex-1 mr-2">
                      <span className="font-bold text-slate-900 block">
                        <span className="text-red-700 mr-1.5 font-mono">{it.quantity}x</span>
                        {it.name || it.productName}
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
                  S/ {(viewOrderModal.order.total - viewOrderModal.order.total / 1.18).toFixed(2)}
                </span>
              </div>
              <div className="flex justify-between text-slate-900 font-extrabold text-base pt-1 border-t border-slate-200 mt-1">
                <span>TOTAL DE LA CUENTA:</span>
                <span className="text-red-700">{formatCurrency(viewOrderModal.order.total)}</span>
              </div>
            </div>

            <DialogFooter className="flex gap-2 pt-2 border-t border-slate-200">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setViewOrderModal((prev) => ({ ...prev, open: false }))}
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
