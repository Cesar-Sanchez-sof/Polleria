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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const CHANGELOG = [
  {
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
        subtitle="Historial de mejoras y cambios recientes del sistema"
        icon={History}
        iconClassName="bg-violet-100 text-violet-700"
      />
      <main className="mx-auto w-full max-w-5xl space-y-8 p-4 sm:p-6">
        <p className="text-sm text-muted-foreground">
          Novedades organizadas por fecha para que puedas revisar cómo evoluciona
          Pollería ERP.
        </p>

        {CHANGELOG.map((release) => (
          <section key={release.date} aria-labelledby={`release-${release.date}`}>
            <div className="mb-4 flex items-center gap-3">
              <h2
                id={`release-${release.date}`}
                className="text-lg font-bold text-foreground"
              >
                {release.date}
              </h2>
              <Badge variant="outline">
                {release.changes.length} novedades
              </Badge>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {release.changes.map((change) => {
                const Icon = change.icon;
                return (
                  <Card key={change.title}>
                    <CardHeader className="flex flex-row items-start gap-3 space-y-0 pb-2">
                      <span className="mt-0.5 inline-flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                        <Icon aria-hidden="true" className="size-4" />
                      </span>
                      <div className="min-w-0 space-y-1">
                        <CardTitle className="text-sm">
                          {change.title}
                        </CardTitle>
                        <Badge variant="secondary" className="text-[10px]">
                          {change.category}
                        </Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="pl-[3.75rem] text-sm leading-relaxed text-muted-foreground">
                      {change.description}
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </section>
        ))}
      </main>
    </>
  );
}
