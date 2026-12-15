"use client";

import { Building2, Check, ChevronsUpDown, X } from "lucide-react";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { Input } from "@/components/ui/input";
import { sanitizeAlphanumericText } from "@/lib/utils/text-input";

export interface SupplierItem {
  id: number;
  ruc: string;
  businessName: string;
  contactPerson?: string | null;
  address?: string | null;
  phone?: string | null;
  email?: string | null;
  active?: boolean;
}

interface SupplierSearchSelectProps {
  selectedSupplierId: number | "";
  onSelectSupplier: (supplier: SupplierItem) => void;
  /** Se invoca al borrar la selección actual para volver a elegir. */
  onClearSupplier: () => void;
  initialSuppliersList?: SupplierItem[];
}

const supplierLabel = (supplier: SupplierItem) => `${supplier.businessName} (${supplier.ruc})`;

/** Minúsculas y sin tildes, para que «avicola» encuentre «Avícola». */
const normalize = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/**
 * Combo box de proveedores ya registrados: solo permite elegir de la lista. Al tocar el campo con
 * un proveedor elegido se borra la selección para buscar otro filtrando mientras se escribe; si se
 * abandona sin elegir nada, se restaura el proveedor anterior.
 */
export function SupplierSearchSelect({
  selectedSupplierId,
  onSelectSupplier,
  onClearSupplier,
  initialSuppliersList = [],
}: SupplierSearchSelectProps) {
  const [query, setQuery] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const previousSupplierRef = useRef<SupplierItem | null>(null);

  const selectedSupplier = useMemo(
    () => initialSuppliersList.find((s) => s.id === Number(selectedSupplierId)) || null,
    [selectedSupplierId, initialSuppliersList],
  );

  // Con la lista cerrada el campo muestra el proveedor elegido (o queda vacío).
  useEffect(() => {
    if (!isOpen) setQuery(selectedSupplier ? supplierLabel(selectedSupplier) : "");
  }, [selectedSupplier, isOpen]);

  const closeWithoutChoice = () => {
    setIsOpen(false);
    const previous = previousSupplierRef.current;
    previousSupplierRef.current = null;
    if (previous && !selectedSupplierId) onSelectSupplier(previous);
  };

  useEffect(() => {
    if (!isOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        closeWithoutChoice();
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  });

  const displayedResults = useMemo(() => {
    const activeList = initialSuppliersList.filter((s) => s.active !== false);
    const cleanQuery = normalize(query.trim());
    if (!cleanQuery) return activeList;
    return activeList.filter((s) =>
      [s.ruc, s.businessName, s.contactPerson ?? ""].some((field) =>
        normalize(field).includes(cleanQuery),
      ),
    );
  }, [query, initialSuppliersList]);

  const startEditing = () => {
    if (selectedSupplier) {
      previousSupplierRef.current = selectedSupplier;
      onClearSupplier();
      setQuery("");
    }
    setIsOpen(true);
  };

  const handleSelect = (supplier: SupplierItem) => {
    previousSupplierRef.current = null;
    onSelectSupplier(supplier);
    setIsOpen(false);
  };

  const handleClear = () => {
    previousSupplierRef.current = null;
    onClearSupplier();
    setQuery("");
    setIsOpen(true);
  };

  return (
    <div ref={containerRef} className="relative w-full">
      <div className="relative flex items-center">
        <Building2 className="absolute left-3 h-4 w-4 text-muted-foreground pointer-events-none" />
        <Input
          type="text"
          role="combobox"
          aria-expanded={isOpen}
          aria-controls="supplier-options"
          autoComplete="off"
          autoCorrect="off"
          spellCheck={false}
          placeholder="Seleccionar proveedor registrado..."
          value={query}
          onChange={(e) => {
            setQuery(sanitizeAlphanumericText(e.target.value));
            setIsOpen(true);
          }}
          onFocus={startEditing}
          onClick={() => {
            if (!isOpen) startEditing();
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              closeWithoutChoice();
            } else if (e.key === "Enter") {
              e.preventDefault();
              if (isOpen && displayedResults.length > 0) handleSelect(displayedResults[0]);
            }
          }}
          className="pl-9 pr-16 h-10 text-xs bg-background font-medium focus-visible:ring-blue-500/20"
        />
        <div className="absolute right-2 flex items-center gap-1">
          {(selectedSupplier || query) && (
            <button
              type="button"
              aria-label="Borrar proveedor"
              onMouseDown={(e) => {
                e.preventDefault();
                handleClear();
              }}
              className="rounded p-1 text-muted-foreground hover:bg-accent hover:text-foreground cursor-pointer"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
          <ChevronsUpDown className="h-4 w-4 text-muted-foreground pointer-events-none" />
        </div>
      </div>

      {isOpen && (
        <div
          id="supplier-options"
          className="absolute z-[9999] left-0 top-full mt-1 max-h-64 overflow-y-auto rounded-lg border bg-popover p-1.5 text-popover-foreground shadow-2xl space-y-1 min-w-[320px] w-full"
        >
          <div className="px-2 py-1 text-[11px] font-semibold text-muted-foreground uppercase tracking-wider border-b">
            Proveedores registrados ({displayedResults.length})
          </div>

          {displayedResults.length > 0 ? (
            displayedResults.map((item) => {
              const isSelected = item.id === Number(selectedSupplierId);
              return (
                <button
                  key={item.id}
                  type="button"
                  onMouseDown={(e) => {
                    e.preventDefault();
                    handleSelect(item);
                  }}
                  className={`flex w-full items-center justify-between px-3 py-2 text-xs rounded-md hover:bg-accent hover:text-accent-foreground text-left transition-colors cursor-pointer ${
                    isSelected ? "bg-accent/80 font-medium" : ""
                  }`}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    {isSelected ? (
                      <Check className="h-4 w-4 text-blue-600 shrink-0" />
                    ) : (
                      <Building2 className="h-4 w-4 text-muted-foreground shrink-0" />
                    )}
                    <div className="truncate">
                      <span className="font-semibold text-foreground block truncate">
                        {item.businessName}
                      </span>
                      {item.contactPerson && (
                        <span className="text-[11px] text-muted-foreground block truncate">
                          Contacto: {item.contactPerson}
                        </span>
                      )}
                    </div>
                  </div>
                  <span className="font-mono text-[11px] bg-muted/70 px-2 py-0.5 rounded text-foreground shrink-0 ml-2">
                    {item.ruc.length === 8 ? "DNI: " : "RUC: "}
                    {item.ruc}
                  </span>
                </button>
              );
            })
          ) : (
            <div className="px-3 py-3 text-xs text-muted-foreground text-center">
              {query.trim()
                ? `Ningún proveedor registrado coincide con "${query.trim()}".`
                : "Aún no hay proveedores registrados."}{" "}
              Usa «+ Nuevo Proveedor» para registrarlo.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
