# Feature Specification: Controles de caja y cobro, alertas del mozo, datos personales de RR. HH., modo oscuro y selectores de fecha unificados

**Created**: 2026-12-10
**Status**: Implemented (pruebas automáticas verificadas · pendiente de validar visualmente en navegador)
**Spec Number**: 067

---

## 1. Propósito y alcance

Paquete de correcciones sobre la rama `fix/correccion-bugs-pagina`, que agrupa seis frentes:

1. **Ventas / Caja**: no se puede cerrar caja con trabajo pendiente ni cobrar un pedido con platos sin servir.
2. **Ventas / Mozo**: avisos sonoros de pedido listo y recordatorio de bebidas, solo para quien creó el pedido.
3. **Ventas / Texto libre**: observaciones y motivos de cancelación solo con letras y números.
4. **Seguridad / Login**: mensaje de error genérico `Credenciales inválidas`.
5. **RR. HH.**: nombres y apellidos de solo lectura (vienen de RENIEC) y nuevos selectores en el contrato.
6. **Interfaz**: mejora del modo oscuro en ventas y un selector de fecha/mes unificado en todo el sistema.

---

## 2. Cierre de caja bloqueado por operaciones pendientes

`closeCashSession` (`lib/services/sales/cash-sessions.service.ts`) valida antes de cerrar y lanza `ValidationError` (HTTP 400) con el detalle de lo pendiente.

| Condición | Regla |
|---|---|
| Pedido activo (mesa o para llevar) | Estado distinto de `Closed`, `Cancelled` y `Served`. Cuenta **de cualquier fecha**. |
| Pedido servido sin cobrar | Sigue bloqueando como pedido activo (estado `Served` no cobrado). |
| Bebida en espera de entrega | Ítem de bebida que no está `Delivered`, `Served` ni `Cancelled`. Solo pedidos desde la apertura de la sesión de caja. |
| Producto en preparación | Ítem que no es bebida en `Pending`, `Preparing` o `Ready` (cocinado sin servir). Solo pedidos desde la apertura de la sesión. |

- Los ítems de pedidos ya servidos o cobrados no cuentan como pendientes (evita que datos antiguos bloqueen cierres futuros).
- Mensaje de ejemplo: *«No se puede cerrar la caja: hay 2 pedido(s) activo(s) (P-001, P-002); 1 bebida(s) en espera de entrega (P-009). Finalice, cobre o cancele estos pedidos antes de cerrar.»* Lista hasta 5 códigos por categoría.
- El cliente ya muestra `err.error`, por lo que no requirió cambios en la UI.

## 3. Cobro bloqueado si hay platos sin servir

- Nuevo módulo `lib/services/sales/order-service-status.ts` con `assertItemsServed(orderCode, items, orderStatus?)`.
- Lanza `ValidationError`: *«No se puede cobrar el pedido P-002: aún no se ha servido Pollo a la brasa x2. Marque el pedido como servido antes de cobrar.»*
- **Dónde se aplica**: `registerSale` (caja y cobro móvil del mozo), `createOrderPreference` (Mercado Pago) y `createOrderYapePayment` (Yape).
- En factura parcial solo se revisan los ítems que se cobran; los cancelados se ignoran.
- Un pedido con estado `Served` se acepta aunque sus ítems estén en `Pending` (datos históricos).
- **Cobrar no marca nada como entregado**: un ítem solo pasa a servido cuando el mozo marca el pedido o la bebida.

### 3.1 Causa del falso positivo (PED-25617399)
La UI cambia el estado por `PATCH /api/orders/[id]` → `updateOrder`, que cambiaba el estado del pedido pero **no sincronizaba sus ítems**; el cobro los veía pendientes. Corrección en `lib/services/sales/orders.service.ts` (`syncItemsWithOrderStatus`):
- Al pasar a `Served`: los ítems no cancelados pasan a `Served`.
- Al revertir desde `Served`: los ítems `Served` vuelven a `Pending`.
- Si se agregan platos a un pedido ya servido: el pedido se reabre a `Received`.

## 4. Avisos sonoros para el mozo

| Pieza | Archivo |
|---|---|
| Sonidos (Web Audio, doble tono «listo» y tono «recordatorio») | `lib/utils/alert-sound.ts` |
| Pedidos propios (24 h) y recordatorios de bebidas | `lib/utils/waiter-alerts.ts` |
| Conexión con eventos en tiempo real y temporizador de 30 s | `app/sales/_shared/controller/useSalesManagementState.ts` |
| Registro de los pedidos creados en el dispositivo | `app/sales/_shared/controller/salesManagementActions.ts` |

