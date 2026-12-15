# `E2E-VENTAS-02` — Salón con Unión de Mesas, KDS, Despacho de Bebidas y Factura con Yape

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-VENTAS-02` |
| **Módulo** | Ventas (`/sales`, `/sales/kitchen/kds`) |
| **Archivo de prueba** | [`sales-kds-invoice.spec.ts`](../../sales-kds-invoice.spec.ts) |
| **Describe Playwright** | `Escenario 2 (Ventas): Salón con Unión de Mesas, KDS, Bebidas y Factura Yape` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el flujo operativo multi-estación completo de una orden mixta (plato de cocina + bebida refrigerada) atendida con **unión de mesas**, seguimiento en tiempo real en el **tablero KDS**, entrega de bebidas por mozo en la pestaña **Bebidas**, facturación electrónica (`Factura` + RUC) cobrada con **Yape QR**, búsqueda posterior en el historial de facturas y liberación automática de todas las mesas involucradas.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Al menos 1 mesa libre en el salón (idealmente 2+ mesas libres para ejercitar la unión de mesas).
* Productos disponibles en carta:
  * Plato de cocina (`1/4 Pollo a la Brasa` o `Pollo a la Brasa`).
  * Bebida con selector de temperatura (`Inca Kola`, `Coca Cola` o `Agua Mineral`).
* Turno de caja abierto (si está cerrado, la prueba lo apertura automáticamente).

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/sales?tab=tables` | Selección de mesa libre, unión y estado ocupado/libre | `[data-testid^="mesa-"]`, `Tomar Pedido`, `+\s*Mesa\s+\d+`, `[data-testid="enviar-cocina-btn"]` |
| `/sales/kitchen/kds` | Avance de preparación en KDS | Heading `Lista de pedidos`, `Avanzar → Preparando`, `Avanzar → Listo para servir` |
| `/sales?tab=drinks` | Despacho de bebida por mozo | Tarjeta por `Mesa <N>` y nombre de bebida, `Entregar Todo` / `Entregar` |
| `/sales?tab=kitchen` | Entrega del plato por el mozo (previa al cobro) | `Todos los Activos`, `Marcar como Entregado`, `Entregado a Mesa` |
| `/sales?tab=cashier` | Emisión de Factura con Yape QR | `^Factura$`, placeholder `Ej: 20601234567`, `Yape QR`, `[data-testid="cobrar-emitir-btn"]` |
| `/sales?tab=invoices` | Auditoría en historial de comprobantes | `openFiltersIfCollapsed`, input `Buscar comprobante, cliente` |

---

## 4. Flujo detallado paso a paso

1. **Preparación de caja y selección dinámica de mesa libre (`/sales?tab=tables`):**
   * Verifica `data-cash-checked="true"` en `[data-testid="sales-tables-main"]` y apertura caja si `data-cash-opened !== "true"`.
   * Busca la primera tarjeta `[data-testid^="mesa-"]` que tenga disponible el botón `Tomar Pedido`, extrae su número (`mainTableNumber`) y abre el modal `Comanda`.
2. **Armado de pedido mixto y unión de mesas:**
   * Agrega un plato (`1/4 Pollo a la Brasa` / `Pollo a la Brasa`).
   * Agrega una bebida (`Inca Kola`, `Coca Cola` o `Agua Mineral`); en el modal `¿Cómo desea la bebida?`, selecciona `HELADA` y espera el cierre del subdiálogo.
   * Si existe un botón de mesa adicional libre (`+ Mesa <N>`), guarda `annexedTableNumber` y hace clic para anexarla a la orden.
   * Pulsa `[data-testid="enviar-cocina-btn"]`, espera el cierre de `Comanda` y confirma en el salón que la mesa principal (y la anexa si aplicó) pasaron a estado ocupado (`Ocupada` / `+ Adicionar` / `Cobrar` / `Anexa`).
3. **Avance de estados en KDS (`/sales/kitchen/kds`):**
   * Localiza la fila `Mesa <mainTableNumber>` en la tabla KDS (`Lista de pedidos`).
   * Pulsa `Avanzar → Preparando` y verifica transición a estado `preparando`.
   * Pulsa `Avanzar → Listo para servir` y verifica transición a `listo para servir` / `Esperando al mozo`.
4. **Despacho de bebidas (`/sales?tab=drinks`):**
   * Ubica la tarjeta agrupada para `Mesa <mainTableNumber>` y la bebida seleccionada (`drinkName`).
   * Pulsa `Entregar Todo` (o `Entregar`) y valida confirmación de entrega (`entregad` / `Todo Entregado`).
   * **Entrega del plato (`/sales?tab=kitchen`):** abre `Pedidos Listos` y marca la comanda de `Mesa #<mainTableNumber>` (así se rotula en esta vista) con `Marcar como Entregado` (`markTableOrdersServed`), verificando `Entregado a Mesa`. El sistema bloquea el cobro de un pedido con platos sin servir.
5. **Cobro en Ventanilla con Factura y Yape QR (`/sales?tab=cashier`):**
   * Espera `TURNO ABIERTO` y selecciona `[data-testid="cuenta-pendiente-mesa-<mainTableNumber>"]`.
   * Cambia el comprobante a `Factura` y valida que el campo RUC precarga `20601234567`.
   * Elige el método `Yape QR` (verificando `YAPE COBRO DIRECTO`) y pulsa `[data-testid="cobrar-emitir-btn"]`.
   * Extrae del diálogo de comprobante el código emitido (`F\d{3}-\d+`) y cierra el diálogo con `Escape`.
6. **Comprobación en Facturas de Venta y liberación de mesas:**
   * En `/sales?tab=invoices`, expande filtros con `openFiltersIfCollapsed`, busca `emittedVoucherCode` y verifica su aparición en la tabla.
   * Regresa a `/sales?tab=tables`, ejecuta `assertNoServerError` y comprueba que tanto `mesa-<mainTableNumber>` como `mesa-<annexedTableNumber>` volvieron a mostrar `Tomar Pedido`.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Pedido mixto procesado en cocina y barra de bebidas, transiciones `PATCH` de KDS exitosas sin errores ni claves React duplicadas en mesas unidas, Factura emitida con formato `F001-...`, registro encontrado en historial y liberación íntegra de las mesas.
* **Idempotencia:** No depende de una mesa fija; detecta dinámicamente la primera mesa libre y solo anexa otra mesa si hay disponibilidad en el salón.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/sales-kds-invoice.spec.ts
npx playwright test test/functional/sales-kds-invoice.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/sales-kds-invoice.spec.ts
```

* **Stock de platos:** la BD de pruebas persiste entre corridas (locales y CI) y el seed carga el stock inicial (60 u.) una sola vez. Cada venta lo consume y, al agotarse, el botón del plato (`producto-<id>`) queda `disabled`. `auth.setup.ts` invoca `restockDishesForE2E()` (`helpers/restock.ts`) para reponer los platos a 60 u. antes de la suite; se puede omitir con `E2E_RESTOCK=0`.
