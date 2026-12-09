# `E2E-COMPRAS-02` — Compra Informal sin Comprobante y Trazabilidad en Kardex

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-COMPRAS-02` |
| **Módulo** | Compras e Inventario (`/purchases/list`, `/purchases/inventory`, `/purchases/kardex`, `/purchases/dashboard`) · Contabilidad (`/accounting/entries`) |
| **Archivo de prueba** | [`informal-purchase-kardex.spec.ts`](../../informal-purchase-kardex.spec.ts) |
| **Describe Playwright** | `Escenario 4 (Compras e Inventario): Compra Informal sin Comprobante y Kardex` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el ciclo completo de una compra menor directa sin comprobante fiscal (compra informal de insumo de cocina): cálculo en tiempo real del costo unitario implícito, persistencia tras recarga de página, aumento de stock en **Inventario**, trazabilidad exacta del movimiento `Compra Menor` en **Kardex**, y disponibilidad sin errores del **Dashboard de Compras** y **Libro Diario**.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Insumo **Papa amarilla** (unidad `KG`) sembrado en el catálogo de productos.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/purchases/list?tab=informal` | Registro y tabla de compras menores | `#product`, `#quantity`, `#amountPaid`, `#informalPlaceOrVendor`, `#reason`, `Guardar Compra Menor` |
| `/purchases/inventory` | Confirmación de stock positivo | `openFiltersIfCollapsed`, buscador de producto, fila `Papa amarilla` |
| `/purchases/kardex` | Verificación de movimiento valorizado | `openFiltersIfCollapsed`, input `Ej: Pollo, Papa`, fila `Papa amarilla` + `Compra Menor` |
| `/purchases/dashboard` | Carga limpia de indicadores | `assertNoServerError` |
| `/accounting/entries` | Presencia de asientos contables | `table tbody tr` |

---

## 4. Flujo detallado paso a paso

1. **Registro de compra menor (`/purchases/list?tab=informal`):**
   * Abre `/purchases/list?tab=informal` y verifica el título `Registrar Compra Menor Directa`.
   * Abre el selector `#product` y selecciona la opción `Papa amarilla`.
   * Ingresa cantidad `5` en `#quantity` y monto pagado `18.50` en `#amountPaid`.
   * Comprueba que la UI calcula automáticamente el costo unitario implícito `S/ 3.70 / KG`.
   * Completa `#informalPlaceOrVendor` con `vendorName` (`uniqueTag("Mercado E2E")`) y `#reason` con `uniqueReason` (`uniqueTag("Compra menor E2E")`).
   * Pulsa `Guardar Compra Menor`.
2. **Validación de tabla y persistencia tras recarga:**
   * Verifica que aparece una fila con `vendorName`, `Papa amarilla` y `18.50`.
   * Ejecuta `page.reload()`, corre `assertNoServerError` y vuelve a confirmar que la fila con `vendorName` e importe `18.50` sigue renderizada desde base de datos.
3. **Comprobación en Inventario (`/purchases/inventory`):**
   * Navega a `/purchases/inventory`, expande filtros con `openFiltersIfCollapsed`, busca `Papa amarilla` y verifica stock positivo (`> 0`).
4. **Comprobación en Kardex (`/purchases/kardex`):**
   * Navega a `/purchases/kardex`, expande filtros, busca `Papa amarilla` en `Ej: Pollo, Papa` y valida la existencia de un movimiento de tipo `Compra Menor` con costo `3.70` o cantidad `5`.
5. **Verificación de vistas complementarias (`/purchases/dashboard` y `/accounting/entries`):**
   * Navega a `/purchases/dashboard` verificando ausencia de `Error interno del servidor`.
   * Navega a `/accounting/entries` verificando filas visibles en la tabla del Libro Diario.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Cálculo unitario correcto (`18.50 / 5 = 3.70`), persistencia confirmada tras `reload()`, impacto verificado tanto en Inventario como en Kardex valorizado y vistas analíticas/contables operativas.
* **Idempotencia:** Cada ejecución identifica su compra informal usando etiquetas únicas (`uniqueTag`) para proveedor informal y motivo.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/informal-purchase-kardex.spec.ts
npx playwright test test/functional/informal-purchase-kardex.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/informal-purchase-kardex.spec.ts
```

## Notas de estabilidad

* El listado de compras sin comprobante se ordena por `date desc, id desc`. La fecha no incluye hora y la tabla pagina de a 15, por lo que, con datos acumulados de corridas previas, sin el desempate por `id` la compra recién creada podía caer en la página 2.
* El Server Action `registerPurchaseWithoutVoucher` devuelve números planos (no `Decimal` de Prisma) para poder serializarse hacia el cliente.
