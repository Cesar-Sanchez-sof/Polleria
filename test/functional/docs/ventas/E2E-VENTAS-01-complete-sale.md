# `E2E-VENTAS-01` — Flujo de Venta Completo con Boleta en Efectivo

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-VENTAS-01` |
| **Módulo** | Ventas (`/sales`) · Integración con Contabilidad (`/accounting/entries`) |
| **Archivo de prueba** | [`complete-sale.spec.ts`](../../complete-sale.spec.ts) |
| **Describe Playwright** | `Escenario 1: Flujo de Venta Completo` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts) (sesión reutilizada desde [`auth.setup.ts`](../../auth.setup.ts)) |

---

## 1. Objetivo y alcance

Validar de extremo a extremo el circuito comercial estándar en salón para una mesa fija (**Mesa 1**): verificación y eventual apertura del turno de caja, toma de comanda desde el mapa de mesas, envío a cocina y visibilidad en el monitor de pedidos activos, cobro total en efectivo con emisión de **Boleta de Venta** y comprobación del registro contable en el **Libro Diario**.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado (`storageState` generado por `auth.setup.ts`, o inicio automático con `E2E_USERNAME` / `E2E_PASSWORD`).
* Datos maestros sembrados por `prisma/seed.ts`:
  * Salón con la tarjeta `[data-testid="mesa-1"]` disponible.
  * Carta de productos activa con al menos un ítem de `Pollo a la Brasa` (`[data-testid^="producto-"]`).
  * Series de comprobantes (`B001-...` / `F001-...`) y método de pago `Efectivo`.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/sales?tab=tables` | Verificación de caja y toma de comanda | `[data-testid="sales-tables-main"]`, `[data-testid="mesa-1"]`, `[data-testid="enviar-cocina-btn"]` |
| `/sales?tab=kitchen` | Confirmación de llegada a cocina y entrega al cliente | Botón `Todos los Activos`, `Marcar como Entregado`, `Entregado a Mesa` |
| `/sales?tab=cashier` | Cobro en ventanilla y emisión de Boleta | `TURNO ABIERTO`, `[data-testid="cuenta-pendiente-mesa-1"]`, `[data-testid="cobrar-emitir-btn"]` |
| `/accounting/entries` | Verificación de asiento contable | `table tbody tr` |

---

## 4. Flujo detallado paso a paso

1. **Verificación de sesión y estado de caja (`/sales?tab=tables`):**
   * Navega con `ensureAuthenticated(page, "/sales?tab=tables")`.
   * Espera a que `[data-testid="sales-tables-main"]` sea visible y tenga el atributo `data-cash-checked="true"` (confirmación frente a la API de caja) y `data-cash-opened` en `true|false`.
   * Si `data-cash-opened !== "true"`, abre el turno pulsando `Abrir Caja Ahora` (si está visible) y `Confirmar Apertura`, recarga `/sales?tab=tables` y verifica `data-cash-opened="true"`.
2. **Apertura de comanda en Mesa 1:**
   * Localiza `[data-testid="mesa-1"]` y pulsa `Tomar Pedido` o `+ Adicionar` (o hace clic directo en la tarjeta si aplica).
   * Espera el diálogo `Comanda`.
   * Selecciona el primer producto disponible (`[data-testid^="producto-"]` o texto `Pollo a la Brasa`), captura el nombre del plato seleccionado (`selectedProductText`) y hace clic para añadirlo.
   * Pulsa `[data-testid="enviar-cocina-btn"]` (o `Confirmar y Enviar` / `Guardar Cambios`) y espera a que el modal se cierre sin mensajes de error (`Error al guardar` / `No se pudo enviar`).
3. **Verificación en Cocina (`/sales?tab=kitchen`):**
   * Navega a `/sales?tab=kitchen`, selecciona el filtro `Todos los Activos` y verifica que el cuerpo de la vista muestra el producto enviado (`selectedProductText`).
   * **Entrega al cliente:** el mozo marca la comanda como entregada (`markTableOrdersServed(page, 1)` pulsa `Marcar como Entregado` en cada tarjeta `Mesa #1` de «Pedidos Listos» y verifica `Entregado a Mesa`; los clics se hacen con `clickPastToasts` para que un aviso emergente no los tape). El sistema bloquea el cobro de un pedido con platos sin servir, por lo que este paso es previo a cobrar.
4. **Cobro en Caja y emisión de Boleta (`/sales?tab=cashier`):**
   * Navega a `/sales?tab=cashier` y espera la insignia `TURNO ABIERTO`.
   * Selecciona la cuenta pendiente de Mesa 1 (`[data-testid="cuenta-pendiente-mesa-1"]` o tarjeta `Mesa 1`).
   * Selecciona comprobante `Boleta` y método de pago `Efectivo`.
   * Lee el monto exacto adeudado desde el `placeholder` del campo numérico (`Ej: <monto>`), verifica que sea `> 0` y lo ingresa redondeado hacia arriba a 2 decimales (`(Math.ceil(amountDue * 100) / 100).toFixed(2)`).
   * Pulsa `[data-testid="cobrar-emitir-btn"]` y espera el diálogo del comprobante emitido (`Boleta` / `Factura`) verificando el formato de serie/correlativo `B\d{3}-\d+` o `F\d{3}-\d+`.
5. **Verificación contable en Libro Diario (`/accounting/entries`):**
   * Navega a `/accounting/entries`, espera la tabla y confirma que existen filas cargadas (sin indicador `cargando`).

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Caja operativa confirmada, envío exitoso de comanda visible en cocina, comanda marcada como entregada (requisito del cobro), cobro exacto sin discrepancias por decimales residuales en cuentas acumuladas, emisión de comprobante con numeración válida y existencia de registros en Libro Diario.
* **Idempotencia:** Funciona tanto con caja inicialmente cerrada como abierta y soporta que `Mesa 1` tenga ítems previos acumulados al leer dinámicamente el total pendiente desde el `placeholder` del input de cobro.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/complete-sale.spec.ts
npx playwright test test/functional/complete-sale.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/complete-sale.spec.ts
```

## Notas de estabilidad

* La emisión del comprobante solo aparece cuando `registerSale` confirma el cobro (transacción de hasta 30 s contra la BD remota, más lenta con `--headed`), por lo que el diálogo de Boleta/Factura se espera hasta 60 s.

* **Stock de platos:** la BD de pruebas persiste entre corridas (locales y CI) y el seed carga el stock inicial (60 u.) una sola vez. Cada venta lo consume y, al agotarse, el botón del plato (`producto-<id>`) queda `disabled`. `auth.setup.ts` invoca `restockDishesForE2E()` (`helpers/restock.ts`) para reponer los platos a 60 u. antes de la suite; se puede omitir con `E2E_RESTOCK=0`.
