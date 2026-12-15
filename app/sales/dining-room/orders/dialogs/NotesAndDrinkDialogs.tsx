"use client";

import { GlassWater } from "lucide-react";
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
import { sanitizeAlphanumericText } from "@/lib/utils/text-input";

export function NotesAndDrinkDialogs({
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
              placeholder="Ej: Papas bien doradas sin mayonesa (solo letras y números)"
              value={noteText}
              onChange={(e) => setNoteText(sanitizeAlphanumericText(e.target.value))}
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
                    prev.map((it, i) => (i === noteIndex ? { ...it, notes: noteText } : it)),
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
                  {pendingDrinkProduct ? pendingDrinkProduct.name : "Seleccione temperatura"}
                </p>
              </div>
            </div>
          </DialogHeader>

          <div className="space-y-4 my-2">
            <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
              Seleccione la preferencia para el despacho del mozo y servicio de mesa:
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
                  <Badge className="bg-amber-600 text-white font-bold text-[10px]">Al Tiempo</Badge>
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
                onChange={(e) => setDrinkExtraNotes(sanitizeAlphanumericText(e.target.value))}
                placeholder="Ej: con vasos con hielo o con limón (solo letras y números)"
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
