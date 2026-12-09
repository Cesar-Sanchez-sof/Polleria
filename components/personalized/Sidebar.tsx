"use client";
import {
  BarChart3,
  BookOpen,
  Briefcase,
  Calculator,
  CalendarClock,
  ChefHat,
  ChevronDown,
  Clock,
  Component,
  FileText,
  HeartHandshake,
  LayoutDashboard,
  LogOut,
  type LucideIcon,
  Menu,
  Settings,
  Settings2,
  ShieldCheck,
  ShoppingCart,
  Terminal,
  Ticket,
  User,
  Users,
  UtensilsCrossed,
  Wallet,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import { usePermissions } from "@/components/personalized/PermissionsProvider";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { linkPermission, SECTIONS } from "@/lib/auth/route-permissions";

/** Enlace del menú: no se muestra si el usuario no tiene el permiso "ver" de esa pantalla. */
function NavLink({ href, ...props }: React.ComponentProps<typeof Link>) {
  const { can } = usePermissions();
  const permission = typeof href === "string" ? linkPermission(href) : null;
  if (permission && !can(permission)) return null;
  return <Link href={href} {...props} />;
}

interface NavItem {
  /** Subgrupo dentro del grupo; los ítems sin subgrupo se muestran sueltos. */
  group?: string;
  label: string;
  href: string;
  path: string;
}

interface NavSection {
  key: string;
  label: string;
  icon: LucideIcon;
  /** Clave en SECTIONS: permisos cuya presencia hace visible el grupo. */
  permissions?: string;
  items: NavItem[];
}

const SUBGROUP_ICONS: Record<string, LucideIcon> = {
  Configuración: Settings2,
  Salón: UtensilsCrossed,
  Cocina: ChefHat,
  Caja: Wallet,
  Registros: FileText,
  Reportes: BarChart3,
  Personal: Users,
  Jornada: Clock,
  Remuneraciones: HeartHandshake,
};

const NAV_SECTIONS: NavSection[] = [
  {
    key: "tableros",
    label: "TABLEROS BI",
    icon: LayoutDashboard,
    permissions: "tableros",
    items: [
      { label: "Mis tableros", href: "/dashboards", path: "dashboards" },
      {
        group: "Configuración",
        label: "Secciones",
        href: "/dashboards/config/secciones",
        path: "dashboards-secciones",
      },
      {
        group: "Configuración",
        label: "Tableros",
        href: "/dashboards/config/tableros",
        path: "dashboards-config",
      },
      {
        group: "Configuración",
        label: "Compartir enlaces",
        href: "/dashboards/config/enlaces",
        path: "dashboards-enlaces",
      },
    ],
  },
  {
    key: "ventas",
    label: "VENTAS",
    icon: Ticket,
    permissions: "restaurant",
    items: [
      {
        group: "Salón",
        label: "Salón de mesas",
        href: "/sales?tab=tables",
        path: "ordenes-de-venta",
      },
      {
        group: "Salón",
        label: "Despacho de Bebidas",
        href: "/sales?tab=drinks",
        path: "despacho-bebidas",
      },
      { group: "Salón", label: "Pedidos Listos", href: "/sales?tab=kitchen", path: "kitchen" },
      {
        group: "Salón",
        label: "Pedidos no cobrados",
        href: "/sales?tab=payments",
        path: "cobros-pendientes",
      },
      {
        group: "Cocina",
        label: "Flujo de Cocina (KDS)",
        href: "/sales/kitchen/kds",
        path: "cocina-kds",
      },
      {
        group: "Cocina",
        label: "Productos en carta",
        href: "/sales/kitchen/products",
        path: "productos-carta",
      },
      { group: "Caja", label: "Ventanilla", href: "/sales?tab=cashier", path: "caja-ventanilla" },
      { group: "Caja", label: "Clientes", href: "/sales?tab=customers", path: "clientes" },
      {
        group: "Caja",
        label: "Boletas y facturas",
        href: "/sales?tab=invoices",
        path: "facturas-de-venta",
      },
    ],
  },
  {
    key: "compras",
    label: "COMPRAS E INVENTARIO",
    icon: ShoppingCart,
    permissions: "purchases",
    items: [
      { label: "Dashboard", href: "/purchases/dashboard", path: "dashboard-compras" },
      { label: "Compras", href: "/purchases/list", path: "list" },
      { label: "Inventario", href: "/purchases/inventory", path: "inventory" },
      { label: "Kardex", href: "/purchases/kardex", path: "kardex" },
      { label: "Transformación", href: "/purchases/transformation", path: "transformation" },
      { label: "Proveedores", href: "/purchases/suppliers", path: "suppliers" },
    ],
  },
  {
    key: "contabilidad",
    label: "CONTABILIDAD",
    icon: Calculator,
    permissions: "accounting",
    items: [
      {
        group: "Registros",
        label: "Asientos Contables",
        href: "/accounting/entries",
        path: "asientos-contables",
      },
      {
        group: "Registros",
        label: "Cuentas por Pagar",
        href: "/accounting/payables",
        path: "cuentas-por-pagar",
      },
      {
        group: "Registros",
        label: "Cuentas Contables",
        href: "/accounting/accounts",
        path: "cuentas-contables",
      },
      {
        group: "Registros",
        label: "Periodos Contables",
        href: "/accounting/periods",
        path: "periodos-contables",
      },
      {
        group: "Reportes",
        label: "Balance de Comprobación",
        href: "/accounting/reports/trial-balance",
        path: "balance-de-comprobacion",
      },
      {
        group: "Reportes",
        label: "Balance General",
        href: "/accounting/reports/balance",
        path: "balance-general",
      },
      {
        group: "Reportes",
        label: "Dashboard Contable",
        href: "/accounting/reports/dashboard",
        path: "dashboard-contable",
      },
      {
        group: "Reportes",
        label: "Estado de Resultados",
        href: "/accounting/reports/income-statement",
        path: "estado-de-resultados",
      },
      {
        group: "Reportes",
        label: "Flujo de Efectivo",
        href: "/accounting/reports/cash-flow",
        path: "flujo-de-efectivo",
      },
      {
        group: "Reportes",
        label: "Libro Mayor",
        href: "/accounting/reports/ledger",
        path: "libro-mayor",
      },
      {
        group: "Reportes",
        label: "Libros SUNAT (PLE)",
        href: "/accounting/reports/ple",
        path: "libros-sunat-ple",
      },
      {
        group: "Reportes",
        label: "Resumen Ejecutivo",
        href: "/accounting/reports/executive-summary",
        path: "resumen-ejecutivo",
      },
      {
        group: "Reportes",
        label: "SIRE · Comprobantes de compras",
        href: "/accounting/reports/sire-compras",
        path: "sire-comprobantes-compras",
      },
    ],
  },
  {
    key: "rrhh",
    label: "RECURSOS HUMANOS",
    icon: Briefcase,
    permissions: "hr",
    items: [
      {
        group: "Personal",
        label: "Directorio de Personal",
        href: "/hr/directory",
        path: "directorio-personal",
      },
      { group: "Personal", label: "Empleados", href: "/hr/employees", path: "empleados" },
      { group: "Personal", label: "Contratos", href: "/hr/contracts", path: "contratos" },
      { group: "Jornada", label: "Horarios Laborales", href: "/hr/schedules", path: "horarios" },
      { group: "Jornada", label: "Asistencia", href: "/hr/attendance", path: "asistencia" },
      { group: "Jornada", label: "Vacaciones y Permisos", href: "/hr/leaves", path: "vacaciones" },
      {
        group: "Remuneraciones",
        label: "Planilla de Sueldos",
        href: "/hr/payroll",
        path: "planilla",
      },
      {
        group: "Remuneraciones",
        label: "Seguros y Adelantos",
        href: "/hr/benefits",
        path: "beneficios",
      },
    ],
  },
  {
    key: "seguridad",
    label: "SEGURIDAD",
    icon: ShieldCheck,
    permissions: "security",
    items: [
      { label: "Usuarios", href: "/security/users", path: "users" },
      { label: "Roles y Permisos", href: "/security/roles", path: "roles" },
      { label: "Auditoría", href: "/security/audit", path: "auditoria" },
    ],
  },
  {
    key: "configuracion",
    label: "CONFIGURACIÓN",
    icon: Settings,
    permissions: "settings",
    items: [
      {
        label: "Comprobantes e Impresión",
        href: "/settings/printers",
        path: "impresoras-comanderas",
      },
      { label: "Datos de la empresa", href: "/settings/business", path: "datos-empresa" },
      { label: "Desarrollador", href: "/settings/developer", path: "desarrollador" },
      { label: "Guía Contable", href: "/settings/accounting-guide", path: "guide-contable" },
      { label: "Mesas", href: "/settings/tables", path: "gestion-mesas" },
      { label: "Personalización", href: "/settings/personalization", path: "personalizacion" },
      { label: "Salones y Áreas", href: "/settings/areas", path: "salones-areas" },
    ],
  },
  {
    key: "documentacion",
    label: "DOCUMENTACIÓN",
    icon: BookOpen,
    permissions: "documentation",
    items: [
      { label: "Changelog", href: "/docs/changelog", path: "changelog" },
      { label: "Arquitectura", href: "/docs/architecture", path: "architecture" },
      { label: "Diagrama BD", href: "/docs/db-diagram", path: "db-diagram" },
      { label: "Casos de uso", href: "/docs/use-cases", path: "use-cases" },
      { label: "Endpoints", href: "/docs/swagger", path: "endpoints" },
      { label: "Guía de Estilos", href: "/docs/style-guide", path: "style-guide" },
      { label: "Manual de Usuario", href: "/docs/user-manual", path: "user-manual" },
      { label: "Manual de Despliegue", href: "/docs/deployment", path: "deployment" },
    ],
  },
  {
    key: "agentEvaluations",
    label: "EVALUACIÓN DE AGENTES",
    icon: Terminal,
    permissions: "agentEvaluations",
    items: [{ label: "Consola de pruebas", href: "/agents/evaluation", path: "agent-evaluation" }],
  },
];

/** Agrupa los ítems por subgrupo conservando el orden de aparición. */
function groupItems(items: NavItem[]): Array<{ group?: string; items: NavItem[] }> {
  const out: Array<{ group?: string; items: NavItem[] }> = [];
  for (const item of items) {
    const last = out.at(-1);
    if (last && last.group === item.group) last.items.push(item);
    else out.push({ group: item.group, items: [item] });
  }
  return out;
}

type SearchParamsReader = Pick<URLSearchParams, "get">;

function hasMatchingQuery(
  hrefQuery: string,
  hrefPath: string,
  searchParams: SearchParamsReader,
): boolean {
  const wanted = new URLSearchParams(hrefQuery);
  for (const [key, value] of wanted.entries()) {
    const current = searchParams.get(key);
    if (key === "tab" && value === "tables" && hrefPath === "/sales") {
      if (current && current !== "tables") return false;
    } else if (current !== value) {
      return false;
    }
  }
  return true;
}

function isNavItemActive(
  href: string,
  pathname: string | null,
  searchParams: SearchParamsReader,
): boolean {
  if (!pathname || href === "#") return false;
  const [hrefPath, hrefQuery = ""] = href.split("?");
  const cleanHref = hrefPath || "/";
  if (cleanHref === "/") return pathname === "/";

  const exactOnly = Boolean(hrefQuery) || cleanHref === "/sales" || cleanHref === "/dashboards";
  const pathMatches =
    pathname === cleanHref || (!exactOnly && pathname.startsWith(`${cleanHref}/`));
  if (!pathMatches) return false;
  if (hrefQuery) return hasMatchingQuery(hrefQuery, cleanHref, searchParams);
  if (cleanHref === "/sales") {
    const tab = searchParams.get("tab");
    return !tab || tab === "tables";
  }
  if (cleanHref === "/accounting/entries") return !searchParams.get("journal");
  return true;
}

interface SidebarProps {
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export default function Sidebar({ mobileOpen: controlledOpen, onCloseMobile }: SidebarProps = {}) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { can, canAny, loading } = usePermissions();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);
  const [internalOpen, setInternalOpen] = useState(false);
  const [user, setUser] = useState<{ username: string; role: string } | null>(null);
  const [openSections, setOpenSections] = useState<Record<string, boolean>>({});

  const toggleSection = (key: string) => {
    setOpenSections((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const isSectionOpen = (key: string) => !!openSections[key];

  useEffect(() => {
    if (pathname === "/login") return;

    let cancelled = false;
    fetch("/api/auth/me", { cache: "no-store" })
      .then((res) => {
        if (!res.ok) {
          if (!cancelled && pathname !== "/login") {
            window.location.href = "/login";
          }
          return null;
        }
        return res.json();
      })
      .then((data) => {
        if (cancelled) return;
        if (!data) {
          if (pathname !== "/login") {
            window.location.href = "/login";
          }
          return;
        }
        setUser(data);
      })
      .catch(() => {
        if (!cancelled && pathname !== "/login") {
          window.location.href = "/login";
        }
        setUser(null);
      });

    return () => {
      cancelled = true;
    };
  }, [pathname]);

  // Aviso de la marcación automática hecha al iniciar sesión.
  useEffect(() => {
    try {
      const raw = sessionStorage.getItem("attendance-login");
      if (!raw) return;
      sessionStorage.removeItem("attendance-login");
      const a = JSON.parse(raw) as { status: string; message: string };
      if (a.status === "marked")
        toast.success(a.message, { description: "Asistencia registrada al iniciar sesión" });
      else toast.info(a.message);
    } catch {
      /* sin almacenamiento */
    }
  }, []);

  const [exitPrompt, setExitPrompt] = useState<{
    check_in: string;
    expected_end: string | null;
    minutes_to_end: number | null;
  } | null>(null);
  const [loggingOut, setLoggingOut] = useState(false);

  async function logout(markExit: boolean) {
    setLoggingOut(true);
    const res = await fetch("/api/auth/logout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mark_exit: markExit }),
    }).catch(() => null);
    const data = res ? await res.json().catch(() => ({})) : {};
    if (data?.attendance?.message) {
      try {
        sessionStorage.setItem("attendance-logout", data.attendance.message);
      } catch {
        /* sin almacenamiento */
      }
    }
    window.location.href = "/login";
  }

  /** Si el trabajador tiene la entrada marcada sin salida, se le ofrece registrar su salida. */
  async function closeSession() {
    const res = await fetch("/api/me/attendance", { cache: "no-store" }).catch(() => null);
    const data = res?.ok ? await res.json().catch(() => null) : null;
    if (data?.open) {
      setExitPrompt(data.open);
      return;
    }
    await logout(false);
  }
  const isControlled = typeof onCloseMobile === "function";
  const mobileOpen = isControlled ? !!controlledOpen : internalOpen;

  const getLinkClass = (href: string) => {
    const active = isNavItemActive(href, pathname, searchParams);
    if (active) {
      return "flex items-center px-space-md py-1 rounded-lg text-[12px] font-bold transition-all bg-primary/10 text-primary shadow-xs";
    }
    return "flex items-center px-space-md py-1 rounded-lg text-[12px] font-medium transition-all text-on-surface-variant hover:bg-surface-container hover:text-on-surface";
  };

  const handleClose = () => {
    if (isControlled) onCloseMobile?.();
    else setInternalOpen(false);
  };

  const handleOpen = () => {
    if (!isControlled) setInternalOpen(true);
  };

  const handleLinkClick = () => {
    handleClose();
  };

  // Abre el grupo que contiene la página actual para que siempre se vea dónde estás.
  useEffect(() => {
    for (const sec of NAV_SECTIONS) {
      const item = sec.items.find((it) => isNavItemActive(it.href, pathname, searchParams));
      if (!item) continue;
      const keys = [sec.key, ...(item.group ? [`${sec.key}:${item.group}`] : [])];
      setOpenSections((prev) =>
        keys.every((k) => prev[k])
          ? prev
          : { ...prev, ...Object.fromEntries(keys.map((k) => [k, true])) },
      );
      break;
    }
  }, [pathname, searchParams]);

  // La pantalla de login se muestra sin menú lateral.
  if (pathname === "/login") return null;

  return (
    <>
      {!mobileOpen && (
        <button
          type="button"
          onClick={handleOpen}
          className="fixed top-3 left-3 z-40 md:hidden p-2 rounded-xl bg-card/95 border border-border text-foreground shadow-xs hover:bg-muted cursor-pointer"
          aria-label="Abrir menú"
        >
          <Menu className="w-5 h-5" />
        </button>
      )}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs z-40 md:hidden transition-opacity"
          onClick={handleClose}
          aria-hidden="true"
        />
      )}
      <aside
        className={`fixed left-0 top-0 h-screen w-64 bg-surface z-50 flex flex-col justify-between p-space-md shadow-[0_1px_8px_rgba(0,0,0,0.04)] border-r border-surface-container-high transition-transform duration-300 md:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
        }`}
      >
        <div className="flex flex-col gap-space-sm overflow-y-auto">
          {/* Header */}
          <div className="relative flex flex-col items-center justify-center p-space-sm gap-space-xs text-center">
            <button
              type="button"
              onClick={handleClose}
              className="absolute right-0 top-0 p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted md:hidden cursor-pointer"
              aria-label="Cerrar menú lateral"
            >
              <X className="w-5 h-5" />
            </button>
            <div className="w-12 h-12 rounded-2xl bg-red-100 dark:bg-red-950 flex items-center justify-center">
              <Component className="w-7 text-primary-container" />
            </div>
            <NavLink
              className="font-headline text-[16px] font-bold text-on-surface tracking-wider mt-space-xs uppercase"
              href="/"
              target="_top"
              onClick={handleLinkClick}
            >
              ERP Agéntico con IA
            </NavLink>
            <span className="font-label text-[10px] text-on-surface-variant uppercase tracking-wider font-semibold">
              EMPRESA: LOS BETOS
            </span>
          </div>

          <ThemeToggle />

          {/* Autoservicio: todo usuario con sesión ve su horario, marca asistencia y pide vacaciones. */}
          {mounted && user && (
            <Link
              href="/hr/me"
              target="_top"
              onClick={handleLinkClick}
              className={`mx-space-xs ${getLinkClass("/hr/me")} gap-2 py-1.5`}
            >
              <CalendarClock className="h-4 w-4 shrink-0" />
              Mi horario y asistencia
            </Link>
          )}

          {/* Navigation */}
          <nav className="flex flex-col gap-1 px-space-xs">
            {!mounted || loading ? (
              <div className="flex flex-col gap-1.5 px-space-xs py-1" aria-hidden="true">
                <div className="h-8 rounded-lg bg-surface-container-high/40 animate-pulse" />
                <div className="h-8 rounded-lg bg-surface-container-high/40 animate-pulse" />
                <div className="h-8 rounded-lg bg-surface-container-high/40 animate-pulse" />
                <div className="h-8 rounded-lg bg-surface-container-high/40 animate-pulse" />
              </div>
            ) : (
              NAV_SECTIONS.map((section) => {
                if (section.permissions && !canAny(SECTIONS[section.permissions])) return null;
                const Icon = section.icon;
                const open = isSectionOpen(section.key);
                const hasActive = section.items.some((item) =>
                  isNavItemActive(item.href, pathname, searchParams),
                );
                return (
                  <div key={section.key} className="flex flex-col gap-0.5">
                    <button
                      type="button"
                      onClick={() => toggleSection(section.key)}
                      aria-expanded={open}
                      className={`w-full flex items-center gap-space-sm px-space-md py-1.5 text-left rounded-lg transition-colors cursor-pointer group select-none hover:bg-surface-container/60 ${hasActive && !open ? "bg-primary/5" : ""}`}
                    >
                      <Icon
                        className={`block w-4 h-4 shrink-0 transition-colors ${hasActive ? "text-primary" : "text-on-surface-variant group-hover:text-primary"}`}
                      />
                      <span
                        className={`flex-1 font-label text-[11px] leading-4 font-bold tracking-wider transition-colors group-hover:text-primary ${hasActive ? "text-primary" : "text-on-surface"}`}
                      >
                        {section.label}
                      </span>
                      <ChevronDown
                        className={`block w-3.5 h-3.5 shrink-0 text-muted-foreground transition-transform duration-200 ${open ? "rotate-0" : "-rotate-90"}`}
                      />
                    </button>
                    {open && (
                      <div className="flex flex-col ml-[1.15rem] pl-2 gap-0.5 border-l border-surface-container-high">
                        {groupItems(section.items).map(({ group, items }) => {
                          const visible = items.filter((item) => {
                            if (!section.permissions) return true;
                            const permission = linkPermission(item.href);
                            // Denegado por defecto: un enlace sin permiso asignado no se muestra.
                            return permission !== null && can(permission);
                          });
                          if (visible.length === 0) return null;
                          const links = visible.map((item) => (
                            <NavLink
                              key={item.href}
                              className={getLinkClass(item.href)}
                              data-path={item.path}
                              href={item.href}
                              target="_top"
                              onClick={handleLinkClick}
                            >
                              {item.label}
                            </NavLink>
                          ));
                          if (!group) return <React.Fragment key="_">{links}</React.Fragment>;

                          const subKey = `${section.key}:${group}`;
                          const SubIcon = SUBGROUP_ICONS[group];
                          const subOpen = isSectionOpen(subKey);
                          const subActive = visible.some((item) =>
                            isNavItemActive(item.href, pathname, searchParams),
                          );
                          return (
                            <div key={subKey} className="flex flex-col gap-0.5">
                              <button
                                type="button"
                                onClick={() => toggleSection(subKey)}
                                aria-expanded={subOpen}
                                className={`w-full flex items-center gap-space-sm px-space-sm py-1 text-left rounded-lg transition-colors cursor-pointer group select-none hover:bg-surface-container/60 ${subActive && !subOpen ? "bg-primary/5" : ""}`}
                              >
                                {SubIcon && (
                                  <SubIcon
                                    className={`block w-3.5 h-3.5 shrink-0 transition-colors ${subActive ? "text-primary" : "text-on-surface-variant group-hover:text-primary"}`}
                                  />
                                )}
                                <span
                                  className={`flex-1 font-label text-[11px] leading-4 font-bold tracking-wider transition-colors group-hover:text-primary ${subActive ? "text-primary" : "text-on-surface"}`}
                                >
                                  {group.toUpperCase()}
                                </span>
                                <ChevronDown
                                  className={`block w-3 h-3 shrink-0 text-muted-foreground transition-transform duration-200 ${subOpen ? "rotate-0" : "-rotate-90"}`}
                                />
                              </button>
                              {subOpen && (
                                <div className="flex flex-col ml-[0.9rem] pl-2 gap-0.5 border-l border-surface-container-high">
                                  {links}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </nav>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-space-sm py-space-xs bg-surface-container-low rounded-xl border border-surface-container-high mt-space-xs">
          <div className="flex items-center gap-space-sm">
            <div className="w-8 h-8 rounded-full bg-primary-container flex items-center justify-center">
              <User className="w-4.5 h-4.5 text-white" />
            </div>
            <div className="flex flex-col">
              <span className="font-label text-[11px] font-bold text-on-surface leading-tight">
                {user?.username ?? "Sin sesión"}
              </span>
              <span className="font-label text-[10px] text-on-surface-variant leading-tight">
                {user?.role ?? "Inicia sesión"}
              </span>
            </div>
          </div>
          <button
            className="text-on-surface-variant hover:text-error transition-colors p-1 cursor-pointer"
            type="button"
            title={user ? "Cerrar sesión" : "Iniciar sesión"}
            aria-label={user ? "Cerrar sesión" : "Iniciar sesión"}
            onClick={user ? closeSession : () => (window.location.href = "/login")}
          >
            <LogOut className="w-4.5 h-4.5" />
          </button>
        </div>
      </aside>

      <Dialog
        open={exitPrompt !== null}
        onOpenChange={(o) => !o && !loggingOut && setExitPrompt(null)}
      >
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>¿Registrar tu salida?</DialogTitle>
            <DialogDescription>
              Marcaste tu entrada a las {exitPrompt?.check_in}
              {exitPrompt?.expected_end
                ? ` y tu turno termina a las ${exitPrompt.expected_end}`
                : ""}
              .
              {exitPrompt?.minutes_to_end != null && exitPrompt.minutes_to_end > 30
                ? " Si solo cambias de usuario o sales un momento, cierra la sesión sin marcar la salida."
                : " Si terminaste tu jornada, registra tu salida al cerrar la sesión."}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2">
            <Button variant="outline" disabled={loggingOut} onClick={() => logout(false)}>
              Solo cerrar sesión
            </Button>
            <Button disabled={loggingOut} onClick={() => logout(true)}>
              Marcar salida y cerrar sesión
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
