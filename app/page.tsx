import {
  BookOpen,
  Briefcase,
  Calculator,
  Flame,
  LayoutDashboard,
  type LucideIcon,
  Megaphone,
  Settings,
  ShieldCheck,
  ShoppingCart,
  Ticket,
} from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { requireServerSession } from "@/lib/auth/guard";
import { hasPermission, permissionsForUser } from "@/lib/auth/permissions";
import type { UpdateEntry } from "@/lib/branding/defaults";
import { getBranding } from "@/lib/services/settings/branding.service";

// El nombre y los textos se editan desde Configuración → Personalización.
export const dynamic = "force-dynamic";

export async function generateMetadata(): Promise<Metadata> {
  const { content } = await getBranding();
  return {
    title: `${content.home.title} | Inicio`,
    description: "Panel principal del ERP integral para restaurante y pollería.",
  };
}

function formatToday(): string {
  return new Date().toLocaleDateString("es-PE", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/** "2026-11-03" -> "3 nov" (con el año si no es el actual). Al mediodía para que la zona horaria no cambie el día. */
function formatUpdateDate(date: string): string {
  const parsed = new Date(`${date}T12:00:00`);
  if (Number.isNaN(parsed.getTime())) return date;
  const sameYear = parsed.getFullYear() === new Date().getFullYear();
  return parsed.toLocaleDateString("es-PE", {
    day: "numeric",
    month: "short",
    ...(sameYear ? {} : { year: "numeric" }),
  });
}

const HOME_MODULES: Array<{
  label: string;
  icon: LucideIcon;
  routes: Array<{ href: string; permission: string }>;
}> = [
  {
    label: "Tableros",
    icon: LayoutDashboard,
    routes: [{ href: "/dashboards", permission: "tableros.ver" }],
  },
  {
    label: "Ventas",
    icon: Ticket,
    routes: [
      ...[
        "pedidos.ver",
        "bebidas.ver",
        "listos.ver",
        "ventas.ver",
        "caja.ver",
        "clientes.ver",
        "facturas.ver",
      ].map((permission) => ({ href: "/sales", permission })),
      { href: "/sales/kitchen/kds", permission: "cocina.ver" },
      { href: "/sales/kitchen/products", permission: "platos.ver" },
    ],
  },
  {
    label: "Compras e inventario",
    icon: ShoppingCart,
    routes: [
      { href: "/purchases/dashboard", permission: "dashcompras.ver" },
      { href: "/purchases/list", permission: "compras.ver" },
      { href: "/purchases/inventory", permission: "inventario.ver" },
      { href: "/purchases/transformation", permission: "transformacion.ver" },
      { href: "/purchases/suppliers", permission: "proveedores.ver" },
    ],
  },
  {
    label: "Contabilidad",
    icon: Calculator,
    routes: [
      { href: "/accounting/entries", permission: "asientos.ver" },
      { href: "/accounting/payables", permission: "pagar.ver" },
      { href: "/accounting/accounts", permission: "cuentas.ver" },
      { href: "/accounting/periods", permission: "periodos.ver" },
      { href: "/accounting/reports/trial-balance", permission: "comprobacion.ver" },
      { href: "/accounting/reports/balance", permission: "balance.ver" },
      { href: "/accounting/reports/dashboard", permission: "dashboard.ver" },
      { href: "/accounting/reports/income-statement", permission: "resultados.ver" },
      { href: "/accounting/reports/cash-flow", permission: "flujo.ver" },
      { href: "/accounting/reports/ledger", permission: "mayor.ver" },
      { href: "/accounting/reports/ple", permission: "ple.ver" },
      { href: "/accounting/reports/executive-summary", permission: "resumen.ver" },
    ],
  },
  {
    label: "Recursos humanos",
    icon: Briefcase,
    routes: [
      { href: "/hr/employees", permission: "empleados.ver" },
      { href: "/hr/contracts", permission: "contratos.ver" },
      { href: "/hr/schedules", permission: "horarios.ver" },
      { href: "/hr/attendance", permission: "asistencia.ver" },
      { href: "/hr/leaves", permission: "vacaciones.ver" },
      { href: "/hr/benefits", permission: "seguros.ver" },
      { href: "/hr/payroll", permission: "planilla.ver" },
    ],
  },
  {
    label: "Seguridad",
    icon: ShieldCheck,
    routes: [
      { href: "/security/users", permission: "usuarios.ver" },
      { href: "/security/roles", permission: "roles.ver" },
      { href: "/security/audit", permission: "auditoria.ver" },
    ],
  },
  {
    label: "Configuración",
    icon: Settings,
    routes: [
      { href: "/settings/business", permission: "datos.ver" },
      { href: "/settings/printers", permission: "configuracion.ver" },
      { href: "/settings/tables", permission: "mesas.ver" },
      { href: "/settings/areas", permission: "areas.ver" },
      { href: "/settings/accounting-guide", permission: "guia.ver" },
      { href: "/settings/developer", permission: "desarrollador.ver" },
      { href: "/settings/personalization", permission: "personalizacion.ver" },
    ],
  },
  {
    label: "Documentación",
    icon: BookOpen,
    routes: [
      { href: "/docs/user-manual", permission: "manual.ver" },
      { href: "/docs/deployment", permission: "despliegue.ver" },
      { href: "/docs/swagger", permission: "endpoints.ver" },
      { href: "/docs/db-diagram", permission: "diagrama.ver" },
      { href: "/docs/style-guide", permission: "estilos.ver" },
    ],
  },
];

function UpdatesPanel({ title, updates }: Readonly<{ title: string; updates: UpdateEntry[] }>) {
  return (
    <aside
      aria-label={title}
      className="w-full shrink-0 overflow-hidden rounded-2xl border border-white/15 bg-black/40 text-white shadow-2xl backdrop-blur-md lg:w-96"
    >
      <header className="flex items-center gap-2.5 border-b border-white/10 px-5 py-4">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-300/15 text-amber-300">
          <Megaphone className="h-4 w-4" />
        </span>
        <h2 className="font-headline text-sm font-bold uppercase tracking-[0.14em] text-white/90">
          {title}
        </h2>
      </header>
      <ol className="max-h-[46vh] space-y-0 overflow-y-auto px-5 py-4 lg:max-h-[56vh]">
        {updates.map((update, index) => (
          <li
            key={`${update.date}-${update.title}-${index}`}
            className="relative pb-5 pl-5 last:pb-0"
          >
            <span
              className="absolute left-0 top-1.5 h-2 w-2 rounded-full bg-amber-300"
              aria-hidden
            />
            {index < updates.length - 1 ? (
              <span className="absolute bottom-0 left-[3px] top-4 w-px bg-white/15" aria-hidden />
            ) : null}
            <time
              dateTime={update.date}
              className="block text-[11px] font-semibold uppercase tracking-wider text-amber-200/80"
            >
              {formatUpdateDate(update.date)}
            </time>
            <p className="mt-0.5 text-sm font-bold leading-snug text-white">{update.title}</p>
            {update.description ? (
              <p className="mt-1 text-xs leading-relaxed text-white/70">{update.description}</p>
            ) : null}
          </li>
        ))}
      </ol>
    </aside>
  );
}

export default async function HomePage() {
  const session = await requireServerSession();
  const today = formatToday();
  const [{ content, assets }, access] = await Promise.all([
    getBranding(),
    permissionsForUser(session.userId),
  ]);
  const home = content.home;
  const visibleModules = HOME_MODULES.flatMap((module) => {
    const route = module.routes.find(({ permission }) => hasPermission(access, permission));
    return route ? [{ ...module, href: route.href }] : [];
  });

  return (
    <main className="min-h-screen w-full min-w-0 overflow-x-hidden bg-surface text-on-surface">
      <section className="relative min-h-screen overflow-hidden">
        <div
          className="absolute inset-0 bg-cover bg-center"
          style={{ backgroundImage: `url(${assets["home-hero"]})` }}
          aria-hidden
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(105deg, rgba(18,8,6,0.92) 0%, rgba(18,8,6,0.78) 42%, rgba(154,0,1,0.45) 100%)",
          }}
          aria-hidden
        />
        <div
          className="absolute inset-0 opacity-[0.12]"
          style={{
            backgroundImage: "radial-gradient(circle at 20% 20%, #fff 0.6px, transparent 0.7px)",
            backgroundSize: "18px 18px",
          }}
          aria-hidden
        />

        <div className="relative z-10 flex min-h-screen flex-col justify-end gap-8 px-6 py-10 sm:px-10 lg:flex-row lg:items-end lg:justify-between lg:px-14 lg:py-14">
          <div className="max-w-3xl space-y-6 animate-in fade-in slide-in-from-bottom-3 duration-700">
            <p className="inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.22em] text-amber-200/90">
              <Flame className="h-3.5 w-3.5 text-amber-300" />
              {home.eyebrow} · {today}
            </p>

            <h1 className="font-headline text-5xl font-bold leading-[0.95] tracking-tight text-white sm:text-6xl lg:text-7xl">
              {home.title}
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-white/75 sm:text-lg">
              {home.subtitle}
            </p>

            <nav aria-label="Módulos del sistema" className="space-y-2 pt-2">
              <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {visibleModules.map((module) => {
                  const Icon = module.icon;
                  return (
                    <li key={module.label}>
                      <Link
                        href={module.href}
                        className="group flex h-full min-h-16 items-center gap-2.5 rounded-xl border border-white/15 bg-black/30 px-3 py-2.5 text-white backdrop-blur-sm transition hover:border-white/35 hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
                      >
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-white/10 text-amber-200 transition group-hover:bg-amber-300/20">
                          <Icon aria-hidden="true" className="size-4" />
                        </span>
                        <span className="min-w-0 text-sm font-bold leading-tight">
                          {module.label}
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </nav>
          </div>

          {home.updates.length > 0 ? (
            <UpdatesPanel title={home.updatesTitle} updates={home.updates} />
          ) : null}
        </div>
      </section>
    </main>
  );
}
