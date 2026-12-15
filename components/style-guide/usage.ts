/**
 * Single source of truth of the real screens that use each documented component.
 * Add a screen here whenever it starts using a shared component; every guide page shows
 * its list in the "Vistas que lo usan" section, grouped by module.
 */
export type StyleGuideComponent =
  | "table"
  | "tabs"
  | "status-badge"
  | "stat-card"
  | "primary-cell"
  | "tag-cell"
  | "row-actions"
  | "button"
  | "typeahead"
  | "nav-tree"
  | "module-header";

/** Modules in the order the list shows them (same order as the sidebar). */
export const USAGE_MODULES = [
  "Ventas",
  "Compras e inventario",
  "Contabilidad",
  "Seguridad",
  "Recursos humanos",
  "Configuración",
  "Documentación",
] as const;
export type UsageModule = (typeof USAGE_MODULES)[number];

export interface UsedByView {
  label: string;
  href: string;
  module: UsageModule;
}

// Ventas
const SALES: UsedByView = { label: "Ventas", href: "/sales", module: "Ventas" };
const CUSTOMERS: UsedByView = { label: "Clientes", href: "/sales?tab=customers", module: "Ventas" };
const CATALOG: UsedByView = {
  label: "Productos y carta",
  href: "/sales/kitchen/products",
  module: "Ventas",
};
const DRINKS: UsedByView = {
  label: "Despacho de bebidas",
  href: "/sales?tab=drinks",
  module: "Ventas",
};
const READY: UsedByView = { label: "Pedidos listos", href: "/sales?tab=kitchen", module: "Ventas" };
const UNCOLLECTED: UsedByView = {
  label: "Pedidos no cobrados",
  href: "/sales?tab=payments",
  module: "Ventas",
};
const INVOICES: UsedByView = {
  label: "Facturas de venta (resumen diario)",
  href: "/sales?tab=invoices",
  module: "Ventas",
};
const KDS: UsedByView = {
  label: "Flujo de cocina (KDS)",
  href: "/sales/kitchen/kds",
  module: "Ventas",
};

// Compras e inventario
const PURCHASES_DASHBOARD: UsedByView = {
  label: "Dashboard de compras",
  href: "/purchases/dashboard",
  module: "Compras e inventario",
};
const PURCHASES: UsedByView = {
  label: "Compras",
  href: "/purchases/list",
  module: "Compras e inventario",
};
const INVENTORY: UsedByView = {
  label: "Kardex e Inventario",
  href: "/purchases/inventory",
  module: "Compras e inventario",
};
const TRANSFORMATION: UsedByView = {
  label: "Transformación (recetas e historial)",
  href: "/purchases/transformation",
  module: "Compras e inventario",
};
const SUPPLIERS: UsedByView = {
  label: "Proveedores",
  href: "/purchases/suppliers",
  module: "Compras e inventario",
};

// Contabilidad
const ENTRIES: UsedByView = {
  label: "Asientos contables",
  href: "/accounting/entries",
  module: "Contabilidad",
};
const PAYABLES: UsedByView = {
  label: "Cuentas por pagar",
  href: "/accounting/payables",
  module: "Contabilidad",
};
const PERIODS: UsedByView = {
  label: "Períodos contables",
  href: "/accounting/periods",
  module: "Contabilidad",
};
const JOURNAL: UsedByView = {
  label: "Libro diario",
  href: "/accounting/journal",
  module: "Contabilidad",
};
const LEDGER: UsedByView = {
  label: "Libro mayor",
  href: "/accounting/reports/ledger",
  module: "Contabilidad",
};

// Seguridad
const USERS: UsedByView = { label: "Usuarios", href: "/security/users", module: "Seguridad" };
const ROLES: UsedByView = {
  label: "Roles y permisos",
  href: "/security/roles",
  module: "Seguridad",
};
const AUDIT: UsedByView = { label: "Auditoría", href: "/security/audit", module: "Seguridad" };

// Configuración
const AREAS: UsedByView = {
  label: "Salones y áreas",
  href: "/settings/areas",
  module: "Configuración",
};

