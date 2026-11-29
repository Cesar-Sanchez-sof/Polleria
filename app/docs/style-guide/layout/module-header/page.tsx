"use client";

import { useState } from "react";
import { ArrowDownToLine, Package } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Choice, CodeBlock, DocPage, Panel, PropsTable, Section, TextField, Toggle, type PropDoc, UsedByViews } from "@/components/style-guide/doc-kit";

const PROPS: readonly PropDoc[] = [
  { name: "title", type: "string", description: "Título principal del módulo; se presenta como encabezado H1." },
  { name: "subtitle", type: "string", description: "Descripción breve debajo del título." },
  { name: "icon", type: "LucideIcon", description: "Icono de Lucide que identifica el módulo." },
  { name: "iconClassName", type: "string", default: '"bg-red-100 text-red-700"', description: "Clases Tailwind para el fondo y el color del contenedor del icono." },
  { name: "className", type: "string", description: "Clases adicionales para adaptar el contenedor en contextos específicos." },
  { name: "children", type: "ReactNode", description: "Acciones opcionales alineadas a la derecha, como botones o filtros." },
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

  const code = `<ModuleHeader
  title="${title}"
  subtitle="${subtitle}"
  icon={Package}${iconStyle === "Rojo" ? "" : `\n  iconClassName="${ICON_STYLES[iconStyle]}"`}
>
  ${showAction ? '<Button size="sm">Nueva compra</Button>' : "{/* Acciones opcionales */}"}
</ModuleHeader>`;

  return (
    <Section title="Cabecera de módulo" description="Cabecera compartida y fija que da identidad a una pantalla. Incluye título, subtítulo, icono y un espacio opcional para las acciones de la vista.">
      <Panel title="Vista previa">
        <div className="h-28 overflow-hidden rounded-xl border border-border bg-background">
          <ModuleHeader
            title={title}
            subtitle={subtitle}
            icon={Package}
            iconClassName={ICON_STYLES[iconStyle]}
          >
            {showAction ? <Button size="sm" className="h-8 rounded-lg text-xs"><ArrowDownToLine className="mr-1.5 h-3.5 w-3.5" />Nueva compra</Button> : undefined}
          </ModuleHeader>
        </div>
        <p className="mt-2 text-xs text-muted-foreground">La cabecera queda fija arriba al desplazarse por la página.</p>
      </Panel>
      <Panel title="Parámetros">
        <div className="flex flex-wrap gap-x-6 gap-y-3">
          <TextField label="title" value={title} onChange={setTitle} width="w-56" />
          <TextField label="subtitle" value={subtitle} onChange={setSubtitle} width="w-64" />
          <Choice label="iconClassName" value={iconStyle} options={Object.keys(ICON_STYLES) as (keyof typeof ICON_STYLES)[]} onChange={setIconStyle} />
          <Toggle label="children (acción derecha)" checked={showAction} onChange={setShowAction} />
        </div>
      </Panel>
      <CodeBlock code={code} />
      <PropsTable docs={PROPS} />
      <Panel title="Importación">
        <code className="text-xs text-foreground">import &#123; ModuleHeader &#125; from &quot;@/components/shared/ModuleHeader&quot;;</code>
        <p className="mt-2 text-xs text-muted-foreground">Usa un icono de Lucide y coloca en children las acciones propias de esa pantalla. <code>RestaurantHeader</code> es un alias heredado; para pantallas nuevas, importa <code>ModuleHeader</code>.</p>
      </Panel>
    </Section>
  );
}

export default function ModuleHeaderPage() {
  return (
    <DocPage title="ModuleHeader" category="Estructura" description="Cabecera compartida para las pantallas del ERP. Mantiene una jerarquía visual consistente y permite añadir acciones específicas de cada módulo.">
      <ModuleHeaderDemo />
      <UsedByViews component="module-header" />
    </DocPage>
  );
}
