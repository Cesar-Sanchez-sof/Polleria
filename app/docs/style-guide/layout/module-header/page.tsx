"use client";

import { ArrowDownToLine, Package } from "lucide-react";
import { useState } from "react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import {
  Choice,
  CodeBlock,
  DocPage,
  Panel,
  type PropDoc,
  PropsTable,
  Section,
  TextField,
  Toggle,
  UsedByViews,
} from "@/components/style-guide/doc-kit";
import { Button } from "@/components/ui/button";

const PROPS: readonly PropDoc[] = [
  {
    name: "title",
    type: "string",
    description: "Título principal del módulo; se presenta como encabezado H1.",
  },
  { name: "subtitle", type: "string", description: "Descripción breve debajo del título." },
  { name: "icon", type: "LucideIcon", description: "Icono de Lucide que identifica el módulo." },
  {
    name: "iconClassName",
    type: "string",
    default: '"bg-red-100 text-red-700"',
    description: "Clases Tailwind para el fondo y el color del contenedor del icono.",
  },
  {
    name: "className",
    type: "string",
    description: "Clases adicionales para adaptar el contenedor en contextos específicos.",
  },
  {
    name: "fixed",
    type: "boolean",
    default: "true",
    description:
      "Mantiene la cabecera fija sobre la vista; desactívalo en vistas previas o layouts que ya mantienen visible su cabecera.",
  },
  {
    name: "enableRealTime",
    type: "boolean",
    default: "false",
    description: "Muestra el reloj local actualizado automáticamente antes del filtro.",
  },
  {
    name: "enableFilter",
    type: "boolean",
    default: "false",
    description: "Muestra el botón estándar para abrir o cerrar los filtros de la vista.",
  },
  {
    name: "filterOpen",
    type: "boolean",
    default: "false",
    description: "Estado visible del panel de filtros; se usa con enableFilter.",
  },
  {
    name: "onFilterToggle",
    type: "() => void",
    description: "Callback que abre o cierra los filtros al pulsar el botón estándar.",
  },
  {
    name: "enableRefresh",
    type: "boolean",
    default: "false",
    description: "Muestra el botón estándar para volver a cargar los datos.",
  },
  {
    name: "refreshing",
    type: "boolean",
    default: "false",
    description: "Desactiva el botón y anima el icono mientras se actualizan los datos.",
  },
  {
    name: "refreshDisabled",
    type: "boolean",
    default: "false",
    description: "Desactiva el botón cuando la vista no permite actualizar en ese momento.",
  },
  {
    name: "onRefresh",
    type: "() => void | Promise<void>",
    description: "Callback que ejecuta la actualización de datos.",
  },
  {
    name: "enableAddNew",
    type: "boolean",
    default: "false",
    description: "Muestra el botón estándar para crear un registro nuevo.",
  },
  {
    name: "addNewLabel",
    type: "string",
    default: '"Nuevo"',
    description: "Texto del botón de creación.",
  },
  {
    name: "addingNew",
    type: "boolean",
    default: "false",
    description: "Muestra el estado de creación y desactiva el botón.",
  },
  {
    name: "addNewDisabled",
    type: "boolean",
    default: "false",
    description: "Desactiva el botón si la vista no permite crear en ese momento.",
  },
  {
    name: "onAddNew",
    type: "() => void | Promise<void>",
    description: "Callback que abre el formulario de creación.",
  },
  {
    name: "primaryButton",
    type: "ReactNode",
    description: "Acción principal de la vista, situada en una ranura propia junto al filtro.",
  },
  {
    name: "children",
    type: "ReactNode",
    description: "Acciones secundarias, pestañas u otros controles adicionales.",
  },
];

const ICON_STYLES = {
  Rojo: "bg-red-100 text-red-700",
  Azul: "bg-blue-100 text-blue-700",
  Verde: "bg-emerald-100 text-emerald-700",
  Neutro: "bg-slate-100 text-slate-700",
} as const;

