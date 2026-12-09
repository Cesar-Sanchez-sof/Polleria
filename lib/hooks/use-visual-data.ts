"use client";

import { useMemo } from "react";
import useSWR from "swr";
import { resolveDateRange, resolvePreviousRange } from "@/lib/dashboards/date-utils";
import type { WidgetDataConfig } from "@/lib/dashboards/widget-schema";
import { filterRuleSchema } from "@/lib/dashboards/widget-schema";
import { useDashboardEditorStore } from "@/lib/store/dashboard-editor-store";

export interface CatalogField {
  id: string;
  label: string;
  kind: "dimension" | "measure";
  dataType: "string" | "number" | "date";
  allowedAggregations?: string[];
  hasTime?: boolean;
  supportedGranularities?: string[];
  valueLabels?: Record<string, string>;
  isCalculated?: boolean;
  description?: string;
  filterable?: boolean;
}

export interface CatalogDataset {
  id: string;
  label: string;
  description: string;
  isTransactional: boolean;
  defaultDateField?: string;
  fields: CatalogField[];
}

export interface NormalizedQueryResult {
  dataset: string;
  rows: Record<string, string | number | boolean | null>[];
  meta: {
    axis?: string;
    legend?: string;
    metrics: string[];
    totalRows: number;
    truncated: boolean;
    engine: "prisma_aggregate" | "prisma_groupby" | "in_memory_hybrid";
  };
}

export interface VisualDataResult {
  data: NormalizedQueryResult | null;
  previousData?: NormalizedQueryResult | null;
  isLoading: boolean;
  isValidating: boolean;
  error: string | null;
  isTruncated: boolean;
  mutate: () => Promise<unknown>;
  /** true si crossFilters está activo pero ningún campo del filtro existe en este dataset */
  hasIncompatibleCrossFilter: boolean;
  /** true si crossFilters está activo y al menos un campo del filtro existe en este dataset */
  hasCrossFilterApplied: boolean;
}

/**
 * Fetcher GET para el endpoint seguro de datos en modo share.
 * No envía config desde el cliente — la config se lee de la BD en el servidor.
 */
async function getWidgetFetcher(url: string): Promise<NormalizedQueryResult> {
  const res = await fetch(url);

  if (res.status === 403) {
    throw new Error("Sin permiso para ver estos datos");
  }
  if (!res.ok) {
    const errorBody = await res.json().catch(() => null);
    throw new Error(errorBody?.error || `Error inesperado al cargar datos (${res.status}).`);
  }

  const json = await res.json();
  return json.data;
}

/**
 * Fetcher para la API de consulta analítica estilo Power BI.
 */
async function queryFetcher([url, queryData]: [
  string,
  WidgetDataConfig,
]): Promise<NormalizedQueryResult> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(queryData),
  });

  if (res.status === 403) {
    throw new Error("Sin permiso para ver estos datos");
  }

  if (res.status === 400) {
    const errorBody = await res.json().catch(() => null);
    const friendlyMessage =
      errorBody?.error ||
      "La consulta no pudo completarse. Revisa la configuración de campos o filtros.";
    throw new Error(friendlyMessage);
  }

  if (!res.ok) {
    const errorBody = await res.json().catch(() => null);
    throw new Error(errorBody?.error || `Error inesperado al cargar datos (${res.status}).`);
  }

  const json = await res.json();
  return json.data;
}

/**
 * Hook cliente para consultar datos analíticos de un visual con caché SWR.
 *
 * @param dataConfig - Configuración del widget (puede ser null/undefined si aún no está configurado)
 * @param widgetId - ID del widget (para excluir como origen de cross-filter)
 * @param options.dashboardId - ID del dashboard (requerido para modo share)
 * @param options.isShareMode - Si true, usa el endpoint seguro GET /api/dashboards/[id]/widgets/[widgetId]/data
 */