const MODULE_HEADER_VIEWS: readonly UsedByView[] = [
  SALES,
  CATALOG,
  KDS,
  { label: "Tableros, detalle y editor", href: "/dashboards", module: "Configuración" },
  {
    label: "Configuración de tableros",
    href: "/dashboards/config/tableros",
    module: "Configuración",
  },
  { label: "Secciones de tableros", href: "/dashboards/config/secciones", module: "Configuración" },
  { label: "Enlaces compartidos", href: "/dashboards/config/enlaces", module: "Configuración" },
  { label: "Compras e inventario", href: "/purchases", module: "Compras e inventario" },
  PURCHASES_DASHBOARD,
  PURCHASES,
  INVENTORY,
  TRANSFORMATION,
  SUPPLIERS,
  ENTRIES,
  PAYABLES,
  PERIODS,
  JOURNAL,
  LEDGER,
  { label: "Plan de cuentas", href: "/accounting/accounts", module: "Contabilidad" },
  {
    label: "Balance de comprobación",
    href: "/accounting/reports/trial-balance",
    module: "Contabilidad",
  },
  { label: "Balance general", href: "/accounting/reports/balance", module: "Contabilidad" },
  {
    label: "Estado de resultados",
    href: "/accounting/reports/income-statement",
    module: "Contabilidad",
  },
  { label: "Flujo de efectivo", href: "/accounting/reports/cash-flow", module: "Contabilidad" },
  {
    label: "Resumen ejecutivo",
    href: "/accounting/reports/executive-summary",
    module: "Contabilidad",
  },
  { label: "Dashboard contable", href: "/accounting/reports/dashboard", module: "Contabilidad" },
  { label: "Libro electrónico PLE", href: "/accounting/reports/ple", module: "Contabilidad" },
  { label: "SIRE compras", href: "/accounting/reports/sire-compras", module: "Contabilidad" },
  USERS,
  ROLES,
  AUDIT,
  { label: "Empleados y ficha del empleado", href: "/hr/employees", module: "Recursos humanos" },
  { label: "Directorio de personal", href: "/hr/directory", module: "Recursos humanos" },
  { label: "Contratos", href: "/hr/contracts", module: "Recursos humanos" },
  { label: "Asistencia", href: "/hr/attendance", module: "Recursos humanos" },
  { label: "Turnos y horarios", href: "/hr/schedules", module: "Recursos humanos" },
  { label: "Planilla de sueldos", href: "/hr/payroll", module: "Recursos humanos" },
  { label: "Vacaciones y permisos", href: "/hr/leaves", module: "Recursos humanos" },
  { label: "Seguros y adelantos", href: "/hr/benefits", module: "Recursos humanos" },
  { label: "Mi horario y asistencia", href: "/hr/me", module: "Recursos humanos" },
  AREAS,
  { label: "Datos del negocio", href: "/settings/business", module: "Configuración" },
  { label: "Mesas", href: "/settings/tables", module: "Configuración" },
  { label: "Impresoras", href: "/settings/printers", module: "Configuración" },
  { label: "Personalización", href: "/settings/personalization", module: "Configuración" },
  { label: "Guía contable", href: "/settings/accounting-guide", module: "Configuración" },
  { label: "Desarrollador", href: "/settings/developer", module: "Configuración" },
  { label: "Manual de usuario", href: "/docs/user-manual", module: "Documentación" },
  { label: "Swagger", href: "/docs/swagger", module: "Documentación" },
  { label: "Diagrama de base de datos", href: "/docs/db-diagram", module: "Documentación" },
  { label: "Arquitectura", href: "/docs/architecture", module: "Documentación" },
  { label: "Despliegue", href: "/docs/deployment", module: "Documentación" },
  { label: "Guía de estilos", href: "/docs/style-guide", module: "Documentación" },
];

export const COMPONENT_USAGE: Record<StyleGuideComponent, readonly UsedByView[]> = {
  table: [
    CUSTOMERS,
    CATALOG,
    PURCHASES,
    INVENTORY,
    TRANSFORMATION,
    SUPPLIERS,
    ENTRIES,
    PAYABLES,
    PERIODS,
    JOURNAL,
    LEDGER,
    USERS,
    ROLES,
    AUDIT,
  ],
  tabs: [SALES, DRINKS, PURCHASES],
  "status-badge": [
    CATALOG,
    PURCHASES,
    TRANSFORMATION,
    SUPPLIERS,
    ENTRIES,
    PAYABLES,
    PERIODS,
    JOURNAL,
    USERS,
    ROLES,
  ],
  "stat-card": [INVOICES, READY, UNCOLLECTED, DRINKS, KDS, CATALOG, PURCHASES_DASHBOARD, AREAS],
  "primary-cell": [
    CUSTOMERS,
    CATALOG,
    PURCHASES,
    TRANSFORMATION,
    SUPPLIERS,
    ENTRIES,
    PAYABLES,
    LEDGER,
    USERS,
  ],
  "tag-cell": [CUSTOMERS, CATALOG, PURCHASES, SUPPLIERS, PAYABLES, JOURNAL, LEDGER, USERS, ROLES],
  "row-actions": [
    CUSTOMERS,
    CATALOG,
    PURCHASES,
    INVENTORY,
    TRANSFORMATION,
    SUPPLIERS,
    PAYABLES,
    PERIODS,
    USERS,
    ROLES,
    AUDIT,
  ],
  button: [],
  typeahead: [ENTRIES, LEDGER],
  "nav-tree": [
    { label: "Guía de estilos (menú lateral)", href: "/docs/style-guide", module: "Documentación" },
  ],
  "module-header": MODULE_HEADER_VIEWS,
};
