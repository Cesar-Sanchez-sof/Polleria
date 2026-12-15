import type { ComponentType } from "react";
import type { VisualType } from "@/lib/dashboards/widget-schema";
import { BarColumnRenderer } from "./BarColumnRenderer";

import { CardRenderer } from "./CardRenderer";
import { ComboRenderer } from "./ComboRenderer";
import { FunnelRenderer } from "./FunnelRenderer";
import { GaugeRenderer } from "./GaugeRenderer";
import { HeatmapRenderer } from "./HeatmapRenderer";
import { KpiTrendRenderer } from "./KpiTrendRenderer";
import { LineAreaRenderer } from "./LineAreaRenderer";
import { MatrixRenderer } from "./MatrixRenderer";
import { MultiCardRenderer } from "./MultiCardRenderer";
import { ParetoRenderer } from "./ParetoRenderer";
import { PieDonutRenderer } from "./PieDonutRenderer";
import { RadarRenderer } from "./RadarRenderer";
import type { VisualRendererProps } from "./renderer-types";
import { ScatterRenderer } from "./ScatterRenderer";
import { TableRenderer } from "./TableRenderer";
import { TreemapRenderer } from "./TreemapRenderer";
import { WaterfallRenderer } from "./WaterfallRenderer";

export * from "./BarColumnRenderer";
export * from "./CardRenderer";
export * from "./ComboRenderer";
export * from "./FunnelRenderer";
export * from "./GaugeRenderer";
export * from "./HeatmapRenderer";
export * from "./KpiTrendRenderer";
export * from "./LineAreaRenderer";
export * from "./MatrixRenderer";
export * from "./MultiCardRenderer";
export * from "./ParetoRenderer";
export * from "./PieDonutRenderer";
export * from "./RadarRenderer";
export * from "./renderer-types";
export * from "./ScatterRenderer";
export * from "./TableRenderer";
export * from "./TreemapRenderer";
export * from "./WaterfallRenderer";

/**
 * Mapa centralizado de renderers indexado por VisualType.
 * Única fuente de verdad de renderizado dinámico para la cuadrícula y dashboards.
 */
export const VISUAL_RENDERERS: Record<
  Exclude<VisualType, "slicer">,
  ComponentType<VisualRendererProps>
> = {
  // Barras y Columnas
  column: BarColumnRenderer,
  stackedColumn: BarColumnRenderer,
  percentColumn: BarColumnRenderer,
  bar: BarColumnRenderer,
  stackedBar: BarColumnRenderer,
  percentBar: BarColumnRenderer,
  waterfall: WaterfallRenderer,
  pareto: ParetoRenderer,

  // Líneas y Áreas
  line: LineAreaRenderer,
  area: LineAreaRenderer,
  stackedArea: LineAreaRenderer,
  combo: ComboRenderer,

  // Circulares
  pie: PieDonutRenderer,
  donut: PieDonutRenderer,

  // Tarjetas y KPIs
  card: CardRenderer,
  kpiTrend: KpiTrendRenderer,
  multiCard: MultiCardRenderer,
  gauge: GaugeRenderer,

  // Tablas y Matrices
  table: TableRenderer,
  matrix: MatrixRenderer,

  // Avanzados
  scatter: ScatterRenderer,
  heatmap: HeatmapRenderer,
  radar: RadarRenderer,
  funnel: FunnelRenderer,
  treemap: TreemapRenderer,
};
