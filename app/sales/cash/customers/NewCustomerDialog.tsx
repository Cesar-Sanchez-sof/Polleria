"use client";

import { CheckCircle2, RefreshCw, Search, Users } from "lucide-react";
import type { SalesManagementController } from "@/app/sales/_shared/useSalesManagement";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { sanitizePersonName } from "@/lib/utils/person-name";

export function NewCustomerDialog({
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
    <Dialog open={newCustomerModalOpen} onOpenChange={setNewCustomerModalOpen}>
      <DialogContent className="w-[95vw] sm:max-w-md rounded-2xl p-4 sm:p-6 bg-white">
        <DialogHeader className="pb-3 border-b border-slate-200">
          <DialogTitle className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Users className="w-5 h-5 text-red-700" />
            <span>Registrar Nuevo Cliente</span>
          </DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-3 mt-2">
          <div>
            <span className="text-xs font-bold text-slate-700 block mb-1">Tipo de Persona:</span>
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
            <label
              htmlFor="new-customer-doc"
              className="text-xs font-bold text-slate-700 block mb-1"
            >
              {newCustomerType === "Natural" ? "DNI (8 dígitos):" : "RUC (11 dígitos):"}
            </label>
            <div className="flex gap-1.5">
              <Input
                id="new-customer-doc"
                placeholder={newCustomerType === "Natural" ? "Ej: 47829103" : "Ej: 20601234567"}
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
            <label
              htmlFor="new-customer-name"
              className="text-xs font-bold text-slate-700 block mb-1"
            >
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
              onChange={(e) =>
                setNewCustomerName(
                  newCustomerType === "Natural"
                    ? sanitizePersonName(e.target.value)
                    : e.target.value,
                )
              }
              className="bg-slate-50 text-xs h-9 rounded-xl"
            />
          </div>

          {newCustomerType === "Natural" && (
            <div>
              <label
                htmlFor="new-customer-lastname"
                className="text-xs font-bold text-slate-700 block mb-1"
              >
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
            <label
              htmlFor="new-customer-phone"
              className="text-xs font-bold text-slate-700 block mb-1"
            >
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