- **Pedido listo**: cuando cocina marca `Ready`, suena solo en el dispositivo que creó el pedido.
- **Recordatorio de bebidas**: una bebida propia con más de 3 minutos sin entregarse suena y muestra aviso en pantalla; se repite cada 3 minutos.
- **Limitación conocida**: `SalesOrder` no guarda el mozo creador. Cada dispositivo recuerda sus pedidos en `localStorage` (24 h). Si el mozo cambia de dispositivo o borra datos del navegador deja de oír los avisos; dos mozos con el mismo dispositivo oyen los avisos del otro. Los navegadores pueden bloquear el audio hasta el primer toque (el aviso en pantalla siempre aparece).
- **Mejora diferida**: columna `waiter_id` en `SalesOrder` (requiere migración de Prisma; **no se aplicó** a la base remota).

## 5. Texto libre solo con letras y números

- `lib/utils/text-input.ts`: `sanitizeAlphanumericText` (letras con tildes y ñ, números y espacios), `isAlphanumericText`, `sanitizeOrderNote`.
- **Campos filtrados en pantalla** (`app/sales/dining-room/orders/dialogs/`): observación del plato y observación adicional de bebidas (`NotesAndDrinkDialogs.tsx`), motivo de cancelación (`TicketAndCancelDialogs.tsx`) y **Observaciones de la Comanda / Mesa** (`OrderTakeDialog.tsx`).
- `sanitizeOrderNote` conserva el prefijo del sistema `[Mesas unidas: …]` / `[Anexa a Mesa …]`, que el servidor lee después, y filtra solo el texto del mozo.
- **Validación en servidor**: solo el motivo de cancelación (`cancelOrder` y `updateOrderStatus`) rechaza símbolos con `ValidationError`. Las observaciones de plato y comanda **no** se validan en servidor para no romper pedidos antiguos ni la nota compuesta de temperatura de bebidas (`Helada - texto`).

## 6. Login: mensaje genérico

`authenticate()` en `lib/services/security/users.service.ts` responde `Credenciales inválidas` (401) tanto para usuario inexistente como para contraseña errónea, sin revelar qué cuentas existen. Los avisos de usuario o rol desactivado siguen separados y solo aparecen con la contraseña correcta.

## 7. RR. HH.: datos personales y contrato

### 7.1 Datos personales (`app/hr/employees/EmployeeForm.tsx`)
- **Nombre, Segundo nombre, Apellido paterno y Apellido materno son de solo lectura**; se completan únicamente con «Consultar RENIEC».
- Al cambiar el DNI, los cuatro campos se vacían para no mezclar datos de otro documento.
- El asistente de contratación (`HireWizard`) indica «Pulsa «Consultar RENIEC» para completar el nombre y los apellidos» si faltan.
- **Fecha de nacimiento**: json.pe no la devuelve (su API de DNI entrega solo nombres, apellidos y, opcionalmente, dirección y ubigeo); se ingresa manualmente con el selector de fecha.
- **Consecuencia**: sin token de json.pe o con la consulta caída no se pueden escribir nombres a mano.

### 7.2 Nuevo contrato (`app/hr/_components/ContractFields.tsx`, `ContractDialogs.tsx`)
- **Cargo** y **Área** pasan de caja de texto con `datalist` a lista desplegable con búsqueda (`Typeahead`). Un valor antiguo fuera de la lista se conserva como opción.
- **Trabajador** (`WithoutContractPicker`) es un buscador que filtra mientras se escribe por **DNI o nombre**, sin distinguir tildes; muestra el DNI y la marca «cesado (reingreso)».
- Fechas de inicio, término y fin de prueba usan el selector de fecha unificado.

## 8. Selector de fecha y de mes unificado

| Pieza | Archivo |
|---|---|
| Campo de fecha (escritura `DD/MM/AAAA` + calendario) | `components/shared/DatePicker.tsx` |
| Campo de mes (`YYYY-MM`) | `components/shared/MonthPicker.tsx` |
| Cabecera de calendario (flechas, lista de mes y de año) | `components/shared/CalendarMonthNav.tsx` |
| Conversión ISO ↔ fecha local ↔ `DD/MM/AAAA` | `lib/utils/iso-date.ts` |

### Comportamiento
- Se escribe solo con números y las barras se agregan solas; la fecha se entrega siempre en **ISO `YYYY-MM-DD`** (mismo contrato que `<input type="date">`).
- Fechas inexistentes (`31/02/2026`) o fuera de `min`/`max` se marcan en rojo y, al salir del campo, vuelven al último valor válido.
- El calendario trae lista de **mes**, lista de **año** y flechas, sin retroceder mes a mes; los días fuera de rango aparecen deshabilitados.
- Prop `name`: agrega un `<input type="hidden">` para formularios con `FormData` (horarios).

