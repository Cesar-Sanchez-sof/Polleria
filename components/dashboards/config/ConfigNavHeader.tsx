"use client";

import Link from "next/link";
import { LayoutDashboard, ArrowLeft, Settings } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ModuleHeader } from "@/components/shared/ModuleHeader";

export function ConfigNavHeader() {
  return (
    <>
      <ModuleHeader
        title="Configuración de Tableros"
        subtitle="Administración centralizada de vistas, permisos y enlaces"
        icon={Settings}
        iconClassName="bg-blue-100 text-blue-700"
      >
        <div className="flex items-center gap-1.5">
          <Link href="/dashboards" aria-label="Volver a la vista de tableros">
            <Button variant="ghost" size="icon-xs" className="size-8 rounded-md hover:bg-muted" title="Volver a la vista de tableros">
              <ArrowLeft className="size-4" />
            </Button>
          </Link>
          <Link href="/dashboards">
            <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5">
              <LayoutDashboard className="size-3.5" />
              <span>Ver Tableros</span>
            </Button>
          </Link>
        </div>
      </ModuleHeader>

    </>
  );
}
