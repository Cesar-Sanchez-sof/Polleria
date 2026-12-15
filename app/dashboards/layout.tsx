import { LayoutDashboard } from "lucide-react";
import React, { Suspense } from "react";
import { DashboardHeader } from "@/components/dashboards/DashboardHeader";
import { ModuleHeader } from "@/components/shared/ModuleHeader";

export const metadata = {
  title: "Tableros | ERP Pollería",
  description: "Módulo de Tableros, Reportes y KPIs interactivos",
};

export default function DashboardsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col h-screen max-h-screen w-full bg-background overflow-hidden">
      {/* Barra de Navegación Superior (Header) */}
      <Suspense
        fallback={
          <ModuleHeader
            title="Tableros"
            subtitle="Cargando paneles…"
            icon={LayoutDashboard}
            iconClassName="bg-blue-100 text-blue-700"
            fixed={false}
          />
        }
      >
        <DashboardHeader />
      </Suspense>

      {/* Contenedor del Módulo (Sidebar + Canvas / Configuración) */}
      <div className="flex flex-1 w-full overflow-hidden relative z-0">{children}</div>
    </div>
  );
}