### Campos migrados (ya no queda ningún `type="date"` ni `type="month"` nativo)
- **Contabilidad**: filtros de asientos, libro diario, libro mayor, balance de comprobación, estado de resultados, balance general y flujo de caja; fecha del nuevo asiento; filtros del dashboard contable.
- **RR. HH.**: licencias, coberturas de beneficios, asistencia, pago de planilla, cese de contrato, horario; planilla y ficha del empleado (selector de mes).
- **Compras**: orden de compra, kardex, lista de compras, registro de pago, compra sin comprobante, transformaciones.
- **Seguridad y ajustes**: auditoría y novedades de personalización.
- **Tableros**: rango personalizado del editor y calendario de rango de `DashboardActionBar` (con lista de mes y año).
- **Fuera de alcance**: los campos `type="time"` (asistencia, horarios, plantillas) siguen nativos.

### Cambios de comportamiento a revisar
- En compra a crédito, el vencimiento obligatorio lo valida ahora `isValid` (antes lo hacía `required` del navegador).
- Se agregaron límites cruzados (Desde ≤ Hasta; vencimiento ≥ emisión) en auditoría, kardex, lista de compras y orden de compra.

## 9. Modo oscuro del área de Ventas

Ampliación de `app/globals.css` (+109 líneas, sin borrar reglas): el puente existente (`.dark .bg-white`, paleta `slate`) no cubría fondos, textos y bordes teñidos (`amber`, `emerald`, `purple`, `red`, `blue`, `rose`, `indigo`, `cyan`), por lo que paneles como el de Yape se veían con destellos claros.
- Cubre `bg-*-50…200`, `text-*-600…950`, `border-*-100…300`, variantes `hover:`, `focus:`, `group-hover:` y degradados, además de extras de `slate`.
- Las reglas se omiten en elementos que ya declaran su propia clase `dark:` para esa propiedad.
- **Alcance global**: los diálogos se renderizan en portales fuera del contenedor de la página, por lo que el puente no se limita a ventas; otras pantallas con las mismas clases también mejoran.

---

## 10. Cumplimiento de Arquitectura (AGENTS.md)
- **Aislamiento de Prisma**: ningún archivo bajo `app/` ni `components/` importa `@/lib/prisma`.
- **Servicios agnósticos de transporte**: `order-service-status.ts`, `cash-sessions.service.ts` y `orders.service.ts` no reciben `NextRequest`/`NextResponse`; los errores son `ValidationError` (`@/lib/http/errors`).
- **Testing centralizado**: todas las pruebas residen en `test/`.
- **Base de datos remota**: no se aplicaron migraciones ni escrituras; las consultas realizadas fueron de solo lectura.

## 11. Pruebas

| Alcance | Archivo |
|---|---|
| Bloqueo de cierre de caja | `test/unit/services/sales/cash-sessions-drawer.test.ts`, `test/black-box/characterization/cash-sessions.characterization.test.ts` |
| Bloqueo de cobro y sincronización de ítems | `test/unit/services/sales/order-service-status.test.ts`, `test/unit/services/sales/update-order-served.test.ts` |
| Avisos del mozo | `test/unit/utils/waiter-alerts.test.ts` |
| Texto con letras y números | `test/unit/utils/text-input.test.ts` |
| Login | `test/unit/services/security/auth.service.test.ts`, `test/smoke/hr-security-smoke.mjs` |
| Datos personales de solo lectura | `test/unit/hr/personal-fields.test.tsx` |
| Utilidades de fecha | `test/unit/utils/iso-date.test.ts` |
| Selectores de fecha y mes | `test/unit/shared/date-pickers.test.tsx` |
| Fixtures de cobro actualizados con `itemStatus: "Served"` | `register-large-order.test.ts`, `series-comprobantes.test.ts`, `sales-customers-payments.characterization.test.ts`, `mercadopago.test.ts` |

## 12. Verificación
- La rama se integró con `develop` (refactor de la UI de ventas a `app/sales/**` y formato con Biome): los cambios de ventas se trasladaron a la estructura nueva y `biome check` pasa sobre los archivos modificados.
- `npx tsc --noEmit -p .` y `npx eslint app components lib` sin errores.
- `npx vitest run test/unit test/black-box test/white-box`: 1578 de 1579 pasan. El fallo restante (`external-resources-concurrency`, carga concurrente S3) es un *timeout* por carga del equipo y pasa al ejecutarlo solo (3,7 s).
- **No verificado en navegador**: validar a mano cierre de caja con pedidos pendientes, cobro con plato sin servir, sonidos del mozo, modo oscuro y los selectores de fecha.

## 13. Limitaciones y pendientes
- `waiter_id` en `SalesOrder` (migración) para que los avisos dependan del usuario y no del dispositivo.
- Validación en servidor de las observaciones de plato y comanda (requiere definir el tratamiento de notas antiguas).
- Campos `type="time"` sin unificar.
- Alinear versiones de `prisma` (CLI 6.12.0) y `@prisma/client` (6.19.3).
- El puente de modo oscuro se generó a partir de las clases que usa ventas hoy; tonos nuevos en otras pantallas pueden requerir ampliar la tabla.