function ModuleHeaderDemo() {
  const [title, setTitle] = useState("Compras e inventario");
  const [subtitle, setSubtitle] = useState("Proveedores, órdenes y existencias");
  const [iconStyle, setIconStyle] = useState<keyof typeof ICON_STYLES>("Azul");
  const [showAction, setShowAction] = useState(true);
  const [showRealTime, setShowRealTime] = useState(true);
  const [showFilter, setShowFilter] = useState(true);
  const [filterOpen, setFilterOpen] = useState(false);
  const [showRefresh, setShowRefresh] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [showAddNew, setShowAddNew] = useState(true);
  const [addingNew, setAddingNew] = useState(false);
  const refreshDemo = () => {
    setRefreshing(true);
    window.setTimeout(() => setRefreshing(false), 700);
  };
  const addNewDemo = () => {
    setAddingNew(true);
    window.setTimeout(() => setAddingNew(false), 700);
  };

  const code = `<ModuleHeader
  title="${title}"
  subtitle="${subtitle}"
  icon={Package}${iconStyle === "Rojo" ? "" : `\n  iconClassName="${ICON_STYLES[iconStyle]}"`}${showRealTime ? "\n  enableRealTime" : ""}
  enableFilter
  filterOpen={filtersOpen}
  onFilterToggle={() => setFiltersOpen((open) => !open)}
  enableRefresh
  refreshing={refreshing}
  onRefresh={reloadData}
  enableAddNew
  addNewLabel="Nueva compra"
  onAddNew={handleCreatePurchase}
  primaryButton={${showAction ? '<Button size="sm">Exportar CSV</Button>' : "undefined"}}
>
  {children}
</ModuleHeader>`;

  return (
    <Section
      title="Cabecera de módulo"
      description="Cabecera compartida y fija que da identidad a una pantalla. Incluye título, subtítulo, icono y un espacio opcional para las acciones de la vista."
    >
      <Panel title="Vista previa">
        <div className="h-28 overflow-hidden rounded-xl border border-border bg-background">
          <ModuleHeader
            title={title}
            subtitle={subtitle}
            icon={Package}
            iconClassName={ICON_STYLES[iconStyle]}
            fixed={false}
            enableRealTime={showRealTime}
            enableFilter={showFilter}
            filterOpen={filterOpen}
            onFilterToggle={() => setFilterOpen((open) => !open)}
            enableRefresh={showRefresh}
            refreshing={refreshing}
            onRefresh={refreshDemo}
            enableAddNew={showAddNew}
            addNewLabel="Nueva compra"
            addingNew={addingNew}
            onAddNew={addNewDemo}
            primaryButton={
              showAction ? (
                <Button size="sm" className="h-8 rounded-lg text-xs">
                  <ArrowDownToLine className="mr-1.5 h-3.5 w-3.5" />
                  Exportar CSV
                </Button>
              ) : undefined
            }
          >
            <span className="text-xs text-muted-foreground">Acciones secundarias</span>
          </ModuleHeader>
        </div>
        <p className="mt-2 text-xs text-muted-foreground">
          La cabecera queda fija arriba al desplazarse por la página.
        </p>
      </Panel>
      <Panel title="Parámetros">
        <div className="flex flex-wrap gap-x-6 gap-y-3">
          <TextField label="title" value={title} onChange={setTitle} width="w-56" />
          <TextField label="subtitle" value={subtitle} onChange={setSubtitle} width="w-64" />
          <Choice
            label="iconClassName"
            value={iconStyle}
            options={Object.keys(ICON_STYLES) as (keyof typeof ICON_STYLES)[]}
            onChange={setIconStyle}
          />
          <Toggle label="enableRealTime" checked={showRealTime} onChange={setShowRealTime} />
          <Toggle label="enableFilter" checked={showFilter} onChange={setShowFilter} />
          <Toggle label="enableRefresh" checked={showRefresh} onChange={setShowRefresh} />
          <Toggle label="enableAddNew" checked={showAddNew} onChange={setShowAddNew} />
          <Toggle label="primaryButton" checked={showAction} onChange={setShowAction} />
        </div>
      </Panel>
      <CodeBlock code={code} />
      <PropsTable docs={PROPS} />
      <Panel title="Importación">
        <code className="text-xs text-foreground">
          import &#123; ModuleHeader &#125; from &quot;@/components/shared/ModuleHeader&quot;;
        </code>
        <p className="mt-2 text-xs text-muted-foreground">
          Usa un icono de Lucide. Activa <code>enableRealTime</code> para mostrar la hora a la
          izquierda del filtro. Activa <code>enableFilter</code>, <code>enableRefresh</code> o{" "}
          <code>enableAddNew</code> para mostrar los controles estándar; coloca acciones especiales
          en <code>primaryButton</code> y acciones secundarias en <code>children</code>.{" "}
          <code>RestaurantHeader</code> es un alias heredado; para pantallas nuevas, importa{" "}
          <code>ModuleHeader</code>.
        </p>
      </Panel>
    </Section>
  );
}

export default function ModuleHeaderPage() {
  return (
    <DocPage
      title="ModuleHeader"
      category="Estructura"
      description="Cabecera compartida para las pantallas del ERP. Mantiene una jerarquía visual consistente y permite añadir acciones específicas de cada módulo."
    >
      <ModuleHeaderDemo />
      <UsedByViews component="module-header" />
    </DocPage>
  );
}
