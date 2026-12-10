"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

export const MONTH_NAMES = Array.from({ length: 12 }, (_, month) => {
  const name = new Intl.DateTimeFormat("es-PE", { month: "long" }).format(new Date(2000, month, 1));
  return name.charAt(0).toUpperCase() + name.slice(1);
});

export const NAV_SELECT_CLASS =
  "h-8 rounded-md border border-input bg-background px-2 text-sm font-medium text-foreground shadow-xs outline-none transition-[color,box-shadow] focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 dark:bg-input/30 [&>option]:bg-popover [&>option]:text-popover-foreground";

const NAV_BUTTON_CLASS =
  "rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:pointer-events-none disabled:opacity-40";

export function firstOfMonth(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

/** Años que ofrece la lista: del más reciente al más antiguo. */
export function yearOptions(firstYear: number, lastYear: number): number[] {
  return Array.from({ length: Math.max(lastYear - firstYear + 1, 1) }, (_, i) => lastYear - i);
}

export interface CalendarMonthNavProps {
  /** Mes mostrado (cualquier día de ese mes). */
  month: Date;
  onMonthChange: (month: Date) => void;
  /** Límites de navegación (mes completo, inclusive). */
  firstMonth: Date;
  lastMonth: Date;
  className?: string;
}

/**
 * Cabecera del calendario: flechas, lista de mes y lista de año. Cualquier cambio queda
 * dentro de [firstMonth, lastMonth], así nunca se muestra un mes sin días disponibles.
 */
export function CalendarMonthNav({
  month,
  onMonthChange,
  firstMonth,
  lastMonth,
  className,
}: Readonly<CalendarMonthNavProps>) {
  const year = month.getFullYear();
  const firstAllowedMonth = year === firstMonth.getFullYear() ? firstMonth.getMonth() : 0;
  const lastAllowedMonth = year === lastMonth.getFullYear() ? lastMonth.getMonth() : 11;
  const earliest = firstOfMonth(firstMonth);
  const latest = firstOfMonth(lastMonth);

  function goTo(targetYear: number, monthIndex: number) {
    const target = new Date(targetYear, monthIndex, 1);
    onMonthChange(target < earliest ? earliest : target > latest ? latest : target);
  }

  const atStart = firstOfMonth(month) <= earliest;
  const atEnd = firstOfMonth(month) >= latest;

  return (
    <div className={cn("flex items-center gap-1.5", className)}>
      <button
        type="button"
        aria-label="Mes anterior"
        disabled={atStart}
        onClick={() => goTo(year, month.getMonth() - 1)}
        className={NAV_BUTTON_CLASS}
      >
        <ChevronLeft className="size-4" />
      </button>
      <select
        aria-label="Mes"
        value={month.getMonth()}
        onChange={(event) => goTo(year, Number(event.target.value))}
        className={cn(NAV_SELECT_CLASS, "min-w-0 flex-1")}
      >
        {MONTH_NAMES.map((name, index) =>
          index >= firstAllowedMonth && index <= lastAllowedMonth ? (
            <option key={name} value={index}>
              {name}
            </option>
          ) : null,
        )}
      </select>
      <select
        aria-label="Año"
        value={year}
        onChange={(event) => goTo(Number(event.target.value), month.getMonth())}
        className={cn(NAV_SELECT_CLASS, "w-[5.5rem]")}
      >
        {yearOptions(firstMonth.getFullYear(), lastMonth.getFullYear()).map((optionYear) => (
          <option key={optionYear} value={optionYear}>
            {optionYear}
          </option>
        ))}
      </select>
      <button
        type="button"
        aria-label="Mes siguiente"
        disabled={atEnd}
        onClick={() => goTo(year, month.getMonth() + 1)}
        className={NAV_BUTTON_CLASS}
      >
        <ChevronRight className="size-4" />
      </button>
    </div>
  );
}
