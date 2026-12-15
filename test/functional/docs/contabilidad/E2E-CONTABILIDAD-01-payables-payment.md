# `E2E-CONTABILIDAD-01` — Amortización de Cuentas por Pagar y Asiento en Libro Diario

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-CONTABILIDAD-01` |
| **Módulo** | Contabilidad (`/accounting/payables`, `/accounting/entries`) |
| **Archivo de prueba** | [`accounting-payables-payment.spec.ts`](../../accounting-payables-payment.spec.ts) |
| **Describe Playwright** | `Escenario 5 (Contabilidad): Amortización de Cuentas por Pagar y Libro Diario` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el flujo completo de gestión de acreedores comerciales (Cuenta 42) en **Cuentas por Pagar**: carga de KPIs financieros, consulta del detalle contable de un comprobante con deuda pendiente, registro de un abono parcial de `S/ 10.00`, persistencia exacta del saldo descontado tras recarga y trazabilidad del asiento de pago generado en el **Libro Diario**.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Existencia en `/accounting/payables` de al menos una factura o boleta por pagar con saldo pendiente mayor a `S/ 10.00` (sembrada inicialmente o generada por compras a crédito).

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/accounting/payables` | KPIs, detalle contable y registro de abono | KPIs `Deuda Pendiente (Cta. 42)` / `Total Amortizado`, tab `Amortización Parcial` / `Todos`, botón `Ver detalle del comprobante y asientos`, botón `Amortizar Saldo`, `#paymentType`, `#amount`, `Confirmar Pago` |
| `/accounting/entries` | Verificación del asiento contable generado | `openFiltersIfCollapsed`, input `Número, concepto, cuenta o responsable`, fila con comprobante e importe `10.00` |

---

## 4. Flujo detallado paso a paso

1. **Carga inicial y KPIs (`/accounting/payables`):**
   * Abre `/accounting/payables` con `ensureAuthenticated` y verifica la visibilidad de los indicadores `Deuda Pendiente (Cta. 42)` y `Total Amortizado`.
2. **Selección de documento por pagar con saldo > S/ 10.00:**
   * Expande filtros con `openFiltersIfCollapsed`.
   * Prioriza la pestaña `Amortización Parcial` (si no hay filas pagables con botón `Pagar`, cambia a la pestaña `Todos`).
   * De la primera fila con botón `Pagar`, extrae dinámicamente el código de comprobante (`[FB]\d{3}-\d+`) y el saldo pendiente previo (`balanceMatches[2]`), validando que sea superior a `10`.
3. **Inspección de detalle contable e inicio de amortización:**
   * Pulsa `Ver detalle del comprobante y asientos` en la fila seleccionada.
   * Verifica que el modal `Detalle contable y estado de cuenta corriente comercial` muestra el código del comprobante (`voucherLabel`).
   * Desde ese mismo modal, pulsa `Amortizar Saldo`.
4. **Registro del pago parcial (`S/ 10.00`):**
   * En el diálogo `Amortizar / Cancelar Cuenta por Pagar`, abre `#paymentType` y selecciona `Transferencia` o `Efectivo`.
   * Ingresa `10.00` en `#amount` y pulsa `Confirmar Pago`, esperando el cierre del diálogo.
5. **Verificación de reducción exacta del saldo tras recarga:**
   * Ejecuta `page.reload()` y `assertNoServerError`.
   * Expande filtros, busca `voucherLabel` en `Buscar por proveedor, RUC o N° comprobante` y comprueba que la fila refleja el nuevo saldo exacto `(previousPending - 10).toFixed(2)`.
6. **Trazabilidad en Libro Diario (`/accounting/entries`):**
   * Navega a `/accounting/entries`, abre filtros, busca `voucherLabel` en `Número, concepto, cuenta o responsable` y confirma que la tabla lista el asiento contable asociado por `10.00`.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Visualización de KPIs sin error, apertura de detalle comercial, reducción matemática exacta de la deuda (`saldo_anterior - 10.00`) persistida en BD y asiento contable automático visible en Libro Diario.
* **Idempotencia:** Selecciona dinámicamente cualquier factura disponible con saldo `> 10` (amortizando solo `S/ 10.00` por corrida), permitiendo múltiples ejecuciones consecutivas contra la misma cartera.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/accounting-payables-payment.spec.ts
npx playwright test test/functional/accounting-payables-payment.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/accounting-payables-payment.spec.ts
```

## Notas de estabilidad

* Tras el escenario anterior, el servidor dev compila en frío `/accounting/payables` y `/accounting/entries`, y la carga de KPIs depende de la BD remota; por eso las esperas iniciales (KPIs, fila de factura, cierre del modal de pago, asiento en Libro Diario) son de 45–60 s y el test fija `test.setTimeout(240000)`.
* El helper `openFiltersIfCollapsed` espera hasta 45 s el botón de filtros por el mismo motivo.
