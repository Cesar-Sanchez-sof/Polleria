# `E2E-RRHH-02` — Solicitud y Aprobación de Permiso, Planilla de Sueldos, Boleta y Asiento Contable

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-RRHH-02` |
| **Módulo** | Recursos Humanos (`/hr/leaves`, `/hr/payroll`) · Contabilidad (`/accounting/entries`) |
| **Archivo de prueba** | [`hr-leaves-payroll.spec.ts`](../../hr-leaves-payroll.spec.ts) |
| **Describe Playwright** | `Escenario 8 (Recursos Humanos): Permisos, Planilla, Boleta y Asiento Contable` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el flujo integrado entre la gestión de ausencias laborales, el cálculo mensual de remuneraciones, la emisión de boletas individuales y la contabilización automática en el **Libro Diario**: registro de permiso personal pendiente, aprobación formal, recálculo o cálculo de la planilla del mes actual, inspección de la boleta de pago, aprobación/contabilización y verificación del asiento `Planilla` en Contabilidad.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Empleados sembrados con contrato `Indeterminado` vigente (`Carmen Torres`, `Rosa Quispe`, `Mariela Vega` o `Pedro Castillo` desde `prisma/seed-hr-demo.ts`).
* Existencia de al menos una fecha libre en el mes en curso dentro del conjunto de días candidatos `[21..28, 19..15]` para el trabajador elegido.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/hr/leaves` | Registro y aprobación de permiso personal | `Registrar solicitud`, `button#employee` / `select#employee`, `button#l-type` / `select#l-type`, `#l-reason`, `#l-start` y `#l-end` (campos de fecha `DD/MM/AAAA`), `^Registrar$`, `^Aprobar$`, `#r-note`, tab `Aprobadas` |
| `/hr/payroll` | Recálculo, inspección de boleta y contabilización | Selector de mes `Mes de la planilla` (año en lista y 12 meses en cuadrícula), `Recalcular` / `Calcular planilla`, `Ver boleta`, modal `Boleta de pago`, `Aprobar y contabilizar`, texto `Impacto contable` |
| `/accounting/entries` | Confirmación del asiento de planilla | `openFiltersIfCollapsed`, buscador `Número, concepto, cuenta o responsable` (`"Planilla"`) |

---

## 4. Flujo detallado paso a paso

1. **Registro de permiso personal pendiente (`/hr/leaves`):**
   * Pulsa `Registrar solicitud` y espera el diálogo `Registrar vacaciones, licencia o permiso`.
   * Espera a que `EmployeePicker` cargue opciones (`> 2` opciones en el `<select>` subyacente).
   * Selecciona explícitamente a un trabajador con contrato `Indeterminado` (`Carmen Torres`, `Rosa Quispe`, `Mariela Vega` o `Pedro Castillo`), evitando cuentas sin contrato como `Administrador del Sistema`.
   * Selecciona el tipo `Permiso personal` (`PermisoPersonal`), ingresa `leaveReason = uniqueTag("Permiso E2E")` en `#l-reason` y desmarca la casilla de auto-aprobación si estuviera marcada.
   * Recorre la lista de fechas candidatas del mes actual (`21..28, 19..15`) escribiendo `#l-start` y `#l-end` iguales en formato `DD/MM/AAAA` (`fillDateField` convierte la fecha ISO) hasta lograr el cierre del modal; si aparece una alerta de cruce (`Se cruza con...` / `fin del contrato`), avanza automáticamente al siguiente día candidato.
2. **Aprobación y verificación de estado:**
   * Ubica la fila con `leaveReason` en la tabla, pulsa `Aprobar`, completa `#r-note` (`Aprobado en prueba E2E`) en el modal `Aprobar solicitud` y confirma.
   * Abre filtros (`openFiltersIfCollapsed`), cambia a la pestaña `Aprobadas` y verifica que `leaveReason` aparece listado.
3. **Planilla de Sueldos y Boleta de Pago (`/hr/payroll`):**
   * Abre `/hr/payroll`, despliega filtros, abre el selector `Mes de la planilla`, elige el año y pulsa el mes en curso (`pickMonthField`) y espera las filas de trabajadores.
   * Si la planilla admite cálculo (`Recalcular` / `Calcular planilla`), ejecuta el recálculo para incorporar novedades.
   * En la primera fila, pulsa `Ver boleta` y valida que el modal `Boleta de pago` muestra las secciones `Jornada del mes` e `Ingresos`; cierra con `Escape`.
4. **Aprobación contable de la planilla y verificación en Libro Diario:**
   * Si el botón `Aprobar y contabilizar` está visible (planilla en borrador), lo pulsa y espera el bloque `Impacto contable`; si ya estaba aprobada/pagada, verifica el estado correspondiente (`Impacto contable|Aprobada|Pagada`).
   * Navega a `/accounting/entries`, abre filtros, busca `Planilla` y confirma que el Libro Diario muestra al menos un asiento generado sin errores de servidor.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Registro sin auto-aprobación y transición posterior a `Aprobadas`, recálculo exitoso de planilla mensual, renderizado completo de `Boleta de pago`, contabilización de planilla y trazabilidad en `/accounting/entries`.
* **Idempotencia:** Selecciona empleados con contrato `Indeterminado` garantizado, etiqueta única `Permiso E2E-...`, búsqueda automática de fecha libre ante cruces de ejecuciones previas y tolerancia a planillas ya aprobadas en el mismo mes.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/hr-leaves-payroll.spec.ts
npx playwright test test/functional/hr-leaves-payroll.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/hr-leaves-payroll.spec.ts
```

## Notas de estabilidad

* Cada corrida registra y aprueba un permiso en una fecha libre del mes para el mismo empleado; con la BD persistente se agotaban las fechas candidatas y la solicitud nueva quedaba fuera de la primera página de "Aprobadas". `auth.setup.ts` invoca `cleanupE2ELeaves()` (`helpers/restock.ts`), que elimina los permisos con motivo `Permiso E2E-…` de corridas previas (omitible con `E2E_RESTOCK=0`).
* La selección del tipo "Permiso personal" en el combo se reintenta con `toPass`, porque el listado se re-renderiza al filtrar y la opción puede desanclarse del DOM durante el click.
* El paso de "Aprobar y contabilizar" espera a que aparezca el botón **o** el "Impacto contable" y reintenta con `toPass`: con la BD persistente la planilla del mes puede venir ya aprobada, o cambiar de estado al refrescarse entre la comprobación y el click.
