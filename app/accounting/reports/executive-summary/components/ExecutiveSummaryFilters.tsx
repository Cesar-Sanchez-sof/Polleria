"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface Props {
  year: number;
  years: number[];
  onYear: (value: number) => void;
  currentYear: number;
}

/**
 * Filtro del Resumen Ejecutivo: selección del año calendario.
 */
export function ExecutiveSummaryFilters({
  year,
  years,
  onYear,
  currentYear,
}: Readonly<Props>) {
  return (
    <div className="flex flex-col gap-2 print:hidden">
      <div className="flex flex-wrap items-center gap-3 rounded-lg bg-slate-50/70 px-3 py-2.5 dark:border dark:border-slate-700 dark:bg-slate-800/75">
        <div className="flex flex-row items-center gap-2">
          <label
            htmlFor="executive-summary-year"
            className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-300"
          >
            Ejercicio
          </label>
          <Select
            value={String(year)}
            onValueChange={(value) => {
              if (value) onYear(Number(value));
            }}
          >
            <SelectTrigger
              id="executive-summary-year"
              className="h-9 w-40 rounded-lg border-slate-200 bg-white text-xs shadow-none dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100"
            >
              <SelectValue placeholder="Año" />
            </SelectTrigger>
            <SelectContent>
              {years.map((value) => (
                <SelectItem key={value} value={String(value)} className="text-xs">
                  <span className="font-semibold tabular-nums">{value}</span>
                  {value === currentYear ? (
                    <span className="ml-1 text-slate-400">(en curso)</span>
                  ) : null}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <span className="max-w-md text-[11px] text-slate-400 dark:text-slate-300">
          Consolida efectivo, rentabilidad, balance, rendimiento y posición del año calendario
          seleccionado.
        </span>
      </div>
    </div>
  );
}
