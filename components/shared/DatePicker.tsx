"use client";

import { CalendarDays, X } from "lucide-react";
import { useEffect, useState } from "react";
import { es } from "react-day-picker/locale";
import { CalendarMonthNav, firstOfMonth } from "@/components/shared/CalendarMonthNav";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import {
  displayToIso,
  isoToDisplay,
  isoToLocalDate,
  localDateToIso,
  maskDisplayDate,
} from "@/lib/utils/iso-date";

const DEFAULT_YEARS_BACK = 100;
const DEFAULT_YEARS_AHEAD = 10;

export interface DatePickerProps {
  /** Fecha ISO "YYYY-MM-DD" ("" = sin fecha). */
  value: string;
  onChange: (iso: string) => void;
  id?: string;
  /** Nombre del campo: agrega un `<input type="hidden">` para formularios con FormData. */
  name?: string;
  required?: boolean;
  /** Fecha mínima / máxima permitida (ISO, ambas inclusive). */
  min?: string;
  max?: string;
  disabled?: boolean;
  placeholder?: string;
  /** Muestra un botón para dejar la fecha vacía. */
  clearable?: boolean;
  invalid?: boolean;
  "aria-label"?: string;
  title?: string;
  /** Años que ofrece la lista cuando no hay min / max. */
  yearsBack?: number;
  yearsAhead?: number;
  /** Clases del contenedor (ancho, márgenes). */
  className?: string;
  /** Clases del campo de texto (alto, fondo, tamaño de letra, bordes). */
  inputClassName?: string;
}

/**
 * Campo de fecha en español. Se puede escribir como DD/MM/AAAA (las barras se ponen solas)
 * o abrir el calendario: lista de mes, lista de año y cuadrícula para marcar el día.
 * El valor que entrega es siempre ISO, igual que `<input type="date">`.
 */
export function DatePicker({
  value,
  onChange,
  id,
  name,
  required,
  min,
  max,
  disabled = false,
  placeholder = "DD/MM/AAAA",
  clearable = false,
  invalid = false,
  "aria-label": ariaLabel,
  title,
  yearsBack = DEFAULT_YEARS_BACK,
  yearsAhead = DEFAULT_YEARS_AHEAD,
  className,
  inputClassName,
}: Readonly<DatePickerProps>) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState(isoToDisplay(value));
  const [typedError, setTypedError] = useState(false);

  const selected = isoToLocalDate(value);
  const minDate = min ? isoToLocalDate(min) : undefined;
  const maxDate = max ? isoToLocalDate(max) : undefined;
  const currentYear = new Date().getFullYear();
  const firstMonth = minDate ?? new Date(currentYear - yearsBack, 0, 1);
  const lastMonth = maxDate ?? new Date(currentYear + yearsAhead, 11, 1);

  const [month, setMonth] = useState<Date>(firstOfMonth(selected ?? maxDate ?? new Date()));

  // El valor puede cambiar desde fuera (calendario, reinicio del formulario).
  useEffect(() => {
    setText(isoToDisplay(value));
    setTypedError(false);
    const date = isoToLocalDate(value);
    if (date) setMonth(firstOfMonth(date));
  }, [value]);

  const unavailableDays = [
    ...(minDate ? [{ before: minDate }] : []),
    ...(maxDate ? [{ after: maxDate }] : []),
  ];
  const showClear = clearable && value !== "" && !disabled;

  function isInRange(iso: string): boolean {
    return (!min || iso >= min) && (!max || iso <= max);
  }

  function handleTyping(raw: string) {
    const masked = maskDisplayDate(raw);
    setText(masked);
    if (masked === "") {
      setTypedError(false);
      onChange("");
      return;
    }
    const iso = displayToIso(masked);
    if (!iso) {
      // Incompleta: se sigue escribiendo; completa pero inexistente (31/02): se marca.
      setTypedError(masked.length === 10);
      return;
    }
    const inRange = isInRange(iso);
    setTypedError(!inRange);
    if (inRange) onChange(iso);
  }

  function handleBlur() {
    // Lo que no es una fecha válida dentro del rango vuelve al último valor bueno.
    const iso = displayToIso(text);
    // Un campo vacío solo se respeta si quien lo usa aceptó vaciar la fecha (value === "").
    const isValidOrEmptyAccepted =
      text === "" ? value === "" : Boolean(iso) && isInRange(iso as string);
    if (!isValidOrEmptyAccepted) {
      setText(isoToDisplay(value));
      setTypedError(false);
    }
  }

  return (
    <div className={cn("relative", className)}>
      <input
        id={id}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        maxLength={10}
        disabled={disabled}
        value={text}
        placeholder={placeholder}
        title={title}
        aria-label={ariaLabel}
        aria-required={required || undefined}
        aria-invalid={invalid || typedError || undefined}
        onChange={(event) => handleTyping(event.target.value)}
        onBlur={handleBlur}
        className={cn(
          "h-9 w-full min-w-0 rounded-md border border-input bg-transparent pl-9 text-sm shadow-xs outline-none transition-[color,box-shadow] placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive aria-invalid:ring-3 aria-invalid:ring-destructive/20 dark:bg-input/30",
          showClear ? "pr-8" : "pr-2.5",
          inputClassName,
        )}
      />
      {name && <input type="hidden" name={name} value={value} />}
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger
          disabled={disabled}
          aria-label="Abrir calendario"
          className="absolute left-1 top-1/2 -translate-y-1/2 rounded p-1.5 text-muted-foreground outline-none hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none"
        >
          <CalendarDays className="size-4" />
        </PopoverTrigger>
        <PopoverContent align="start" sideOffset={8} className="w-auto gap-0 p-3">
          <CalendarMonthNav
            className="mb-2"
            month={month}
            onMonthChange={setMonth}
            firstMonth={firstMonth}
            lastMonth={lastMonth}
          />
          <Calendar
            mode="single"
            locale={es}
            hideNavigation
            month={month}
            onMonthChange={setMonth}
            selected={selected}
            disabled={unavailableDays}
            className="p-0"
            classNames={{ month_caption: "hidden" }}
            onSelect={(day) => {
              if (!day) return;
              onChange(localDateToIso(day));
              setOpen(false);
            }}
          />
        </PopoverContent>
      </Popover>
      {showClear && (
        <button
          type="button"
          aria-label="Quitar fecha"
          onClick={() => onChange("")}
          className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
        >
          <X className="size-3.5" />
        </button>
      )}
    </div>
  );
}
