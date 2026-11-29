"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Layers,
  LayoutDashboard,
  Link2,
  ArrowLeft,
  Settings,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { ModuleHeader } from "@/components/shared/ModuleHeader";

export function ConfigNavHeader() {
  const pathname = usePathname();

  const tabs = [
    {
      label: "Secciones",
      href: "/dashboards/config/secciones",
      icon: Layers,
    },
    {
      label: "Tableros",
      href: "/dashboards/config/tableros",
      icon: LayoutDashboard,
    },
    {
      label: "Compartir Enlaces",
      href: "/dashboards/config/enlaces",
      icon: Link2,
    },
  ];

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

      {/* Navegación entre las pantallas de configuración */}
      <div className="shrink-0 border-b border-border bg-card/60 px-6 pt-2">
        <div className="flex items-center gap-1">
        {tabs.map((tab) => {
          const isActive = pathname.startsWith(tab.href);
          const Icon = tab.icon;
          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={`flex items-center gap-2 px-3.5 py-2 text-xs font-medium border-b-2 transition-all select-none ${
                isActive
                  ? "border-primary text-primary font-semibold"
                  : "border-transparent text-muted-foreground hover:text-foreground hover:border-border"
              }`}
            >
              <Icon className="size-3.5" />
              <span>{tab.label}</span>
            </Link>
          );
        })}
        </div>
      </div>
    </>
  );
}
