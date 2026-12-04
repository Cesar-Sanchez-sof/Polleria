"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import {
  Share2,
  Star,
  LayoutDashboard,
  Settings,
  Check,
  Copy,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";

export function DashboardHeader() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const currentDashboardId = searchParams.get("id");

  const isConfigRoute = pathname.startsWith("/dashboards/config");
  const isDashboardsActive = !isConfigRoute;
  const configSubtitle = pathname.endsWith("/secciones")
    ? "Organiza las secciones de tus tableros"
    : pathname.endsWith("/enlaces")
      ? "Administra los enlaces compartidos"
      : pathname.endsWith("/tableros")
        ? "Gestiona tableros, permisos y accesos"
        : "Administración de tableros, secciones y enlaces";

  const [isFavorite, setIsFavorite] = useState(false);
  const [shareDialogOpen, setShareDialogOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  const toggleFavorite = () => {
    setIsFavorite((prev) => {
      const next = !prev;
      if (next) {
        toast.success("Tablero agregado a tus favoritos");
      } else {
        toast.info("Tablero removido de tus favoritos");
      }
      return next;
    });
  };

  const handleCopyLink = () => {
    if (typeof window !== "undefined") {
      const shareUrl = window.location.href;
      navigator.clipboard.writeText(shareUrl).then(() => {
        setCopied(true);
        toast.success("Enlace copiado al portapapeles");
        setTimeout(() => setCopied(false), 2000);
      });
    }
  };

  return (
    <>
      <ModuleHeader
        title={isConfigRoute ? "Configuración de Tableros" : "Tableros"}
        subtitle={isConfigRoute ? configSubtitle : "Paneles, indicadores y métricas del ERP"}
        icon={isConfigRoute ? Settings : LayoutDashboard}
        iconClassName="bg-blue-100 text-blue-700"
        fixed={false}
      >
        {/* Lado Izquierdo: Pestañas de Navegación estilo Odoo */}
        <div className="flex items-center gap-1 sm:gap-2">
          {/* Pestaña Única: Tableros (Izquierda) */}
          <Link
            href="/dashboards"
            className={`flex items-center gap-2 px-3 py-1.5 text-xs sm:text-sm font-medium rounded-md transition-colors ${
              isDashboardsActive
                ? "bg-primary/10 text-primary font-semibold"
                : "text-muted-foreground hover:text-foreground hover:bg-muted/70"
            }`}
          >
            <LayoutDashboard className="size-4" />
            <span className="tracking-tight">Tableros</span>
          </Link>

        </div>

        {/* Lado Derecho: Acciones (Compartir y Favorito) solo en la vista de tableros */}
        {!isConfigRoute && (
          <div className="flex items-center gap-2">
            {/* Botón de Compartir */}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShareDialogOpen(true)}
              className="h-8 gap-1.5 text-xs font-medium cursor-pointer"
            >
              <Share2 className="size-3.5 text-muted-foreground" />
              <span className="hidden sm:inline">Compartir</span>
            </Button>

            {/* Botón de Favorito */}
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={toggleFavorite}
              aria-label="Marcar como favorito"
              className="size-8 cursor-pointer hover:bg-muted"
              title={isFavorite ? "Quitar de favoritos" : "Marcar como favorito"}
            >
              <Star
                className={`size-4 transition-colors ${
                  isFavorite
                    ? "fill-amber-400 text-amber-500"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              />
            </Button>
          </div>
        )}
      </ModuleHeader>

      {/* Diálogo de Compartir */}
      <Dialog open={shareDialogOpen} onOpenChange={setShareDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Share2 className="size-5 text-primary" />
              Compartir Tablero
            </DialogTitle>
            <DialogDescription>
              {currentDashboardId
                ? "Copia el enlace para compartir la vista de este tablero con tu equipo."
                : "Genera un enlace público o comparte el acceso directo a este módulo."}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3 py-2">
            <label className="text-xs font-medium text-muted-foreground">
              Enlace directo al tablero
            </label>
            <div className="flex items-center gap-2">
              <Input
                readOnly
                value={
                  typeof window !== "undefined"
                    ? window.location.href
                    : "https://erp.polleria.local/dashboards"
                }
                className="text-xs font-mono h-9 bg-muted/30"
              />
              <Button
                size="sm"
                variant="secondary"
                onClick={handleCopyLink}
                className="shrink-0 h-9 gap-1.5"
              >
                {copied ? (
                  <>
                    <Check className="size-3.5 text-green-600" />
                    Copiado
                  </>
                ) : (
                  <>
                    <Copy className="size-3.5" />
                    Copiar
                  </>
                )}
              </Button>
            </div>
            <p className="text-[11px] text-muted-foreground">
              Los usuarios con permisos de visualización podrán acceder directamente usando este vínculo.
            </p>
          </div>

          <DialogFooter className="sm:justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShareDialogOpen(false)}
            >
              Cerrar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