export function useVisualData(
  dataConfig?: WidgetDataConfig | null,
  widgetId?: string,
  options?: { dashboardId?: string; isShareMode?: boolean },
): VisualDataResult {
  const crossFilters = useDashboardEditorStore((s) => s.crossFilters);
  const globalDateRange = useDashboardEditorStore((s) => s.globalDateRange);
  const { catalog } = useDashboardCatalog();

  // Resuelve dateRange relativo a un filtro between concreto antes de llamar a /query
  const resolvedConfig = useMemo(() => {
    if (!dataConfig) return null;
    let filters = [...(dataConfig.filters || [])];

    // Determinar qué dateRange aplicar: globalDateRange tiene prioridad si existe campo de fecha
    const effectiveDateField =
      dataConfig.dateRange?.field ||
      catalog.find((d) => d.id === dataConfig.dataset)?.defaultDateField ||
      catalog.find((d) => d.id === dataConfig.dataset)?.fields.find((f) => f.dataType === "date")
        ?.id;

    const activeDateRange =
      globalDateRange && effectiveDateField
        ? {
            field: effectiveDateField,
            preset: globalDateRange.preset,
            from: globalDateRange.from,
            to: globalDateRange.to,
          }
        : dataConfig.dateRange;

    if (activeDateRange) {
      const resolvedRange = resolveDateRange(activeDateRange);
      // Reemplaza o agrega el filtro between sobre el campo de fecha indicado
      filters = filters.filter((f) => f.field !== activeDateRange.field);
      filters.push({
        field: activeDateRange.field,
        operator: "between",
        value: resolvedRange,
      });
    }

    // Inyectar crossFilter: SOLO si config.data.dataset === datasetId y el widget no es el origen
    if (crossFilters && dataConfig.dataset) {
      const matchesDataset = dataConfig.dataset === crossFilters.datasetId;
      const isNotSource = !widgetId || widgetId !== crossFilters.sourceWidgetId;

      if (matchesDataset && isNotSource) {
        const operator = Array.isArray(crossFilters.value) ? "between" : "eq";
        const candidate = {
          field: crossFilters.field,
          operator,
          value: crossFilters.value,
        };
        const parsed = filterRuleSchema.safeParse(candidate);
        if (parsed.success) {
          const existingIdx = filters.findIndex((f) => f.field === crossFilters.field);
          if (existingIdx >= 0) {
            const existing = filters[existingIdx];
            // Si ambos son between (rango de fechas) -> intersección de rangos
            if (
              existing.operator === "between" &&
              Array.isArray(existing.value) &&
              existing.value.length === 2 &&
              parsed.data.operator === "between" &&
              Array.isArray(parsed.data.value) &&
              parsed.data.value.length === 2
            ) {
              const start1 = String(existing.value[0]).trim().slice(0, 10);
              const end1 = String(existing.value[1]).trim().slice(0, 10);
              const start2 = String(parsed.data.value[0]).trim().slice(0, 10);
              const end2 = String(parsed.data.value[1]).trim().slice(0, 10);
              const maxStart = start1 > start2 ? start1 : start2;
              const minEnd = end1 < end2 ? end1 : end2;
              filters[existingIdx] = {
                field: crossFilters.field,
                operator: "between",
                value: [maxStart, minEnd],
              };
            } else {
              // Con otros operadores: no se pisan, se combinan (Prisma AND)
              filters.push(parsed.data);
            }
          } else {
            filters.push(parsed.data);
          }
        }
      }
    }

    return {
      ...dataConfig,
      filters,
    };
  }, [dataConfig, crossFilters, widgetId, globalDateRange, catalog]);

  // Si el rango resultante de la intersección tiene inicio > fin, la intersección es vacía
  const hasEmptyDateRange = useMemo(() => {
    if (!resolvedConfig?.filters) return false;
    return resolvedConfig.filters.some((f) => {
      if (f.operator === "between" && Array.isArray(f.value) && f.value.length === 2) {
        const s = String(f.value[0]).trim().slice(0, 10);
        const e = String(f.value[1]).trim().slice(0, 10);
        return s > e;
      }
      return false;
    });
  }, [resolvedConfig]);

  const emptyDataResult: NormalizedQueryResult = useMemo(
    () => ({
      dataset: resolvedConfig?.dataset || "",
      rows: [],
      meta: {
        metrics: (resolvedConfig?.values || []).map((v) => `${v.field}_${v.agg}`),
        totalRows: 0,
        truncated: false,
        engine: "in_memory_hybrid",
      },
    }),
    [resolvedConfig],
  );

  // Un visual está listo para consultar si tiene dataset y al menos una medida configurada
  // Si la intersección de fechas es vacía (inicio > fin), NO se hace la petición HTTP
  const isValid = Boolean(
    !hasEmptyDateRange &&
      resolvedConfig &&
      resolvedConfig.dataset &&
      resolvedConfig.dataset.trim() !== "" &&
      resolvedConfig.values &&
      resolvedConfig.values.length > 0,
  );

  // Modo share: usa endpoint GET seguro en vez del POST genérico
  const isShareMode = Boolean(options?.isShareMode);
  const shareDashboardId = options?.dashboardId;
  const shareEndpointUrl =
    isShareMode && shareDashboardId && widgetId
      ? `/api/dashboards/${shareDashboardId}/widgets/${widgetId}/data`
      : null;

  // La clave de SWR usa el payload con el filtro ya resuelto
  // En modo share: clave GET simple; en modo normal: clave [url, config]
  const key = hasEmptyDateRange
    ? null
    : isShareMode && shareEndpointUrl
      ? shareEndpointUrl
      : isValid
        ? (["/api/dashboards/query", resolvedConfig] as [string, WidgetDataConfig])
        : null;

  // SWR en modo share (GET sin body)
  const {
    data: shareData,
    error: shareError,
    isLoading: shareLoading,
    isValidating: shareValidating,
    mutate: shareMutate,
  } = useSWR<NormalizedQueryResult, Error>(
    isShareMode && shareEndpointUrl && !hasEmptyDateRange ? shareEndpointUrl : null,
    getWidgetFetcher,
    {
      revalidateOnFocus: false,
      dedupingInterval: 10000,
      shouldRetryOnError: false,
    },
  );

  // SWR en modo normal (POST con config)
  const normalKey =
    !isShareMode && isValid
      ? (["/api/dashboards/query", resolvedConfig] as [string, WidgetDataConfig])
      : null;

  const { data, error, isLoading, isValidating, mutate } = useSWR<NormalizedQueryResult, Error>(
    normalKey,
    queryFetcher,
    {
      revalidateOnFocus: false,
      dedupingInterval: 10000,
      shouldRetryOnError: false,
    },
  );

  // Configuración para el período anterior si se especificó compare: 'previousPeriod'
  const previousConfig = useMemo(() => {
    if (!dataConfig || dataConfig.compare !== "previousPeriod" || !dataConfig.dateRange) {
      return null;
    }
    const previousRange = resolvePreviousRange(dataConfig.dateRange);
    let filters = [...(dataConfig.filters || [])];
    filters = filters.filter((f) => f.field !== dataConfig.dateRange?.field);
    filters.push({
      field: dataConfig.dateRange.field,
      operator: "between",
      value: previousRange,
    });
    return {
      ...dataConfig,
      dateRange: undefined,
      filters,
    };
  }, [dataConfig]);

  const prevKey =
    previousConfig && isValid
      ? (["/api/dashboards/query", previousConfig] as [string, WidgetDataConfig])
      : null;

  const { data: previousData } = useSWR<NormalizedQueryResult, Error>(prevKey, queryFetcher, {
    revalidateOnFocus: false,
    dedupingInterval: 10000,
    shouldRetryOnError: false,
  });

  return {
    data: hasEmptyDateRange ? emptyDataResult : isShareMode ? shareData || null : data || null,
    previousData: previousData || null,
    isLoading: hasEmptyDateRange ? false : isShareMode ? shareLoading : isValid ? isLoading : false,
    isValidating: isShareMode ? shareValidating : isValidating,
    error: hasEmptyDateRange
      ? null
      : isShareMode
        ? shareError
          ? shareError.message
          : null
        : error
          ? error.message
          : null,
    isTruncated: Boolean(isShareMode ? shareData?.meta?.truncated : data?.meta?.truncated),
    mutate: isShareMode ? shareMutate : mutate,
    hasIncompatibleCrossFilter: false,
    hasCrossFilterApplied: (() => {
      if (!crossFilters || !dataConfig?.dataset) return false;
      const matchesDataset = dataConfig.dataset === crossFilters.datasetId;
      const isNotSource = !widgetId || widgetId !== crossFilters.sourceWidgetId;
      return matchesDataset && isNotSource;
    })(),
  };
}

/**
 * Fetcher para el catálogo semántico de dashboards.
 */
async function catalogFetcher(url: string): Promise<CatalogDataset[]> {
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error("No se pudo cargar el catálogo de datasets.");
  }
  const json = await res.json();
  return json.data || [];
}

/**
 * Hook para obtener los metadatos serializables de los datasets permitidos por RBAC.
 */
export function useDashboardCatalog() {
  const { data, error, isLoading, mutate } = useSWR<CatalogDataset[], Error>(
    "/api/dashboards/catalog",
    catalogFetcher,
    {
      revalidateOnFocus: false,
      dedupingInterval: 60000,
    },
  );

  return {
    catalog: data || [],
    isLoading,
    error: error ? error.message : null,
    mutate,
  };
}
