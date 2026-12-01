# 2. Inventario de indicadores y reglas de negocio verificadas

La fuente legible por máquina es `ai-service/knowledge/business_rules_v2.json`, que alimenta el corpus RAG v2. El cálculo determinista vive en `ai_service/metrics/accounting.py` y `metrics/catalog.py`.

**Decisión canónica (2026-11-25):** ingresos, costos y utilidad se definen como en el **Estado de Resultados** del ERP, que clasifica por prefijo PCGE. No se usa la definición del Dashboard, que clasifica por el campo `type`.

## 2.1 Contabilidad (Estado de Resultados, PCGE 2019)

**Fuente común a todos los indicadores:**

- **Tablas:** `journal_entry_detail` ⋈ `journal_entry` ⋈ `accounting_account`.
- **Filtros:** `journal_entry.status = TRUE` (se excluyen los anulados), `accounting_account.active = TRUE`, código de 2 o más dígitos y `entry_date` entre `desde` y `hasta`, con ambos extremos incluidos.
- **Valores nulos:** NULL vale 0 y, sin movimientos, el resultado es 0,00.
- **Moneda y redondeo:** PEN, redondeo `ROUND_HALF_UP` a 2 decimales.
- **Referencia:** `lib/accounting/income-statement.ts` y `lib/services/income-statement.service.ts`.

| Indicador | Fórmula | Naturaleza / signo |
|---|---|---|
| Ingresos operativos (ingreso total de operaciones, actividades ordinarias) | 70 (excepto 709) − 709 − 74 | 70 acreedora (haber − debe); 709 y 74 deudoras (restan) |
| Costo de ventas | 69 | deudora (debe − haber) |
| Utilidad bruta | ingresos operativos − 69 | negativo = pérdida |
| Gastos de administración y ventas | 94 + 95 | **siempre 0: el plan no tiene 94 ni 95** |
| Utilidad operativa | utilidad bruta − (94 + 95) | |
| Otros ingresos y gastos | (75 + 76) − (65 + 66) | incluye la 659 |
| Diferencia de cambio neta | 776 − 676 | |
| Ingresos / gastos financieros | 77 (excepto 776) / 67 (excepto 676) | |
| Resultado antes de impuestos | operativa + otros + cambio + 77 − 67 | |
| Utilidad neta (resultado del ejercicio) | antes de impuestos − 88 | |
| Margen bruto / neto (%) | utilidad ÷ ingresos operativos × 100 | división entre 0 → «no calculable» |
| Elemento N (cuenta N, clase N) | Σ cuentas `N%` de 2 o más dígitos | naturaleza del elemento; las correctoras (709, 74) se saldan al revés |
| Cuenta NN y subcuentas | Σ cuentas `NN%` | jerarquía por prefijo (el seed guarda el padre de 701 como «7») |

## 2.2 Otros módulos

| Indicador | Fuente y fórmula | Filtros | Referencia |
|---|---|---|---|
| Facturación | `sales_invoice.total_amount` (con IGV); sin IGV = `subtotal`; IGV = `igv` | `issued_at`; `status = 'Issued'` | `app/api/sales/route.ts:165` |
| Cobros | `sales_payment.amount` por `paid_at` y `payment_type` | — | `postSaleJournalEntries` |
| Pendiente de cobro | factura − Σ pagos de esa factura (agregados antes del JOIN) > 0 | — | — |
| Compras con comprobante e IGV de compras | `purchase_invoice.total_amount` / `igv` / `subtotal` | `active = TRUE` | `purchases/invoices.ts` |
| Deuda con proveedores | factura − Σ `purchase_payment` > 0 | `active = TRUE` | `accounting-payables.service.ts:145` |
| Gastos operativos | `informal_purchase.amount_paid` | `purchase_type = 'OperatingExpense'`, `annulled = FALSE` | asiento 659 / 101 |
| Valor del inventario | Σ `current_stock × average_cost` | — | `PurchasesDashboard.tsx:145` |
| Costo promedio | ponderado móvil: (stock × promedio + cantidad × costo) ÷ nuevo stock | — | `purchase-order.ts:328` |
| Kardex | `inventory_movement`: salen Sale, TransformationOut y Shrinkage (cantidad positiva) | la venta descuenta stock al crear el pedido | `inventory-movement.ts:197` |
| Bajo mínimo | `current_stock < minimum_stock` | — | `app/api/products/route.ts` |
| Caja | `cash_movement` INCOME / EXPENSE; esperado = inicial + efectivo + ingresos − egresos; diferencia = contado − esperado | los ingresos manuales no generan asiento | `cash-sessions/[id]/close/route.ts:94` |
| Pedidos | importe = Σ `order_item.subtotal`; `order_type` Mesa / Llevar | sin `Cancelled` | `app/api/orders/route.ts` |

## 2.3 Inconsistencias del ERP

Son hallazgos que se informan como recomendaciones. No se modificaron.

1. **Elementos 2 a 6 del seed mal rotulados** («4 Ingresos» con hijos de pasivo, por ejemplo). En la base hay cuentas de prueba con `type` incoherente con su código: `709001 «Cuenta de activo de prueba del mes 7»` de tipo Activo cae en el elemento 7, y el ERP la clasifica como devolución 709. El chatbot lo detecta y lo informa (`type_inconsistencies`).
2. **`resolveAccountIds` crea cuentas faltantes** con un `type` adivinado («Ingreso» por defecto), lo que distorsiona el Dashboard.
3. **El costo de ventas se estima** como el 40 % del subtotal (`accounting-posting.service.ts:42`), no con el kardex.
4. **Sobrantes de caja** se registran en 701 y elevan las «ventas».
5. **El Libro Mayor incluye asientos anulados**, mientras que el Estado de Resultados los excluye.
6. **Existen las cuentas 70 y 701:** si ambas tienen movimientos, se suman (como en el ERP). El chatbot lo advierte.
7. **Movimientos en la cabecera de un elemento:** la cuenta «1», de un dígito, tiene movimientos directos. Las consultas por elemento la excluyen, igual que `isDetailAccount`, y lo advierten en la respuesta.
