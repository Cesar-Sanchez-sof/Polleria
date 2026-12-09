# `E2E-CONTABILIDAD-02` — Validación de Periodo, Asiento Manual Cuadrado, Libro Mayor y Balance de Comprobación

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-CONTABILIDAD-02` |
| **Módulo** | Contabilidad (`/accounting/periods`, `/accounting/entries`, `/accounting/reports/ledger`, `/accounting/reports/trial-balance`) |
| **Archivo de prueba** | [`accounting-manual-entry-reports.spec.ts`](../../accounting-manual-entry-reports.spec.ts) |
| **Describe Playwright** | `Escenario 6 (Contabilidad): Asiento Manual, Libro Mayor y Balance de Comprobación` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el ciclo contable completo de extremo a extremo: asegurar la existencia de un periodo contable abierto para el mes en curso, registrar un asiento manual cuadrado (`Debe = Haber`) con cuentas del PCGE (`101` y `104`), inspeccionar su detalle tras recargar el **Libro Diario**, comprobar su impacto en los movimientos del **Libro Mayor** y verificar la generación sin errores del **Balance de Comprobación**.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Plan Contable General Empresarial (PCGE 2019) sembrado con al menos las cuentas `101` (`Caja`) y `104` (`Bancos` / `Cuentas Corrientes`).

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/accounting/periods` | Verificación o apertura del periodo actual | Tabla de periodos, botón `Nuevo periodo` / `Crear periodo` |
| `/accounting/entries` | Creación, búsqueda y detalle del asiento | `Nuevo asiento`, `#entry-responsible`, `#entry-description`, `Cuenta de la línea 1/2`, `Debe de la línea 1`, `Haber de la línea 2`, indicador `Asiento cuadrado`, `Registrar asiento` |
| `/accounting/reports/ledger` | Consulta por cuenta contable | Combobox `Cuenta contable` (opción `101`), tabla de movimientos |
| `/accounting/reports/trial-balance` | Cuadre general del balance | Texto `Balance de Comprobación` y tabla renderizada |

---

## 4. Flujo detallado paso a paso

1. **Verificación de periodo contable abierto (`/accounting/periods`):**
   * Abre `/accounting/periods` y verifica la tabla de periodos fiscales para el año actual.
   * Comprueba si existe fila para el mes/año en curso (`MM/YYYY`, `YYYY-MM` o abreviatura en español `ene..dic`); en caso negativo, abre `Nuevo periodo` y lo crea pulsando `Crear periodo`.
2. **Registro de asiento contable manual cuadrado (`/accounting/entries`):**
   * Abre `Nuevo asiento` (`Nuevo asiento contable`).
   * Completa `#entry-responsible` con `QA Contabilidad E2E` y `#entry-description` con `uniqueGlosa` (`uniqueTag("Asiento E2E")`).
   * En la línea 1, selecciona cuenta `101` (`Caja`) e ingresa `120.00` en `Debe de la línea 1`.
   * En la línea 2, selecciona cuenta `104` (`Bancos` / `Cuentas Corrientes`) e ingresa `120.00` en `Haber de la línea 2`.
   * Valida que aparezca la insignia `Asiento cuadrado` y pulsa `Registrar asiento`, esperando el cierre del modal.
3. **Persistencia y detalle en Libro Diario:**
   * Recarga `/accounting/entries`, verifica `assertNoServerError`, expande filtros y busca `uniqueGlosa`.
   * Confirma la fila con importe `120.00` y estado `Registrado`.
   * Abre el modal de detalle haciendo clic en el botón del código del asiento (primer botón de la fila), verifica `120.00` y cierra el modal con `Escape`.
4. **Verificación en Libro Mayor (`/accounting/reports/ledger`):**
   * Navega a `/accounting/reports/ledger`, espera que carguen las cuentas y el combobox `Cuenta contable` quede habilitado.
   * Despliega el selector de cuenta contable, elige la cuenta `101` (`Caja`) y confirma que `uniqueGlosa` aparece en la tabla de movimientos del Mayor.
5. **Verificación en Balance de Comprobación (`/accounting/reports/trial-balance`):**
   * Navega a `/accounting/reports/trial-balance`, espera a que desaparezca el texto `Generando balance de comprobación`, y verifica que la tabla de `Balance de Comprobación` se renderiza correctamente.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Periodo abierto garantizado, validación en UI de cuadre `Debe = Haber`, persistencia tras recarga, inspección de detalle, reflejo en Libro Mayor para la cuenta `101` y renderizado íntegro del Balance de Comprobación.
* **Idempotencia:** Crea un periodo únicamente si no existe todavía para el mes actual y utiliza una glosa única (`uniqueTag("Asiento E2E")`) para localizar el asiento sin colisiones.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/accounting-manual-entry-reports.spec.ts
npx playwright test test/functional/accounting-manual-entry-reports.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/accounting-manual-entry-reports.spec.ts
```
