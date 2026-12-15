# `E2E-COMPRAS-01` — Flujo de Compra Unificada Formal con Comprobante

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-COMPRAS-01` |
| **Módulo** | Compras e Inventario (`/purchases/list`, `/purchases/inventory`) |
| **Archivo de prueba** | [`unified-purchase.spec.ts`](../../unified-purchase.spec.ts) |
| **Describe Playwright** | `Escenario 2: Flujo de Compra Unificada` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el registro completo de una compra formal de insumos con comprobante físico (`Factura`), vinculación de proveedor registrado, cálculo de línea de compra, redirección al listado de compras y actualización inmediata del stock físico en la vista de **Inventario**.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Datos maestros sembrados en `.env.test`:
  * Proveedor **San Fernando** (`RUC 20100154308`).
  * Insumo **Pollo entero** activo en inventario.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/purchases/list?tab=add` | Registro de compra formal | Input proveedor `Escribir RUC, DNI o Razón Social`, serie `Ej: F001 / B001`, número `Ej: 0012345`, buscador `Buscar insumo por nombre`, `Guardar Compra` |
| `/purchases/list` | Confirmación de redirección tras guardar | URL sin `tab=add` |
| `/purchases/inventory` | Verificación de incremento de stock | `openFiltersIfCollapsed`, buscador de producto, fila `Pollo entero` |

---

## 4. Flujo detallado paso a paso

1. **Acceso al formulario de nueva compra (`/purchases/list?tab=add`):**
   * Inicia o valida la sesión autenticada mediante `ensureAuthenticated(page, "/purchases/list?tab=add")`.
2. **Selección de proveedor:**
   * Localiza el campo `Escribir RUC, DNI o Razón Social`, escribe `San Fernando` y selecciona la opción coincidente (`San Fernando` / `20100154308`) del desplegable.
3. **Datos del comprobante:**
   * Ingresa serie `F001`.
   * Genera un número aleatorio de 6 dígitos (`randomVoucherNum` entre `100000` y `999999`) en el campo de número de comprobante para evitar colisiones de clave única entre ejecuciones.
4. **Detalle del insumo y guardado:**
   * Busca `Pollo entero` en `Buscar insumo por nombre` y lo selecciona del listado.
   * En la primera fila de la tabla de detalle, ingresa cantidad `10` (primer `input[type='number']`) y precio unitario `8.50` (segundo `input[type='number']`).
   * Verifica que `Guardar Compra` esté habilitado y hace clic.
   * Espera la redirección automática a `/purchases/list` (sin `tab=add`).
5. **Verificación de stock en Inventario (`/purchases/inventory`):**
   * Navega a `/purchases/inventory`.
   * Expande los filtros avanzados usando `openFiltersIfCollapsed(page)`.
   * Escribe `Pollo entero` en el campo de búsqueda y verifica que la fila de `Pollo entero` aparece con stock positivo (`10.00` o mayor a 0).

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Registro persistido de compra sin errores de servidor ni duplicación, redirección correcta a `/purchases/list` y reflejo de stock positivo en inventario para `Pollo entero`.
* **Idempotencia:** El número de comprobante se genera aleatoriamente en cada corrida (`F001-XXXXXX`) evitando conflictos por comprobante repetido con el mismo proveedor.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/unified-purchase.spec.ts
npx playwright test test/functional/unified-purchase.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/unified-purchase.spec.ts
```
