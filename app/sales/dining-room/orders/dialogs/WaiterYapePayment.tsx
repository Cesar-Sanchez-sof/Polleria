"use client";

import { Camera, CheckCircle2, Copy, QrCode, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { formatCurrency } from "@/lib/services/sales/tables.service";
import { readYapeProofImage } from "@/lib/utils/yape-proof-image";

export function WaiterYapePayment({
  controller,
  order: waiterPaymentOrder,
}: Readonly<{
  controller: SalesManagementController;
  order: NonNullable<SalesManagementController["waiterPaymentOrder"]>;
}>) {
  const {
    yapeOperationCode,
    setYapeOperationCode,
    waiterYapeProofImage,
    setWaiterYapeProofImage,
    waiterPaymentMethod,
    processingWaiterPayment,
    waiterYapeQr,
    executeWaiterPayment,
  } = controller;
  return (
    <>
      {/* MODO 2: YAPE DIRECTO (QR Y NÚMERO) */}
      {waiterPaymentMethod === "yape" && (
        <div className="bg-purple-50/70 border border-purple-200 p-4 rounded-2xl flex flex-col gap-3.5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 items-start">
            {/* Subcolumna 1: Datos de Cobro */}
            <div className="flex flex-col gap-3">
              <div className="bg-white border border-purple-200 rounded-xl p-3 flex flex-col gap-2.5 text-left shadow-2xs">
                <div className="flex items-center justify-between border-b border-purple-100 pb-2">
                  <span className="text-[11px] font-bold text-slate-500">Monto Exacto:</span>
                  <div className="flex items-center gap-1.5">
                    <span className="text-base font-black text-purple-900">
                      {formatCurrency(waiterPaymentOrder.total)}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        void navigator.clipboard.writeText(String(waiterPaymentOrder.total));
                        toast.success("Monto copiado al portapapeles.");
                      }}
                      className="p-1 hover:bg-purple-100 rounded text-purple-700 cursor-pointer"
                      title="Copiar monto"
                    >
                      <Copy className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between border-b border-purple-100 pb-2">
                  <span className="text-[11px] font-bold text-slate-500">Número Yape:</span>
                  <div className="flex items-center gap-1.5">
                    <span className="text-sm font-mono font-black text-purple-900">
                      {waiterYapeQr?.phoneDisplay || waiterYapeQr?.phoneClean || "954 316 272"}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        void navigator.clipboard.writeText(waiterYapeQr?.phoneClean || "954316272");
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
                    {waiterYapeQr?.merchantName || "El Buen Sabor a la Brasa"}
                  </span>
                </div>
              </div>

              {/* Campo Opcional Código de Operación */}
              <div className="bg-white border border-purple-200 rounded-xl p-3 flex flex-col gap-1.5 text-left shadow-2xs">
                <label
                  htmlFor="waiter-yape-op-code"
                  className="text-[11px] font-bold text-purple-950 block"
                >
                  Código de Operación / Aprobación (Opcional):
                </label>
                <Input
                  id="waiter-yape-op-code"
                  type="text"
                  maxLength={8}
                  placeholder="Ej: 123456 (del comprobante Yape)"
                  value={yapeOperationCode}
                  onChange={(e) => setYapeOperationCode(e.target.value.replaceAll(/\D/g, ""))}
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
                  Toma una foto de la pantalla de Yape del cliente. Se archivará en AWS S3 vinculada
                  a su boleta.
                </p>

                {!waiterYapeProofImage ? (
                  <label
                    htmlFor="waiter-camera-input"
                    className="w-full py-2.5 px-3 bg-purple-700 hover:bg-purple-800 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-2 cursor-pointer shadow-xs transition-colors"
                  >
                    <Camera className="w-4 h-4" />
                    <span>📸 Tomar Foto con Cámara / Subir Captura</span>
                    <input
                      id="waiter-camera-input"
                      type="file"
                      accept="image/*"
                      capture="environment"
                      className="hidden"
                      onChange={async (e) => {
                        const input = e.target;
                        const file = input.files?.[0];
                        input.value = "";
                        if (!file) return;
                        try {
                          setWaiterYapeProofImage(await readYapeProofImage(file));
                          toast.success("Foto del comprobante Yape capturada con éxito.");
                        } catch (error) {
                          toast.error(
                            error instanceof Error ? error.message : "No se pudo leer la imagen.",
                          );
                        }
                      }}
                    />
                  </label>
                ) : (
                  <div className="flex items-center gap-2.5 p-2 bg-purple-50 rounded-xl border border-purple-200">
                    {}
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
                        Se anexará a la boleta en S3 al validar cobro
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
                            onChange={async (e) => {
                              const input = e.target;
                              const file = input.files?.[0];
                              input.value = "";
                              if (!file) return;
                              try {
                                setWaiterYapeProofImage(await readYapeProofImage(file));
                                toast.success("Foto reemplazada correctamente.");
                              } catch (error) {
                                toast.error(
                                  error instanceof Error
                                    ? error.message
                                    : "No se pudo leer la imagen.",
                                );
                              }
                            }}
                          />
                        </label>
                        <button
                          type="button"
                          onClick={() => setWaiterYapeProofImage("")}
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
                    {waiterYapeQr.isCustomImage ? "QR OFICIAL EMPRESA" : "CÓDIGO YAPE DIRECTO"}
                  </span>
                  <span className="text-xs font-black text-purple-700 bg-purple-100 px-2 py-0.5 rounded-lg">
                    {waiterYapeQr.amountFormatted}
                  </span>
                </div>

                {}
                <img
                  src={waiterYapeQr.qrImageUrl}
                  alt="QR Oficial Yape"
                  className="w-44 h-44 rounded-xl border border-purple-100 bg-white p-1 object-contain shadow-xs"
                />

                <span className="text-[10.5px] text-purple-950 font-black block px-1">
                  📷 Escanea desde tu app Yape o transfiere al{" "}
                  {waiterYapeQr.phoneDisplay || waiterYapeQr.phoneClean}
                </span>

                <button
                  type="button"
                  disabled={processingWaiterPayment}
                  onClick={() => void executeWaiterPayment()}
                  className="w-full py-2.5 px-3 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 shadow-xs cursor-pointer transition-all mt-1 bg-linear-to-r from-purple-700 to-indigo-700 hover:from-purple-800 hover:to-indigo-800 text-white"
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
    </>
  );
}
