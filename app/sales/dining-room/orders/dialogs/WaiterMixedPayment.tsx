"use client";

import { Camera, CircleDollarSign, Copy, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AdaptiveSelect } from "@/components/ui/searchable-select";
import { formatCurrency } from "@/lib/services/sales/tables.service";
import { generateDynamicYapeQR } from "@/lib/utils/yape-qr";
import { renderWaiterMixedBadge } from "./orderDialogHelpers";

export function WaiterMixedPayment({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const {
    paymentTypes,
    restaurantConfig,
    waiterYapeProofImage,
    setWaiterYapeProofImage,
    waiterPaymentMethod,
    waiterPaymentParts,
    addPaymentPart,
    removePaymentPart,
    updatePaymentPart,
    autofillRemaining,
  } = controller;
  return (
    <>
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

          <div className="flex flex-col gap-2.5 max-h-[58vh] sm:max-h-125 overflow-y-auto pr-1">
            {waiterPaymentParts.map((part, index) => {
              const selectedPaymentType = paymentTypes.find((t) => t.id === part.paymentTypeId);
              const isYape = selectedPaymentType?.name.toLowerCase().includes("yape");
              const partAmountNum = Number(part.amount) || 0;

              const waiterPartYapeQr =
                isYape && partAmountNum > 0 && waiterPaymentOrder
                  ? generateDynamicYapeQR({
                      phone: restaurantConfig?.yapePhone || restaurantConfig?.phone || "954316272",
                      amount: partAmountNum,
                      merchantName:
                        restaurantConfig?.yapeName ||
                        restaurantConfig?.commercialName ||
                        "Polleria",
                      orderCode: `${waiterPaymentOrder.code}-P${index + 1}`,
                      customQrImageUrl: restaurantConfig?.yapeQrImageUrl,
                    })
                  : null;

              const otherSum = waiterPaymentParts
                .filter((p) => p.id !== part.id)
                .reduce((s, p) => s + (Number(p.amount) || 0), 0);
              const remainingForThis = Math.max(
                0,
                Math.round((waiterPaymentOrder.total - otherSum) * 100) / 100,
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
                        updatePaymentPart(part.id, "paymentTypeId", Number(e.target.value), "mozo")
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
                          updatePaymentPart(part.id, "monto", e.target.value, "mozo")
                        }
                        className="h-8 pl-6 text-xs font-bold rounded-lg bg-slate-50"
                      />
                    </div>
                    {remainingForThis > 0 && Number(part.amount) !== remainingForThis && (
                      <button
                        type="button"
                        onClick={() => autofillRemaining(part.id, waiterPaymentOrder.total, "mozo")}
                        className="text-[10px] font-bold px-1.5 py-1 bg-amber-100 hover:bg-amber-200 text-amber-900 rounded transition-colors cursor-pointer shrink-0"
                        title="Asignar restante"
                      >
                        = S/{remainingForThis.toFixed(2)}
                      </button>
                    )}
                    {waiterPaymentParts.length > 2 && (
                      <button
                        type="button"
                        onClick={() => removePaymentPart(part.id, "mozo")}
                        className="p-1 text-slate-400 hover:text-rose-600 cursor-pointer shrink-0"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>

                  {/* QR Yape Oficial adaptado para esta parte */}
                  {isYape && partAmountNum > 0 && waiterPartYapeQr && (
                    <div className="p-3 bg-linear-to-br from-purple-50 to-indigo-50/70 border border-purple-200 rounded-xl flex flex-col sm:flex-row items-center sm:items-start gap-3 text-center sm:text-left mt-1.5 shadow-2xs">
                      <div className="p-1.5 bg-white border border-purple-200 rounded-xl shadow-xs shrink-0 flex flex-col items-center">
                        {}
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
                          El cliente debe escanear con su app Yape y transferir{" "}
                          <strong>{formatCurrency(partAmountNum)}</strong>.
                        </p>
                        <div className="p-2 bg-white rounded-lg border border-purple-100 text-[10.5px] flex flex-col gap-1 shadow-2xs text-left">
                          <div className="flex items-center justify-between">
                            <span className="text-slate-500 font-medium">Celular:</span>
                            <div className="flex items-center gap-1">
                              <span className="font-mono font-bold text-purple-950">
                                {waiterPartYapeQr.phoneDisplay || waiterPartYapeQr.phoneClean}
                              </span>
                              <button
                                type="button"
                                onClick={() => {
                                  void navigator.clipboard.writeText(waiterPartYapeQr.phoneClean);
                                  toast.success("Celular copiado.");
                                }}
                                className="p-0.5 hover:bg-purple-100 rounded text-purple-700 cursor-pointer"
                                title="Copiar celular"
                              >
                                <Copy className="w-3 h-3" />
                              </button>
                            </div>
                          </div>
                          <div className="flex items-center justify-between border-t border-purple-50 pt-1">
                            <span className="text-slate-500 font-medium">Titular:</span>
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
            const tp = paymentTypes.find((t) => t.id === p.paymentTypeId);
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
                        toast.error("La imagen no debe superar los 5MB.");
                        return;
                      }
                      const reader = new FileReader();
                      reader.onload = (ev) => {
                        const b64 = ev.target?.result as string;
                        if (b64) {
                          setWaiterYapeProofImage(b64);
                          toast.success("Foto del comprobante capturada.");
                        }
                      };
                      reader.readAsDataURL(file);
                    }}
                  />
                </label>
              ) : (
                <div className="flex items-center gap-2 p-1.5 bg-purple-50 rounded-lg border border-purple-200">
                  {}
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
                waiterPaymentParts.reduce((s, p) => s + (Number(p.amount) || 0), 0) * 100,
              ) / 100;
            const difference = Math.round((waiterPaymentOrder.total - covered) * 100) / 100;
            const isExact = Math.abs(difference) <= 0.05 && covered > 0;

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
    </>
  );
}
