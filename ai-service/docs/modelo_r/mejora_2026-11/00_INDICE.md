# Mejora de Modelo R, noviembre de 2026: informe e índice

## Resumen

**Problema de la revisión:**

- «¿Cuál es el ingreso total de operaciones?» devolvía el total **facturado**, un concepto equivocado.
- «¿Cuál es el total de ingresos de la cuenta número 7?» no se respondía: el sistema no reconocía la cuenta ni la jerarquía PCGE.

La causa era estructural: faltaban el concepto contable, la jerarquía de cuentas y un cálculo verificable. No era un fallo de QLoRA.

**Solución:** una ruta `metrica` determinista con las fórmulas del Estado de Resultados del ERP (70 − 709 − 74, etc.):

- Plantillas SQL validadas por el mismo validador y ejecutadas en solo lectura.
- Cálculo en `Decimal`.
- Notas sobre las limitaciones de los datos.
- Explicación con cifras verificadas.

A esto se suman la validación semántica (fan-out, `COALESCE` y filtros no-op), la pregunta saneada para el explicador, el período anual y una bitácora local. Todo va detrás de banderas, apagadas por defecto.

## Resultados

| Evaluación | Antes | Después (D) | Significancia |
|---|---|---|---|
| Preguntas contables del docente y variantes (9 con referencia) | 2/9 | **9/9** | — |
| Especializado reservado (50, sellado): exactitud de cifra | 52,1 % | **83,3 %** | p = 3,1·10⁻⁵ |
| Especializado reservado: contabilidad | 3/16 | **15/16** | — |
| Benchmark 350: EX | 48,0 % | 47,4 % | p = 0,89 (sin cambio) |
| Benchmark 350: VES | 49,3 | 48,2 | sin cambio |
| Benchmark 350: TS | 23,7 % | **32,0 %** | p < 0,001 (por `COALESCE`) |

**Atribución:**

- Las mejoras se deben al catálogo determinista y a las correcciones posteriores a la generación.
- **Nada se atribuye a QLoRA**: v1.7 es idéntico.
- El benchmark de 350 no contiene preguntas de indicadores contables; por eso EX no refleja la mejora contable.
- Las metas del 60 % y el 73 % **no se cumplen**. La palanca restante es la generación SQL (ver la propuesta v2.2).

## Entregables

| # | Entregable | Documento |
|---|---|---|
| 1 | Diagnóstico | `01_diagnostico_revision.md` |
| 2 | Inventario de indicadores y reglas | `02_inventario_reglas.md` y `knowledge/business_rules_v2.json` |
| 3 | Arquitectura | `03_arquitectura_y_cambios.md` §3.1 |
| 4 | Cambios implementados | `03_arquitectura_y_cambios.md` §3.2–3.3 |
| 5 | Pruebas antes y después | `04_pruebas_antes_despues.md` |
| 6 | Evaluación especializada | `06_evaluacion_especializada.md` (RAG: `05_rag.md`) |
| 7 | Comparación EX, VES y TS | `09_ex_ves_ts_350.md` |
| 8 | Latencia y recursos | `10_latencia_recursos.md` |
| 9 | Propuesta de reentrenamiento | `08_reentrenamiento.md` |
| 10 | Reversión | `07_reversion.md` |
| 11 | Estado de la integración con el ERP y MCP | `11_integracion_erp_mcp.md` |
| 12 | Limitaciones pendientes | `12_limitaciones.md` |

## Evidencias

**Carpeta:** `eval/sql/results/`

| Ruta | Contenido |
|---|---|
| `respaldo_pre_mejora_20261125/` | Respaldo, hashes y línea base |
| `mejora_2026-11/etapa1_reproduccion/` | Preguntas del docente, antes y después |
| `mejora_2026-11/ablacion_desarrollo/`, `ablacion_reservado/` | Configuraciones A–D, con McNemar en `comparacion_especializada_mcnemar.txt` |
| `mejora_2026-11/modelo_r_350_mejorado/` | Benchmark de 350 con EX, VES y TS |
| `mejora_2026-11/sensibilidad_fanout/` | Repetición de los 9 casos tras corregir `JOIN_FANOUT` |
| `mejora_2026-11/rag/` | Medición del RAG en local |

El conjunto especializado está en `eval/modelo_r_especializado/`, con el sello SHA-256 del reservado.

## Restricciones respetadas

- PostgreSQL de producción en solo lectura; no se modificaron datos.
- No se ampliaron permisos ni se quitaron controles.
- El SQL Gold no entra al modelo; el benchmark no se indexó en el RAG.
- El reservado se usó una sola vez por configuración, sin ajustes posteriores.
- v1.7 intacto; colección `erp_ai_rag_v1` intacta; no se escribió en Zilliz.
- Sin commits, push ni despliegues.
- Mismo modelo de OpenAI; coste dentro de lo autorizado.
