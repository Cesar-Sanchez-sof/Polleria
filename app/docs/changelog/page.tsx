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
    id: "2026-week-14",
    release: "Semana 14",
    date: "Semana 14 · 30 de noviembre–6 de diciembre de 2026 (avance al 3 de diciembre)",
    changes: [
      {
        title: "Evaluación de agentes Text-to-SQL",
        description:
          "Se mejoró el flujo de evaluación de agentes y se incorporó el guardado de reportes numerados y evidencia de ejecuciones de integración.",
        icon: ClipboardCheck,
        category: "IA y calidad",
      },
      {
        title: "Evidencias de pruebas",
        description:
          "Se añadieron reportes fechados y desglosados para pruebas smoke, white-box y de carga, con mayor detalle de verificaciones y resultados.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
      {
        title: "Validación de formularios",
        description:
          "Se reforzó la validación de datos y se habilitaron selectores con búsqueda para mejorar el ingreso de información.",
        icon: PanelsTopLeft,
        category: "Interfaz",
      },
      {
        title: "Despliegue y asistente",
        description:
          "Se ajustó el flujo de despliegue y se documentó la colección Zilliz del corpus RAG tras validar los datos de saldo.",
        icon: Bot,
        category: "Plataforma e IA",
      },
    ],
  },
  {
    id: "2026-week-13",
    release: "Semana 13",
    date: "Semana 13 · 23–29 de noviembre de 2026",
    changes: [
      {
        title: "Manuales de usuario y despliegue",
        description:
          "Se incorporó un manual interactivo con contenido según el rol, índice estático y formato corporativo A4 para impresión y PDF. Se documentaron permisos y rutas.",
        icon: PanelsTopLeft,
        category: "Documentación",
      },
      {
        title: "Recursos humanos y seguridad",
        description:
          "Se ampliaron la contratación, el directorio de personal y los beneficios laborales; se ajustaron los cálculos de gratificaciones y CTS por asistencia y se restringió el cambio de roles a administradores.",
        icon: UsersRound,
        category: "RR. HH. y seguridad",
      },
      {
        title: "Contabilidad e informes",
        description:
          "Se incorporaron un dashboard contable y nuevos reportes. También se corrigieron flujos de filtros y se mejoraron vistas de compras, caja e inventario.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad",
      },
      {
        title: "Interfaz y pruebas",
        description:
          "Se unificaron cabeceras y acciones de módulos, se separaron las vistas de Inventario y Kardex y se generaron reportes PDF de pruebas.",
        icon: ClipboardCheck,
        category: "Interfaz y calidad",
      },
    ],
  },
  {
    id: "2026-week-12",
    release: "Semana 12",
    date: "Semana 12 · 16–22 de noviembre de 2026",
    changes: [
      {
        title: "Estabilización y arquitectura de calidad",
        description:
          "Se completó una ronda de estabilización basada en ISO/IEC 25023, se reorganizaron las pruebas por dominio y se añadió la especificación 065.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
      {
        title: "Dashboards y editor",
        description:
          "Se añadieron filtros globales, fechas personalizadas, actualización y pantalla completa; también se mejoraron la vista compartida y las herramientas del editor.",
        icon: ChartNoAxesCombined,
        category: "Dashboards",
      },
      {
        title: "Agentes y pruebas de interpretación",
        description:
          "Se amplió la evaluación de agentes Text-to-SQL y se añadieron pruebas de interpretación y mejoras al desglose de resultados. Se registraron nuevas mediciones para Gemini, GPT y Groq.",
        icon: Bot,
        category: "IA",
      },
      {
        title: "Actualización de Next.js",
        description:
          "Se migró el middleware a la convención proxy del proyecto y se verificó la compilación.",
        icon: PanelsTopLeft,
        category: "Plataforma",
      },
    ],
  },
  {
    id: "2026-week-11",
    release: "Semana 11",
    date: "Semana 11 · 9–15 de noviembre de 2026",
    changes: [
      {
        title: "Evaluación Text-to-SQL",
        description:
          "Se ampliaron y ordenaron los casos de evaluación, se mejoró la comparación de respuestas y se registraron nuevas ejecuciones de Gemini y Groq.",
        icon: Bot,
        category: "IA",
      },
      {
        title: "Pruebas de carga y concurrencia",
        description:
          "Se ejecutó una segunda evaluación de carga y estrés para revisar concurrencia y optimizar el comportamiento del sistema.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
      {
        title: "RR. HH., auditoría y caja",
        description:
          "Se extendieron los beneficios sociales y la liquidación con su asiento contable, y se documentaron casos de uso, auditoría y caja física.",
        icon: UsersRound,
        category: "Módulos",
      },
    ],
  },
  {
    id: "2026-week-10",
    release: "Semana 10",
    date: "Semana 10 · 2–8 de noviembre de 2026",
    changes: [
      {
        title: "Cierre de la arquitectura por dominio",
        description:
          "Se completó la migración de ventas, caja y pagos a servicios de dominio. Prisma quedó aislado de la capa de presentación, con la regla ESLint reforzada y pruebas de arquitectura.",
        icon: Boxes,
        category: "Arquitectura",
      },
      {
        title: "Recursos humanos y cumplimiento",
        description:
          "Se incorporaron contratos laborales, convenio de prácticas y planilla mensual con parámetros editables y asientos contables; avanzaron también los flujos SIRE.",
        icon: UsersRound,
        category: "RR. HH. y contabilidad",
      },
      {
        title: "Dashboards y documentación",
        description:
          "Se desarrolló la arquitectura de dashboards y un diagrama interactivo de alto nivel; se reorganizaron documentación y pruebas.",
        icon: ChartNoAxesCombined,
        category: "Producto",
      },
      {
        title: "Evaluador de agentes SQL",
        description:
          "Se añadieron casos de benchmark y pruebas para los agentes, incluida la comparación entre las respuestas generadas y las ejecuciones SQL.",
        icon: Bot,
        category: "IA y calidad",
      },
    ],
  },
  {
    id: "2026-week-9",
    release: "Semana 9",
    date: "Semana 9 · 26 de octubre–1 de noviembre de 2026",
    changes: [
      {
        title: "Proveedores de IA y voz",
        description:
          "Se separaron los agentes Gemini y Groq en agents-service, se incorporó el selector de modelos del asistente y se añadió dictado por voz con Whisper.",
        icon: Bot,
        category: "IA",
      },
      {
        title: "Inicio de la arquitectura por dominio",
        description:
          "Se establecieron las capas de servicios, el helper centralizado para rutas y las convenciones de errores y validación.",
        icon: Boxes,
        category: "Arquitectura",
      },
      {
        title: "Configuración y ventas",
        description:
          "Se persistieron datos del restaurante y la configuración de Yape, con auditoría y almacenamiento; se agregaron series configurables de comprobantes.",
        icon: PanelsTopLeft,
        category: "Configuración",
      },
      {
        title: "Personal y automatización",
        description:
          "Se inició el CRUD de empleados y se configuró el pipeline de CI para la rama develop, junto con correcciones de autenticación.",
        icon: UsersRound,
        category: "RR. HH. y CI",
      },
    ],
  },
  {
    id: "2026-week-8",
    release: "Semana 8",
    date: "Semana 8 · 19–25 de octubre de 2026",
    changes: [
      {
        title: "Sin commits registrados",
        description:
          "El historial del repositorio no registra commits de producto durante esta semana.",
        icon: History,
        category: "Historial",
      },
    ],
  },
  {
    id: "2026-week-7",
    release: "Semana 7",
    date: "Semana 7 · 12–18 de octubre de 2026",
    changes: [
      {
        title: "Facturación electrónica y libros SUNAT",
        description:
          "Se avanzó en facturación electrónica UBL 2.1 y en la generación de libros PLE, junto con mejoras en sus rutas, validaciones y documentación.",
        icon: ClipboardCheck,
        category: "SUNAT",
      },
      {
        title: "Contabilidad y reportes financieros",
        description:
          "Se incorporaron el balance de comprobación, el flujo de efectivo y resúmenes ejecutivos, además de mejoras en cuentas, asientos y períodos contables.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad",
      },
      {
        title: "Ventas y pagos digitales",
        description:
          "Se mejoró el flujo de cobro con Yape, la configuración y captura de comprobantes QR y el archivo de vouchers en almacenamiento S3.",
        icon: PanelsTopLeft,
        category: "Ventas",
      },
      {
        title: "Inventario y pruebas",
        description:
          "Se ampliaron recetas con varios ingredientes y transformaciones con asiento contable. Las pruebas se reorganizaron fuera de la capa API.",
        icon: Boxes,
        category: "Inventario y calidad",
      },
    ],
  },
  {
    id: "2026-week-6",
    release: "Semana 6",
    date: "Semana 6 · 5–11 de octubre de 2026",
    changes: [
      {
        title: "Compras e inventario",
        description:
          "Se extendieron los formularios y el historial de compras, las categorías de gastos y el tratamiento del IGV, con ajustes al esquema de productos e insumos.",
        icon: Boxes,
        category: "Compras",
      },
      {
        title: "Salón, cocina y caja",
        description:
          "Se completaron flujos de cocina, mesas, recetas y apertura/cierre de caja, junto con exportación de información a Excel.",
        icon: PanelsTopLeft,
        category: "Operaciones",
      },
      {
        title: "Contabilidad y auditoría",
        description:
          "Se añadió el Estado de Resultados con su endpoint y se incorporó el registro y listado de eventos de auditoría.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad",
      },
      {
        title: "Especificaciones y estabilización",
        description:
          "Se documentaron funcionalidades y endpoints, se añadieron pruebas y se resolvieron incidencias de migración, compilación y despliegue.",
        icon: ClipboardCheck,
        category: "Calidad",
      },
    ],
  },
  {
    id: "2026-week-5",
    release: "Semana 5",
    date: "Semana 5 · 28 de septiembre–4 de octubre de 2026",
    changes: [
      {
        title: "Ventas, mesas y cocina",
        description:
          "Se conectó el tablero de cocina en tiempo real con los pedidos y se avanzó en la gestión de mesas, caja y cobros.",
        icon: PanelsTopLeft,
        category: "Operaciones",
      },
      {
        title: "Compras e inventario",
        description:
          "Se reorganizaron el esquema y los módulos de compras, proveedores e inventario para unificar productos, insumos y platos.",
        icon: Boxes,
        category: "Compras",
      },
      {
        title: "Contabilidad y acceso",
        description:
          "Se añadieron vistas de cuentas y movimientos contables, balance general y autenticación de usuarios.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad",
      },
      {
        title: "Interfaz compartida",
        description:
          "Se incorporaron componentes comunes para cabeceras y tablas, se estandarizaron módulos y se añadió soporte para tema claro y oscuro.",
        icon: UsersRound,
        category: "Interfaz",
      },
    ],
  },
  {
    id: "2026-week-4",
    release: "Semana 4",
    date: "Semana 4 · 21–27 de septiembre de 2026",
    changes: [
      {
        title: "Base de datos y navegación",
        description:
          "Se configuraron Prisma y PostgreSQL en Neon, el esquema inicial del ERP y la navegación principal con componentes de interfaz reutilizables.",
        icon: Boxes,
        category: "Fundamentos",
      },
      {
        title: "Contabilidad inicial",
        description:
          "Se implementaron la consulta y el registro manual de asientos contables, junto con la gestión de cuentas y pruebas asociadas.",
        icon: ChartNoAxesCombined,
        category: "Contabilidad",
      },
      {
        title: "Mesas y caja",
        description:
          "Se inició el módulo operativo de gestión de mesas y caja, incluyendo sus vistas principales.",
        icon: PanelsTopLeft,
        category: "Operaciones",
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
      <div className="pointer-events-none fixed inset-x-0 top-[65px] z-20 md:left-64 sm:top-[73px] lg:top-24">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <aside className="pointer-events-auto w-full rounded-lg border border-border bg-background/95 p-3 shadow-sm backdrop-blur-md lg:w-[13rem] lg:rounded-none lg:border-0 lg:bg-transparent lg:p-0 lg:shadow-none lg:backdrop-blur-none">
            <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              En esta página
            </h2>
            <nav
              aria-label="Semanas del changelog"
              className="flex gap-2 overflow-x-auto lg:flex-col lg:overflow-visible"
            >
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
        </div>
      </div>

      <main className="mx-auto grid w-full max-w-6xl grid-cols-1 gap-8 p-4 pt-24 sm:p-6 sm:pt-24 lg:grid-cols-[13rem_minmax(0,1fr)] lg:pt-6">
        <div aria-hidden="true" className="hidden lg:block" />
        <div className="min-w-0 space-y-10">
          <p className="text-sm leading-relaxed text-muted-foreground">
            Resumen semanal de cambios consolidado a partir del historial de commits, desde la
            semana 4 hasta la semana 14.
          </p>

          {CHANGELOG.map((release) => (
            <section
              key={release.id}
              id={`release-${release.id}`}
              aria-labelledby={`title-${release.id}`}
              className="scroll-mt-40 border-b border-border pb-8 last:border-0 lg:scroll-mt-24"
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
                        <h3 className="text-sm font-semibold text-foreground">{change.title}</h3>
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
