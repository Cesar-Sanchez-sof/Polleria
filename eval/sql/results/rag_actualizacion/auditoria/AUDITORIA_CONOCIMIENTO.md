# Auditoría del conocimiento RAG frente al ERP actual (2026-11-26)

## Fuentes comparadas

- **Esquema:** `prisma/schema.prisma` (19 migraciones; la última, `20261028120000`).
- **PostgreSQL real**, en solo lectura y solo catálogo: columnas, FK de `pg_constraint` y valores de `pg_enum` de las 25 tablas autorizadas.
- **Configuración del asistente:** `allowlist.readonly_erp.json`, `erp_modules_v1.json` y `business_rules_v2.json`.
- **Servicios del ERP** citados por cada documento.

**Herramienta:** `ai-service/src/ai_service/knowledge/sync.py` y `scripts/rag/sincronizar_conocimiento.py`. Informes JSON en esta carpeta.

## Base estructural: el catálogo de módulos está vigente

- Las 34 FK reales entre tablas autorizadas coinciden 1:1 con las relaciones del catálogo.
- Los 10 enums (`product.type`, `inventory_movement.movement_type`, `purchase_order.status`…) coinciden exactamente.
- Ninguna columna autorizada falta en PostgreSQL.

## Corpus v1 (`erp_ai_rag_v1`, 18 fragmentos): desactualizado y de cobertura reducida

| Hallazgo | Detalle | Gravedad |
|---|---|---|
| Cobertura | 4 de 25 tablas autorizadas (solo contabilidad). Sin ventas, compras, inventario, caja ni pedidos. | Alta |
| Columnas no autorizadas descritas | 11: `journal_entry.responsible`, `payroll_id`, `observation`, `accounting_period.userId`, `closed_by_id`, `created_at`/`updated_at`… Solo son nombres, no datos, pero el corpus no debería describirlas. | Media |
| Contradicción | `rule:naturaleza-saldo` clasifica la naturaleza por `type`. La definición canónica (Estado de Resultados) usa el código PCGE, con 709 y 74 como cuentas correctoras. | Alta |
| Obsoleto | El glosario de `journal_entry.status` dice «criterio de anulados pendiente, P-4», pero P-4 está resuelto: `status = TRUE` significa registrado. | Media |
| Obsoleto | Las relaciones con `sales_invoice` y `purchase_invoice` figuran como tablas «no incluidas», pero hoy están autorizadas. | Media |
| Inexacto | `rule:asiento-periodo`: los asientos manuales rechazan los períodos `CLOSED` (`app/api/journal-entries/route.ts` L453-L463), pero los automáticos (`ensureOpenPeriod`, `accounting-posting.service.ts` L145-L170) no comprueban el estado. | Media |
| Vigente | `rule:partida-doble` (`route.ts` L425-L431), `metric:total-debe`, `metric:total-haber`, `metric:asiento-registrado`. | — |
| Esquema | `erp_schema_metadata.json` coincide con el Prisma actual (SHA `5e471d76`). | — |

## Corpus v2 (55 documentos): vigente, con 2 documentos inexactos y huecos

| Hallazgo | Detalle |
|---|---|
| Validación | 0 columnas no autorizadas o inexistentes; 25 de 25 tablas cubiertas. |
| Inexacto | `inv_kardex` decía que todas las cantidades son positivas. Según `inventory-movement.ts` L207-L221, `Adjustment` e `InformalPurchase` se guardan con signo (anulaciones y ajustes negativos); los datos lo confirman con negativos en ambos tipos. |
| Inexacto | `inv_merma`: `unit_cost` puede ser NULL (ajustes sin costo, `product.ts` L135-L165). |
| Riesgo | Los 5 ejemplos SQL indujeron agregaciones no pedidas en XiYanSQL (reservado RAG v2, RAG-015). |
| Huecos | `journal_entry.purchase_invoice_id`, `transformation_id` y `period_id`; orígenes de `inventory_movement`; semántica de `Adjustment`; compras menores de inventario. |
| Faltaba de v1 | Partida doble, y distinguir `type` del código PCGE. |
| Error previo corregido | La regla de stock bajo pasó de `<` a `<=` (`PurchasesDashboard.tsx` L143). |

## Corpus v2.1 (69 documentos; `knowledge/rag_v21_knowledge.json`)

- **Conserva los 55 documentos de v2:** corrige 2 y restringe los 5 ejemplos al intérprete (`destinos`).
- **Añade 14 documentos:** 3 relaciones contables, período del asiento, partida doble, tipo frente a código, origen de los movimientos del kardex, ajustes, compras menores de inventario y 6 distinciones de conceptos (ingresos, facturación y cobros; cantidad e importe; precio y costo; stock y valor; saldo y movimientos; promedio y total).
- **Validación:** 0 problemas y los archivos citados existen.
- **Manifiesto de línea base:** `knowledge/manifiestos/v21.json`. El de v1 está en `manifiestos/v1.json`.

## Milvus y Zilliz (solo lectura)

| Colección | Contenido |
|---|---|
| `erp_ai_rag_v1`, funcional | 18 ids iguales al corpus v1 local. La huella aprobada `0a52719a…` coincide con el texto local, pero los vectores de los fragmentos de esquema llevan la versión `fcbda3c6`, anterior a la actual `5e471d76`: están algo desfasados respecto del texto que se devuelve. |
| `erp_ai_rag_v2` | No es un corpus v2: tiene los mismos 18 ids de v1, con vectores de la versión de esquema actual `5e471d76`. Su nombre induce a error. No se tocó. |

## Mecanismo de sincronización

```
set PYTHONPATH=src
python scripts\rag\sincronizar_conocimiento.py --corpus v21 --pg --informe diferencias.json   # compara con el manifiesto
python scripts\rag\sincronizar_conocimiento.py --corpus v21 --pg --generar                    # nueva línea base tras revisar
```

**Detecta** cambios de:

- Modelo Prisma por tabla autorizada.
- Columnas reales, FK y valores de enum.
- Columnas no autorizadas (solo un hash, sin nombres).
- Allowlist, catálogo de módulos y reglas.
- Cada archivo del ERP citado.

**Lista** los documentos afectados, para una actualización incremental, y valida que cada documento nombre solo tablas y columnas autorizadas y existentes.

**No indexa** datos personales ni valores transaccionales.
