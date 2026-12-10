"use client";

import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import { useState } from "react";
import { MONTH_NAMES, NAV_SELECT_CLASS, yearOptions } from "@/components/shared/CalendarMonthNav";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { cn } from "@/lib/utils";

const DEFAULT_YEARS_BACK = 20;
const DEFAULT_YEARS_AHEAD = 2;
const MONTH_VALUE = /^(\d{4})-(\d{2})$/;

function parseMonth(value: string): { year: number; month: number } | undefined {
  const match = MONTH_VALUE.exec(value);
  if (!match) return undefined;
  const month = Number(match[2]) - 1;
  return month >= 0 && month <= 11 ? { year: Number(match[1]), month } : undefined;
}

function toMonthValue(year: number, month: number): string {
  return `${String(year).padStart(4, "0")}-${String(month + 1).padStart(2, "0")}`;
}

export interface MonthPickerProps {
  /** Mes "YYYY-MM" ("" = sin mes). */
  value: string;
  onChange: (month: string) => void;
  id?: string;
  /** Mes mínimo / máximo permitido ("YYYY-MM", inclusive). */
  min?: string;
  max?: string;
  disabled?: boolean;
  placeholder?: string;
  "aria-label"?: string;
  className?: string;
  /** Clases del botón del campo (alto, fondo, tamaño de letra). */
  inputClassName?: string;
}

/** Selector de mes en español (equivale a `<input type="month">`): año con lista y flechas, mes en cuadrícula. */
export function MonthPicker({
  value,
  onChange,
  id,
  min,
  max,
  disabled = false,
  placeholder = "Seleccionar mes",
  "aria-label": ariaLabel,
  className,
  inputClassName,
}: Readonly<MonthPickerProps>) {
  const [open, setOpen] = useState(false);
  const current = parseMonth(value);
  const today = new Date();
  const minParts = min ? parseMonth(min) : undefined;
  const maxParts = max ? parseMonth(max) : undefined;
  const firstYear = minParts?.year ?? today.getFullYear() - DEFAULT_YEARS_BACK;
  const lastYear = maxParts?.year ?? today.getFullYear() + DEFAULT_YEARS_AHEAD;
  const [viewYear, setViewYear] = useState(
    current?.year ?? Math.min(today.getFullYear(), lastYear),
  );

  function isAllowed(year: number, month: number): boolean {
    const iso = toMonthValue(year, month);
    return (!min || iso >= min) && (!max || iso <= max);
  }

  function changeYear(year: number) {
    setViewYear(Math.min(Math.max(year, firstYear), lastYear));
  }

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        if (next) setViewYear(current?.year ?? Math.min(today.getFullYear(), lastYear));
        setOpen(next);
      }}
    >
      <PopoverTrigger
        id={id}
        disabled={disabled}
        aria-label={ariaLabel}
        className={cn(
          "flex h-9 w-full items-center gap-2 rounded-md border border-input bg-transparent px-2.5 text-left text-sm shadow-xs outline-none transition-[color,box-shadow] focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 dark:bg-input/30",
          className,
          inputClassName,
        )}
      >
        <CalendarDays className="size-4 shrink-0 text-muted-foreground" />
        <span className={cn("truncate", !current && "text-muted-foreground")}>
          {current ? `${MONTH_NAMES[current.month]} ${current.year}` : placeholder}
        </span>
      </PopoverTrigger>
      <PopoverContent align="start" sideOffset={8} className="w-64 gap-0 p-3">
        <div className="mb-2 flex items-center gap-1.5">
          <button
            type="button"
            aria-label="Año anterior"
            disabled={viewYear <= firstYear}
            onClick={() => changeYear(viewYear - 1)}
            className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:pointer-events-none disabled:opacity-40"
          >
            <ChevronLeft className="size-4" />
          </button>
          <select
            aria-label="Año"
            value={viewYear}
            onChange={(event) => changeYear(Number(event.target.value))}
            className={cn(NAV_SELECT_CLASS, "min-w-0 flex-1")}
          >
            {yearOptions(firstYear, lastYear).map((year) => (
              <option key={year} value={year}>
                {year}
              </option>
            ))}
          </select>
          <button
            type="button"
            aria-label="Año siguiente"
            disabled={viewYear >= lastYear}
            onClick={() => changeYear(viewYear + 1)}
            className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:pointer-events-none disabled:opacity-40"
          >
            <ChevronRight className="size-4" />
          </button>
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          {MONTH_NAMES.map((name, month) => {
            const isSelected = current?.year === viewYear && current.month === month;
            return (
              <button
                key={name}
                type="button"
                disabled={!isAllowed(viewYear, month)}
                aria-pressed={isSelected}
                onClick={() => {
                  onChange(toMonthValue(viewYear, month));
                  setOpen(false);
                }}
                className={cn(
                  "rounded-md px-1 py-2 text-xs font-medium transition-colors hover:bg-muted disabled:pointer-events-none disabled:opacity-35",
                  isSelected && "bg-primary text-primary-foreground hover:bg-primary/90",
                )}
              >
                {name.slice(0, 3)}
              </button>
            );
          })}
        </div>
      </PopoverContent>
    </Popover>
  );
}
