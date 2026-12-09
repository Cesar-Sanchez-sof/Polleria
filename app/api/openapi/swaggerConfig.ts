import type { OpenAPIV3 } from "openapi-types";

/**
 * Metadatos y esquemas compartidos de la especificación OpenAPI.
 */
export const swaggerDefinition: OpenAPIV3.Document = {
  openapi: "3.0.3",
  info: {
    title: "Los Betos · API del restaurante",
    version: "0.1.0",
    description:
      "Contratos HTTP del ERP: ventas, cocina, inventario, compras, contabilidad, personal, seguridad e integraciones. Cada operación incluye sus permisos y casos de uso.",
  },
  paths: {},
  servers: [{ url: "/" }],
  tags: [
    { name: "Auth", description: "Sesión de usuario: inicio y cierre de sesión." },
    { name: "Usuarios", description: "Gestión de usuarios del sistema." },
    { name: "Accounts", description: "Plan contable: cuentas contables raíz y subcuentas." },
    { name: "AccountingPeriods", description: "Períodos contables (meses) abiertos o cerrados." },
    {
      name: "JournalEntries",
      description: "Asientos contables: listado, detalle, creación y datos de apoyo.",
    },
    {
      name: "Reports",
      description: "Reportes contables: libro diario, libro mayor y balance general.",
    },
    { name: "Orders", description: "Pedidos de mesa y su ciclo de vida." },
    { name: "Sales", description: "Ventas registradas." },
    { name: "Menu", description: "Platos del menú." },
    { name: "Tables", description: "Mesas del salón." },
    { name: "Customers", description: "Clientes." },
    { name: "PaymentMethods", description: "Métodos de pago disponibles." },
    { name: "Stock", description: "Consulta y ajuste de inventario." },
    { name: "DocumentLookup", description: "Consulta de datos de documento (DNI/RUC)." },
    { name: "Roles", description: "Control de acceso y gestión de roles y permisos del sistema." },
    { name: "Payments", description: "Pasarelas de pagos digitales (Mercado Pago, cobro Yape)." },
    { name: "Settings", description: "Configuraciones del restaurante, áreas e impresoras." },
    { name: "Cash", description: "Sesiones de caja chica, movimientos, aperturas y cierres." },
    { name: "Audit", description: "Auditoría de seguridad y trazabilidad de eventos del sistema." },
    { name: "Assistant", description: "Asistente financiero con inteligencia artificial." },
    { name: "AgentEvaluations", description: "Ejecuciones y resultados de evaluación de agentes." },
    { name: "PLE", description: "Libros electrónicos SUNAT (PLE) y simulación SIRE." },
    {
      name: "FacturacionElectronica",
      description:
        "Emisión serverless de comprobantes UBL 2.1 hacia SUNAT Beta y almacenamiento S3.",
    },
    { name: "Realtime", description: "Flujo de eventos en tiempo real vía Server-Sent Events." },
    { name: "Webhooks", description: "Callbacks externos (pasarela de pagos)." },
    {
      name: "CashRegister",
      description: "Caja: apertura, movimientos de caja chica y cierre con arqueo.",
    },
    { name: "Auditoria", description: "Bitácora de auditoría: quién hizo qué y cuándo." },
    { name: "Drinks", description: "Bebidas pendientes de entrega (barra)." },
    { name: "Empleados", description: "Ficha del trabajador y acceso al sistema." },
    {
      name: "Contratos",
      description:
        "Contratos laborales: alta, adendas, renovación, cese y liquidación de beneficios sociales.",
    },
    { name: "Horarios", description: "Turnos base y programación semanal del personal." },
    { name: "Asistencia", description: "Marcaciones de ingreso/salida, tardanzas y faltas." },
    {
      name: "Vacaciones y permisos",
      description: "Vacaciones (con adelanto), descansos médicos y licencias.",
    },
    {
      name: "Seguros y adelantos",
      description: "Seguros del trabajador (Vida Ley, SCTR, EPS) y adelantos de sueldo.",
    },
    { name: "Planilla", description: "Planilla mensual, boletas, gratificaciones y CTS." },
    {
      name: "Autoservicio",
      description: "Portal del trabajador: perfil, asistencia, solicitudes y boletas propias.",
    },
    {
      name: "SIRE",
      description: "Propuestas del Sistema Integrado de Registros Electrónicos de SUNAT.",
    },
    { name: "General", description: "Otros endpoints." },
  ],
  components: {
    schemas: {
      Error: {
        type: "object",
        properties: {
          error: {
            type: "string",
            description: "Mensaje legible para el cliente.",
            example: "No se pudo obtener el recurso.",
          },
          errors: {
            type: "array",
            description: "Lista completa de validaciones fallidas (opcional).",
            items: { type: "string" },
            example: ["El campo es obligatorio."],
          },
        },
        required: ["error"],
      },
      AccountingPeriod: {
        type: "object",
        properties: {
          id: { type: "integer" },
          startDate: { type: "string", format: "date" },
          endDate: { type: "string", format: "date" },
          status: { type: "string", enum: ["OPEN", "CLOSED"] },
        },
        required: ["id", "startDate", "endDate", "status"],
      },
      NewAccountingPeriod: {
        type: "object",
        properties: {
          startDate: { type: "string", format: "date" },
          endDate: { type: "string", format: "date" },
        },
        required: ["startDate", "endDate"],
      },
      /**
       * Formato público de una cuenta contable, compartido con cada elemento de
       * GET /api/accounts. Especificación: specs/024-consultar-cuenta-contable
       * (contracts/accounts-detail.openapi.yaml). `usos` = número de líneas de
       * asiento que usan la cuenta (derivado; 0 si nunca se usa).
       */
      Account: {
        type: "object",
        properties: {
          id: { type: "integer", description: "Identificador numérico de la cuenta.", example: 7 },
          code: {
            type: "string",
            maxLength: 10,
            pattern: "^[A-Za-z0-9.-]{1,10}$",
            description: "Código único de la cuenta en el plan contable.",
            example: "104",
          },
          name: {
            type: "string",
            maxLength: 100,
            description: "Nombre de la cuenta.",
            example: "Bancos",
          },
          type: {
            type: "string",
            enum: ["Activo", "Pasivo", "Patrimonio", "Ingreso", "Gasto", "Costo"],
            description: "Tipo de cuenta (catálogo PCGE).",
            example: "Activo",
          },
          parentId: {
            type: "integer",
            nullable: true,
            description: "Cuenta padre; null en cuentas raíz.",
            example: null,
          },
          active: {
            type: "boolean",
            description: "Estado de la cuenta (true = activa). Las inactivas también se consultan.",
            example: true,
          },
          uses: {
            type: "integer",
            minimum: 0,
            description: "Líneas de asiento que usan la cuenta (derivado; 0 si nunca se usa).",
            example: 4,
          },
        },
        required: ["id", "codigo", "nombre", "tipo", "idPadre", "activo", "usos"],
      },
    },
  },
};

/**
 * swagger-jsdoc options.
 * It scans every `*.ts` file under `app/api` (excluding this openapi folder) for
 * JSDoc `@openapi` blocks.
 */
export const swaggerOptions = {
  definition: swaggerDefinition,
  apis: ["app/api/**/*.ts", "!app/api/openapi/**/*.ts"],
};
