"use client";

import { CheckCircle2, RefreshCw, Smartphone } from "lucide-react";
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
import { WaiterAccountSummary } from "./WaiterAccountSummary";
import { WaiterPaymentMethods } from "./WaiterPaymentMethods";

export function WaiterPaymentDialog({
  controller,
}: Readonly<{ controller: SalesManagementController }>) {
  const {
    waiterPaymentModalOpen,
    setWaiterPaymentModalOpen,
    waiterPaymentOrder,
    processingWaiterPayment,
    executeWaiterPayment,
  } = controller;
  return (
    <Dialog open={waiterPaymentModalOpen} onOpenChange={setWaiterPaymentModalOpen}>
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
              <WaiterAccountSummary controller={controller} order={waiterPaymentOrder} />
              <WaiterPaymentMethods controller={controller} order={waiterPaymentOrder} />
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
