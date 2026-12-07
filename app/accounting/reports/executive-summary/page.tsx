"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { CalendarRange, LayoutDashboard, Printer } from "lucide-react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { ExecutiveSummaryFilters } from "./components/ExecutiveSummaryFilters";
import { ExecutiveSummaryPanel } from "./components/ExecutiveSummaryPanel";
import { ReportInterpreterButton } from "@/components/accounting/ReportInterpreterButton";
import {
  getExecutiveSummary,
  formatYear,
  type ExecutiveSummary,
} from "@/lib/services/accounting/executive-summary.service";

/** Años ofrecidos en el selector: 5 atrás, el actual y el siguiente. */
function yearOptions(current: number): number[] {
  return Array.from({ length: 7 }, (_, index) => current - 4 + index);
}

/**
 * Resumen Ejecutivo: consolida efectivo, rentabilidad, balance general,
 * rendimiento y posición del ejercicio seleccionado.
 */
export default function ExecutiveSummaryPage() {
  const currentYear = useMemo(() => new Date().getUTCFullYear(), []);
  const years = useMemo(() => yearOptions(currentYear), [currentYear]);

  const [year, setYear] = useState<number>(currentYear);
  const [summary, setSummary] = useState<ExecutiveSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const requestRef = useRef(0);

  const isCustomYear = year !== currentYear;

  const load = useCallback(async (targetYear: number) => {
    const request = ++requestRef.current;
    setLoading(true);
    setError(null);
    try {
      const data = await getExecutiveSummary(targetYear);
      if (request !== requestRef.current) return;
      setSummary(data);
    } catch (e) {
      if (request !== requestRef.current) return;
      setSummary(null);
      setError(
        e instanceof Error
          ? e.message
          : "No se pudo generar el Resumen Ejecutivo.",
      );
    } finally {
      if (request === requestRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Se difiere al siguiente tick para no invocar setState de forma síncrona
    // dentro del cuerpo del efecto (regla react-hooks/set-state-in-effect).
    const timer = setTimeout(() => {
      void load(year);
    }, 0);
    return () => clearTimeout(timer);
  }, [year, load]);

  return (
    <>
      <ModuleHeader
        title="Resumen Ejecutivo"
        subtitle="Efectivo, rentabilidad, balance, rendimiento y posición del ejercicio."
        icon={LayoutDashboard}
        iconClassName="bg-slate-900 text-white dark:bg-slate-800 dark:text-slate-100"
        primaryButton={
          <ReportInterpreterButton
            reportType="executive-summary"
            reportTitle="Resumen Ejecutivo"
            periodOrCutOff={formatYear(year)}
            getData={() => summary}
            disabled={loading || !summary}
          />
        }
      >
        <span className="hidden rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs text-slate-500 dark:bg-slate-800 dark:text-slate-300 2xl:inline">
          Ejercicio:{" "}
          <span className="font-semibold text-slate-900 dark:text-slate-100">
            {formatYear(year)}
          </span>
        </span>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onClick={() => setYear(currentYear)}
          disabled={!isCustomYear}
          aria-label="Usar el año en curso"
          title="Usar el año en curso"
          className="h-9 w-9 gap-1.5 rounded-lg border-border bg-white p-0 text-xs font-semibold text-foreground shadow-none hover:bg-muted dark:bg-slate-800 dark:hover:bg-slate-700 xl:w-auto xl:px-3 print:hidden"
        >
          <CalendarRange className="h-4 w-4" />
          <span className="hidden xl:inline">Este año</span>
        </Button>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onClick={() => window.print()}
          aria-label="Imprimir resumen ejecutivo"
          title="Imprimir resumen ejecutivo"
          className="h-9 w-9 gap-1.5 rounded-lg border-border bg-white p-0 text-xs font-semibold text-foreground shadow-none hover:bg-muted dark:bg-slate-800 dark:hover:bg-slate-700 xl:w-auto xl:px-3 print:hidden"
        >
          <Printer className="h-4 w-4" />
          <span className="hidden xl:inline">Imprimir</span>
        </Button>
      </ModuleHeader>

      <main className="relative flex-1 w-full min-w-0 p-3 sm:p-4 md:p-6">
        <div className="flex flex-col w-full gap-5">
          <Card className="flex flex-col gap-5 rounded-xl bg-white p-4 shadow-sm ring-0 sm:p-6 dark:border-slate-700 dark:bg-slate-900 print:border-0 print:shadow-none">
            <ExecutiveSummaryFilters
              year={year}
              years={years}
              onYear={setYear}
              currentYear={currentYear}
            />
            <ExecutiveSummaryPanel
              summary={summary}
              loading={loading}
              error={error}
            />
          </Card>
        </div>
      </main>
    </>
  );
}
