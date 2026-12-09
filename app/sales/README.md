# Ventas: mapa de carpetas

La interfaz sigue la jerarquía del sidebar. Para editar una pantalla, entra en `app/sales` y sigue el mismo recorrido del menú:

| Sidebar | Carpeta | Archivo principal |
| --- | --- | --- |
| Salón → Salón de mesas | `dining-room/tables/` | `TablesTab.tsx` |
| Salón → Despacho de Bebidas | `dining-room/drinks/` | `DrinksDispatchTab.tsx` |
| Salón → Pedidos Listos | `dining-room/ready-orders/` | `ReadyOrdersTab.tsx` |
| Salón → Pedidos no cobrados | `dining-room/unpaid-orders/` | `UnpaidOrdersTab.tsx` |
| Cocina → Flujo de Cocina (KDS) | `kitchen/kds/` | `page.tsx` |
| Cocina → Productos en carta | `kitchen/products/` | `page.tsx` |
| Caja → Ventanilla | `cash/counter/` | `CounterTab.tsx` |
| Caja → Clientes | `cash/customers/` | `CustomersTab.tsx` |
| Caja → Facturas de Venta | `cash/invoices/` | `InvoicesTab.tsx` |

Por ejemplo, el contador **«20 Pendientes»** y la lista de cuentas de Ventanilla están en `cash/counter/PendingAccountsList.tsx`.

`_shared/` contiene el controlador, las pestañas y los diálogos que usan varias secciones. Los diálogos para tomar y consultar comandas están en `dining-room/orders/`; los de apertura y cierre de caja están en `cash/counter/`.

La página principal conserva las URL del sidebar mediante `?tab=...`. Las reglas de negocio y el acceso a datos permanecen en `lib/services/sales/`, y los endpoints HTTP en `app/api/`, según la arquitectura del repositorio.
