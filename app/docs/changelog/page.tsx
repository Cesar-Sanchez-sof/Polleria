import {
  Bot,
  Boxes,
  ChartNoAxesCombined,
  ClipboardCheck,
  History,
  PanelsTopLeft,
  UsersRound,
} from "lucide-react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";
import { Badge } from "@/components/ui/badge";

const CHANGELOG = [
  {
    id: "2026-11-29",
    release: "29 nov 2026",
    date: "29 de noviembre de 2026",
    changes: [
      {
        title: "Asistente y modelos de IA",
        description:
          "Se añadieron selectores para los modelos Gemini Flash 3.5–3.8 y GPT OSS 120B de Groq. Las preferencias se guardan desde la configuración de desarrollador. También se muestran sugerencias en las opciones del asistente y el último EX de cada modelo.",
        icon: Bot,
        category: "Asistente",
      },
      {
        title: "Cabeceras de módulos",
        description:
          "Se unificaron las cabeceras de las vistas con ModuleHeader, incluyendo acciones estándar de filtro, actualización y creación. Se añadió un reloj opcional en tiempo real.",
        icon: PanelsTopLeft,
        category: "Interfaz",
      },
      {
        title: "Inventario y Kardex",
        description:
          "Inventario y Kardex ahora tienen accesos independientes en el sidebar y rutas propias. El historial de movimientos cuenta con filtros y paginación.",
        icon: Boxes,
        category: "Compras",
      },
      {
        title: "Informes de pruebas",
        description:
          "Se automatizó la generación de informes PDF para las ejecuciones de pruebas. La prueba de carga registra CPU, memoria y concurrencia; el flujo E2E recorre compra e inventario y una venta desde el salón hasta su asiento contable.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
      {
        title: "Contabilidad, compras y RR. HH.",
        description:
          "Se incorporaron mejoras al dashboard contable y a los reportes financieros, junto con correcciones en proveedores, asientos y módulos de recursos humanos.",
        icon: ChartNoAxesCombined,
        category: "Módulos",
      },
    ],
  },
  {
    id: "2026-11-28",
    release: "28 nov 2026",
    date: "28 de noviembre de 2026",
    changes: [
      {
        title: "Filtros y navegación de tablas",
        description:
          "Se extendieron los filtros reutilizables y la navegación por páginas en las vistas de compras, inventario, contabilidad y recursos humanos.",
        icon: PanelsTopLeft,
        category: "Interfaz",
      },
      {
        title: "Pruebas y mantenimiento",
        description:
          "Se reorganizaron suites de pruebas y se aplicaron correcciones generales en los flujos de caja, ventas, permisos y reportes.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
    ],
  },
  {
    id: "2026-11-26",
    release: "26 nov 2026",
    date: "26 de noviembre de 2026",
    changes: [
      {
        title: "Reportes contables y evaluación Text-to-SQL",
        description:
          "Se añadieron nuevos reportes contables y se generaron resultados de evaluación para los agentes de consulta SQL.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad e IA",
      },
      {
        title: "Gestión de personal",
        description:
          "Se ampliaron las vistas de horarios, asistencia, vacaciones, contratos y beneficios para empleados.",
        icon: UsersRound,
        category: "Recursos humanos",
      },
    ],
  },
];

export default function ChangelogPage() {
  return (
    <>
      <ModuleHeader
        title="Changelog"
        subtitle="Novedades, mejoras y correcciones de Pollería ERP"
        icon={History}
        iconClassName="bg-violet-100 text-violet-700"
      />
      <main className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-8 p-4 sm:p-6 lg:grid-cols-[13rem_minmax(0,1fr)]">
        <aside className="self-start lg:sticky lg:top-24">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            En esta página
          </h2>
          <nav aria-label="Versiones del changelog" className="flex gap-2 overflow-x-auto lg:flex-col lg:overflow-visible">
            {CHANGELOG.map((release) => (
              <a
                key={release.id}
                href={`#release-${release.id}`}
                className="shrink-0 rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                {release.release}
              </a>
            ))}
          </nav>
        </aside>

        <div className="min-w-0 space-y-10">
          <p className="text-sm leading-relaxed text-muted-foreground">
            Historial de cambios publicados en Pollería ERP, ordenados del más reciente al más antiguo.
          </p>

          {CHANGELOG.map((release) => (
            <section
              key={release.id}
              id={`release-${release.id}`}
              aria-labelledby={`title-${release.id}`}
              className="scroll-mt-24 border-b border-border pb-8 last:border-0"
            >
              <div className="mb-5 flex flex-wrap items-center gap-3">
                <h2 id={`title-${release.id}`} className="text-xl font-bold text-foreground">
                  {release.date}
                </h2>
                <Badge variant="outline">{release.changes.length} cambios</Badge>
              </div>

              <ul className="space-y-5 border-l border-border pl-4 sm:pl-6">
                {release.changes.map((change) => {
                  const Icon = change.icon;
                  return (
                    <li key={change.title} className="relative">
                      <span className="absolute -left-[1.55rem] top-0.5 flex size-7 items-center justify-center rounded-full border border-border bg-background text-primary sm:-left-[1.95rem]">
                        <Icon aria-hidden="true" className="size-3.5" />
                      </span>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-semibold text-foreground">
                          {change.title}
                        </h3>
                        <Badge variant="secondary" className="text-[10px]">
                          {change.category}
                        </Badge>
                      </div>
                      <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                        {change.description}
                      </p>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
        </div>
      </main>
    </>
  );
}
