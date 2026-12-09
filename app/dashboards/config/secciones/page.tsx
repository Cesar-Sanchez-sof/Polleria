import React from "react";
import { SectionsTable } from "@/components/dashboards/config/SectionsTable";
import { getSections } from "@/lib/services/settings/dashboard.service";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Secciones de Tableros | ERP Pollería",
  description: "Organización y reordenamiento de secciones del módulo de tableros",
};

export default async function ConfigSeccionesPage() {
  const sections = await getSections().catch(() => []);

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden">
      <SectionsTable initialSections={sections} />
    </div>
  );
}
