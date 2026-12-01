# Modelo R: definiciones de negocio y configuración final (2026-11-30)

## 1. Definiciones empresariales definitivas

| Magnitud | Definición | Datos que usa Modelo R |
|---|---|---|
| **Ventas realizadas** (lo vendido) | Pedidos **cerrados** | `order_item` de `sales_order.status = 'Closed'`, por `ordered_at` |
| **Pedidos registrados** (importes de pedidos) | Pedidos **no cancelados** | `sales_order.status <> 'Cancelled'` |
| **Pedidos pendientes** | Ni cerrados ni cancelados | `status NOT IN ('Closed', 'Cancelled')`, el filtro «activos» del ERP |
| **Facturación** | Comprobantes **emitidos**, incluida la facturación parcial válida | `sales_invoice.status = 'Issued'`, por `issued_at`; cada comprobante parcial cuenta por su importe |
| **Cobros** | Pagos efectivamente registrados | `sales_payment.amount`, por `paid_at` |
| **Ingresos contables** | Definiciones contables verificadas del ERP | Ingresos operativos = 70 − 709 − 74 de asientos registrados (catálogo de métricas) |
| **Saldos consolidados** | Jerarquía real del catálogo de cuentas | La cuenta y sus descendientes por `parent_id`, como el Libro Mayor (`app/api/general-ledger/route.ts`); «solo la cuenta X» = movimientos directos |

**Dónde están implementadas:**
- `sqlgen/robust.py`: `order_state_intent` y `apply_order_state`;
- `metrics/catalog.py` y `metrics/accounting.py`: jerarquía;
- conocimiento del intérprete v2.1.2: `dist_venta_pedido_factura_cobro`, `dist_kardex_vendido` y `conta_jerarquia_cuentas`.

**Lo que no se modificó:** el catálogo contable y las funcionalidades del ERP.

## 2. Diferencias esperables (documentadas, no corregidas)

1. **Facturación parcial.** En `develop` un pedido puede facturarse en varias partes (`order_item.billed_quantity`, `sales_invoice_item`) y solo pasa a `Closed` cuando está completamente facturado.
   - La **facturación** incluye cada comprobante parcial en su fecha de emisión.
   - Las **ventas realizadas** solo cuentan el pedido cuando se cierra.
   - Mientras haya pedidos parcialmente facturados, la facturación de un período puede ser **mayor** que lo vendido en él, y lo vendido aparecerá completo en el período del pedido una vez cerrado.
2. **Fechas.**
   - Lo vendido se fecha por el pedido (`ordered_at`).
   - La facturación, por la emisión (`issued_at`).
   - Los cobros, por el pago (`paid_at`).
   - Un pedido de fin de mes facturado o cobrado al mes siguiente aparece en meses distintos según la magnitud. En los datos se observaron comprobantes emitidos un día distinto al de su pedido.
3. **Jerarquía contable:**
   - El Libro Mayor del ERP consolida por el árbol `parent_id`. En el catálogo, la 101 cuelga de «1» (no de «10») y algunas cuentas, como la 4017, cuelgan del elemento y no de la cuenta de 3 dígitos. Modelo R sigue el árbol para los códigos de 3 o más dígitos (4017 no entra en 401) y el prefijo del PCGE para los de 1-2 dígitos, que en el árbol no tienen hijos.
   - Hay cuentas de prueba sin padre (401001, 409001, 509001, 609001) que no forman parte de ningún subárbol.
   - El Libro Mayor del ERP no filtra el estado del asiento y muestra el saldo corrido como debe − haber. Modelo R usa solo asientos registrados y el signo según la naturaleza: deudoras debe − haber, acreedoras haber − debe.

## 3. Configuración final

**Perfiles** (fuente única: `scripts/perf/perfiles_modelo_r.json`):
- `estable`: valor **por defecto** de `iniciar_ai_service.ps1` y `presentacion.ps1`. Ninguna bandera de Modelo R.
- `final`: las banderas de abajo. Ambos perfiles borran del proceso cualquier bandera heredada, los experimentos (`AI_RAG_CORPUS`, `AI_RAG_SQL_K`, `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`) y las opciones de evaluación (`AI_EVAL_LLM_REPLAY`, `AI_EVAL_LLM_REPLAY_WRITE`, `AI_EVAL_LLM_REPLAY_STRICT`, `AI_TRACE_FILE`).

| Componente (orden de activación) | Banderas |
|---|---|
| `contable` | `AI_METRICS_CATALOG=1`, `AI_PERIOD_YEAR=1`, `AI_SEMANTIC_REPAIR=1`, `AI_EXPLAIN_CONTEXT=1` |
| `interprete` | `AI_RAG_INTERPRETER=v21_familias` |
| `integral` | `AI_INTEGRAL=proyeccion,cuentas` |
| `compuestas` | `AI_COMPOSITE=2`, `AI_PERIOD_RANGES=1` |
| `robustez` | `AI_ROBUST=claves,estados,sin_movimientos,metricas,empates` |
| `definiciones` | Se añade a `AI_ROBUST`: `pedidos,inventario,jerarquia,periodos,pronosticos` |

Valor final de `AI_ROBUST`: `claves,estados,sin_movimientos,metricas,empates,pedidos,inventario,jerarquia,periodos,pronosticos`.

| Opción de `definiciones` | Qué hace |
|---|---|
| `pedidos` | Ventas realizadas (`Closed`), pedidos registrados (sin `Cancelled`) o pendientes según la pregunta; sustituye un filtro de estado del pedido que la contradiga |
| `inventario` | Las preguntas sobre salidas o entradas del kardex usan `inventory_movement`, no los pedidos |
| `jerarquia` | Saldo consolidado con las divisionarias, divisionaria específica o movimientos directos |
| `periodos` | El SQL no puede usar fechas fuera del período que dice la respuesta |
| `pronosticos` | No presenta predicciones: no hay una metodología verificable |

**RAG y Milvus:**
- `AI_RAG_MODE=milvus` exige `AI_RAG_MILVUS_COLLECTION` y `AI_RAG_REMOTE_CORPUS_SHA256` explícitas. No hay colección por defecto.
- La colección vigente es `erp_ai_rag_v2`.
- El corpus del intérprete es local (v2.1.2).
