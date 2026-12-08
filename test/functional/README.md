# Catálogo de Pruebas E2E (Playwright)

Documentación de la suite End-to-End ubicada en `test/functional/`.
Todas las pruebas reutilizan la sesión administrativa generada por [`auth.setup.ts`](./auth.setup.ts) (`test/functional/.auth/admin.json`) y las utilidades compartidas de [`helpers/e2e.ts`](./helpers/e2e.ts).

## Comandos de ejecución

* **Suite completa con sincronización y seed (`.env.test`):** `npm run test:e2e`
* **Ejecución directa de Playwright (servidor/DB ya sembrados):** `npx playwright test`
* **Grabación de videos `.webm` incluso en pruebas exitosas (PowerShell):** `$env:PLAYWRIGHT_VIDEO="on"; npx playwright test`
* **Informe PDF generado automáticamente por `npm run test:e2e`:** `test/reports/tests/e2e-latest.pdf`

---

## Documentación individual por módulo

Cada prueba y la base común de autenticación cuentan con su propio archivo `.md` detallado agrupado por carpetas dentro de [`docs/`](./docs/):

### Base Técnica · Autenticación Única y Helpers
* [`E2E-AUTH-00` — Autenticación Única Compartida y Base Técnica E2E](./docs/autenticacion/E2E-AUTH-00-setup-sesion.md) ([`auth.setup.ts`](./auth.setup.ts), [`helpers/e2e.ts`](./helpers/e2e.ts), [`playwright.config.ts`](../../playwright.config.ts))

### Módulo 1 · Ventas
* [`E2E-VENTAS-01` — Flujo de Venta Completo con Boleta en Efectivo](./docs/ventas/E2E-VENTAS-01-complete-sale.md) ([`complete-sale.spec.ts`](./complete-sale.spec.ts))
* [`E2E-VENTAS-02` — Salón con Unión de Mesas, KDS, Despacho de Bebidas y Factura con Yape](./docs/ventas/E2E-VENTAS-02-sales-kds-invoice.md) ([`sales-kds-invoice.spec.ts`](./sales-kds-invoice.spec.ts))

### Módulo 2 · Compras e Inventario
* [`E2E-COMPRAS-01` — Flujo de Compra Unificada Formal con Comprobante](./docs/compras/E2E-COMPRAS-01-unified-purchase.md) ([`unified-purchase.spec.ts`](./unified-purchase.spec.ts))
* [`E2E-COMPRAS-02` — Compra Informal sin Comprobante y Trazabilidad en Kardex](./docs/compras/E2E-COMPRAS-02-informal-purchase-kardex.md) ([`informal-purchase-kardex.spec.ts`](./informal-purchase-kardex.spec.ts))

### Módulo 3 · Contabilidad
* [`E2E-CONTABILIDAD-01` — Amortización de Cuentas por Pagar y Asiento en Libro Diario](./docs/contabilidad/E2E-CONTABILIDAD-01-payables-payment.md) ([`accounting-payables-payment.spec.ts`](./accounting-payables-payment.spec.ts))
* [`E2E-CONTABILIDAD-02` — Validación de Periodo, Asiento Manual Cuadrado, Libro Mayor y Balance de Comprobación](./docs/contabilidad/E2E-CONTABILIDAD-02-manual-entry-reports.md) ([`accounting-manual-entry-reports.spec.ts`](./accounting-manual-entry-reports.spec.ts))

### Módulo 4 · Recursos Humanos
* [`E2E-RRHH-01` — Contratación de Personal, Contratos, Asistencia y Ficha en Directorio](./docs/rrhh/E2E-RRHH-01-employee-attendance.md) ([`hr-employee-attendance.spec.ts`](./hr-employee-attendance.spec.ts))
* [`E2E-RRHH-02` — Solicitud y Aprobación de Permiso, Planilla de Sueldos, Boleta y Asiento Contable](./docs/rrhh/E2E-RRHH-02-leaves-payroll.md) ([`hr-leaves-payroll.spec.ts`](./hr-leaves-payroll.spec.ts))

### Módulo 5 · Tableros BI
* [`E2E-TABLEROS-01` — Secciones, Tablero Publicado con Permisos, Constructor de Widgets y Persistencia](./docs/tableros/E2E-TABLEROS-01-create-editor.md) ([`dashboards-create-editor.spec.ts`](./dashboards-create-editor.spec.ts))
* [`E2E-TABLEROS-02` — Ciclo de Vida Completo de Enlaces Compartidos (`/share/[uuid]`)](./docs/tableros/E2E-TABLEROS-02-share-lifecycle.md) ([`dashboards-share-lifecycle.spec.ts`](./dashboards-share-lifecycle.spec.ts))
