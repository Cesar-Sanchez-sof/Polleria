"use client";

import {
  AlertCircle,
  ExternalLink,
  FileText,
  Image as ImageIcon,
  Printer,
  Receipt,
  RefreshCw,
  XCircle,
} from "lucide-react";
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
import { sanitizeAlphanumericText } from "@/lib/utils/text-input";

export function TicketAndCancelDialogs({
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
    yapeProofModalOpen,
    setYapeProofModalOpen,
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
                {restaurantConfig?.city ? `- ${restaurantConfig.city}` : "- Lima, Perú"}
              </p>
            </div>

            <div className="flex flex-col gap-0.5 text-[10px] text-slate-600 pb-2 border-b border-dashed border-slate-300">
              <div className="flex justify-between">
                <span>COMPROBANTE:</span>
                <span className="font-bold text-slate-900">{issuedVoucher?.voucherType}</span>
              </div>
              <div className="flex justify-between">
                <span>NÚMERO:</span>
                <span className="font-bold text-slate-900">{issuedVoucher?.fullCode}</span>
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
                <span>{issuedVoucher?.customer?.documentNumber || "00000000"}</span>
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
                  <span className="font-semibold">S/ {Number(it.subtotal ?? 0).toFixed(2)}</span>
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
                <span className="font-bold">{issuedVoucher?.paymentMethod}</span>
              </div>
              {issuedVoucher?.change ? (
                <div className="flex justify-between text-emerald-800 font-bold">
                  <span>VUELTO:</span>
                  <span>S/ {issuedVoucher.change.toFixed(2)}</span>
                </div>
              ) : null}
            </div>

            <div className="text-center text-[9px] text-slate-500 pt-2 border-t border-dashed border-slate-300 italic">
              <p>{restaurantConfig?.ticketFooter || "¡GRACIAS POR SU PREFERENCIA!"}</p>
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
            {issuedVoucher?.voucherUrl && (
              <a
                href={issuedVoucher.voucherUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-xl border border-blue-200 bg-blue-50 hover:bg-blue-100 text-blue-700 transition-colors shadow-2xs"
                title="Ver comprobante en PDF"
              >
                <FileText className="w-3.5 h-3.5 text-blue-600" />
                <span>Ver comprobante PDF</span>
              </a>
            )}
            {issuedVoucher?.yapeProofUrl && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setYapeProofModalOpen(true)}
                className="inline-flex items-center gap-1.5 text-xs font-bold rounded-xl border-purple-200 bg-purple-50 hover:bg-purple-100 text-purple-700"
                title="Ver la foto del comprobante de Yape"
              >
                <ImageIcon className="w-3.5 h-3.5" />
                <span>Ver foto de Yape</span>
              </Button>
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
      <Dialog open={yapeProofModalOpen} onOpenChange={setYapeProofModalOpen}>
        <DialogContent className="w-[95vw] sm:max-w-md max-h-[92vh] overflow-y-auto rounded-2xl p-4 bg-white">
          <DialogHeader className="pb-2 border-b border-slate-200">
            <DialogTitle className="text-sm font-bold text-slate-900 flex items-center justify-between pr-8">
              <span className="flex items-center gap-1.5">
                <ImageIcon className="w-4 h-4 text-purple-600" />
                <span>Comprobante de pago Yape</span>
              </span>
              <Badge className="bg-purple-100 text-purple-800 font-mono text-[10px]">
                {issuedVoucher?.fullCode}
              </Badge>
            </DialogTitle>
          </DialogHeader>

          {issuedVoucher?.yapeProofUrl ? (
            <div className="flex flex-col gap-3">
              {/* Imagen servida por un endpoint autenticado: next/image no puede optimizarla */}
              {}
              <img
                src={issuedVoucher.yapeProofUrl}
                alt={`Captura del pago con Yape de ${issuedVoucher.fullCode}`}
                className="w-full max-h-[65vh] rounded-xl border border-slate-200 bg-slate-50 object-contain"
              />
              <div className="grid grid-cols-2 gap-2 text-xs text-slate-700">
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-2">
                  <p className="text-[10px] font-bold uppercase text-slate-400">Cliente</p>
                  <p className="font-semibold">{issuedVoucher.customer.firstName}</p>
                </div>
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-2">
                  <p className="text-[10px] font-bold uppercase text-slate-400">
                    Monto a verificar
                  </p>
                  <p className="font-mono font-bold">{formatCurrency(issuedVoucher.total)}</p>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500">Esta venta no tiene foto de comprobante.</p>
          )}

          <DialogFooter className="flex flex-wrap gap-2 pt-2 border-t border-slate-200">
            {issuedVoucher?.yapeProofUrl && (
              <a
                href={issuedVoucher.yapeProofUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 transition-colors"
              >
                <ExternalLink className="w-3.5 h-3.5" />
                <span>Abrir en otra pestaña</span>
              </a>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setYapeProofModalOpen(false)}
              className="text-xs font-semibold rounded-xl"
            >
              Cerrar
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
                  El pedido pasará inmediatamente a estado <strong>Cancelado</strong>.
                </li>
                <li>
                  Si ocupaba mesa(s), <strong>quedarán disponibles</strong> de inmediato.
                </li>
                <li>
                  Se devolverá al stock el inventario descontado por los productos del pedido.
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
                  Items: {orderToCancel.items.map((i) => `${i.quantity}x ${i.name}`).join(", ")}
                </div>
              </div>
            )}

            {/* Usuario responsable */}
            <div className="flex flex-col gap-1.5">
              <label htmlFor="cancel-user" className="text-xs font-bold text-slate-700">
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
                <span className="text-rose-600 text-[10px] font-semibold">* Requerido</span>
              </label>
              <textarea
                id="cancel-reason"
                value={cancelReason}
                onChange={(e) => setCancelReason(sanitizeAlphanumericText(e.target.value))}
                placeholder="Indique el motivo de la cancelación (solo letras y números)"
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
