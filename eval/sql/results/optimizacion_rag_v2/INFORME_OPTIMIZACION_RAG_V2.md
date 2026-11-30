# Optimización del RAG de Modelo R (v2): informe

**Fecha:** 2026-11-25.

**Restricciones cumplidas:**

- No se entrenó nada y QLoRA v1.7 no cambió.
- Modelo base, modelo de OpenAI y configuración de inferencia sin cambios.
- PostgreSQL solo en lectura.
- Sin commits, push ni despliegues.
- `erp_ai_rag_v1` intacta.

## Resumen

- **Recuperación:** el RAG v2 recupera mucho mejor el conocimiento que necesita XiYanSQL.
  - Recall@5 pasa de casi 0 (el corpus v1 solo cubre 4 tablas contables) a 0,86 con el plan real.
  - MRR 0,86 y nDCG@5 0,81.
- **Generación SQL:** ese contexto **no mejora la exactitud de ejecución**.
  - Desarrollo: 23/29 tanto con v1 como con v2, si se admite el orden de columnas.
  - Reservado sellado: 16/26 frente a 16/26 (EX_tol); en EX estricto, 16 frente a 15. McNemar p = 1.
  - En el reservado, v2 corrige 2 casos de proyección y estropea otros 2.
- **Recomendación:** mantener `AI_RAG_CORPUS=v1` (valor por defecto). El código v2 queda implementado, probado y desactivado.
- **Benchmark de 350 y Zilliz:** como no hubo una configuración favorable, no se repitió el benchmark (sin gasto) ni se creó `erp_ai_rag_v2_exp`.

## 1. Estado inicial del RAG

| Elemento | Situación encontrada |
|---|---|
| Colección Milvus/Zilliz | `erp_ai_rag_v1`: 18 vectores E5 `multilingual-e5-small`, 384 dimensiones, coseno. Contiene 4 tablas contables, 7 relaciones, reglas, 4 métricas y 2 ejemplos. Zilliz solo guarda vectores e ids; el texto sale siempre del corpus local aprobado (huella SHA-256). |
| Recuperación | Híbrida, léxica (hashing) + E5 ONNX en CPU, fusión RRF (c = 60, profundidad 20), top-k = 5 (`TOP_K`). Se lanza en paralelo con `AI_PERF_OPT`. |
| Ruta de saldo (cuenta ≥ 3 dígitos) | **Única ruta donde llegan los fragmentos de Milvus.** Con `EvidenceBuilder` pasan a lo sumo 2 relaciones, con un tope de 600 caracteres. |
| Ruta de familia (entrenada) | **No usa RAG**: usa la evidencia fija del ejemplo de entrenamiento. |
| Ruta libre (ampliada) | **Recibe `fragments=[]`.** Un RAG local de 25 fragmentos (uno por tabla) solo completa las tablas cuando el intérprete no da ninguna. La evidencia son descripciones y notas de las tablas, cortadas a 700 caracteres. |
| Límite real de entrada | El servidor exige `tokens_prompt + 256 ≤ 1 024`, es decir, 768 tokens de prompt. Además el texto está limitado a 3 000 caracteres. |
| Uso real (742 generaciones registradas) | Tokens de prompt: p50 490, p95 686, **máximo 766**. Pico de VRAM: 5,47 GiB. |
| Flags | `AI_RAG_MODE` (lexico, semantico, milvus), `AI_RAG_MILVUS_COLLECTION` y `AI_RAG_REMOTE_CORPUS_SHA256`. **`AI_RAG_CORPUS` no existía**: se creó en esta intervención. |

**Origen de los 117 fallos por «columnas distintas» del benchmark de 350:**

- En los 117 casos el SQL devuelve **más** columnas que el Gold, casi siempre `id` y nombre. En 89 de ellos el resultado Gold está contenido en la respuesta.
- **63 de los 117 vienen de la ruta de familia**, que no usa RAG y tiene una forma de salida fija. Solo 54 pasan por la ruta libre.
- Por tanto, el RAG solo puede influir, como mucho, en el 46 % de ese problema.

## 2. Mejoras que ya estaban implementadas (no se rehicieron)

- `knowledge/business_rules_v2.json`: 20 reglas verificadas.
- PCGE y catálogo de métricas determinista (`AI_METRICS_CATALOG`).
- Validación semántica (`AI_SEMANTIC_REPAIR`), contexto de la explicación y bitácora `AI_TRACE_FILE`.
- Medición local previa v1 frente a v2 (`mejora_2026-11/rag`): solo recuperación y sin integrarla al prompt.

## 3. Problemas identificados

1. El conocimiento recuperado de Milvus no llegaba a la ruta libre ni a la de familia.
2. No había presupuesto en tokens: el prompt más largo ya rozaba el límite (766 de 768).
3. La regla «stock bajo» de `business_rules_v2.json` decía `<`, pero el ERP usa `<=` (`PurchasesDashboard.tsx` L143, `app/purchases/page.tsx` L40). **Corregida.**
4. `order_item.dish_status` es texto libre con valores `Pending`, `Received`, `Served` y `Delivered`, que el catálogo no documentaba. Al estado de pedido le faltaba `Ready`. Ambos se documentaron en v2.
5. El corpus de evaluación y el de conocimiento son del mismo autor. Se midió su similitud (sección 5) y se informa.
6. Sin interpretaciones grabadas, comparar configuraciones mezclaba la variabilidad del intérprete con el efecto del RAG. Se resolvió con `AI_EVAL_LLM_REPLAY`.

## 4. Corpus final y cobertura

**Archivo:** `ai-service/knowledge/rag_v2_sql_knowledge.json` (versión `rag-v2-sql-2026-11-25`), con 55 documentos.

- **Campos por documento:**
  - Tipo y metadatos: módulos, tablas, operaciones, conceptos, fuente verificable (archivo del ERP, prisma o regla v2) y versión.
  - `texto`, en español, para recuperar.
  - `evidencia`, en inglés, para el prompt: media de 138 caracteres (unos 32 tokens) y máximo de 290.

**Por tipo:**

| Tipo | Documentos |
|---|---|
| Relación | 13 |
| Patrón SQL | 10 |
| Regla | 8 |
| Indicador | 5 |
| Ejemplo | 5 |
| Estado | 4 |
| Restricción | 3 |
| Fórmula | 3 |
| Sinónimo | 3 |
| Jerarquía | 1 |

**Por módulo:**

| Módulo | Documentos |
|---|---|
| Ventas y pedidos | 15 |
| Compras | 12 |
| Productos | 8 |
| Contabilidad | 6 |
| Inventario | 5 |
| Caja | 4 |
| Proveedores | 2 |
| SQL general | 14 |

**Tablas:** las 25 tablas autorizadas. Las pruebas verifican que cada documento nombra solo tablas de la allowlist y columnas existentes.

**Fragmentación:** un concepto por documento. Una fórmula nunca se separa de sus condiciones, y en el prompt solo entran documentos completos.

**Exclusiones:** el corpus no incluye preguntas ni SQL del benchmark, valores transaccionales ni datos restringidos.

## 5. Recuperación v1 frente a v2 (local, sin API)

**Fuente:** `recuperacion/medicion_local.json`.

**Método:**

- 55 preguntas de `eval/modelo_r_rag_v2`; las cifras de la tabla corresponden a desarrollo (29).
- Relevancia etiquetada a mano por pregunta.
- La cobertura se mide sobre el texto de los 5 recuperados, así que es comparable entre corpus.
- Tokens contados con el tokenizer real de XiYanSQL.

| Corpus / recuperador | Tablas | Columnas | Relaciones | Reglas | R@3 | R@5 | P@5 | MRR | nDCG@5 | Tokens al prompt | ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 Milvus, léxico | 0,21 | 0,38 | 0,39 | — | — | — | — | — | — | 260 | 0,9 |
| v1 Milvus, híbrido | 0,20 | 0,31 | 0,39 | — | — | — | — | — | — | 255 | 8 |
| v1 módulos (ruta libre), híbrido | 0,90 | 0,93 | 0,61 | — | — | — | — | — | — | 377 | 11 |
| v2, léxico | 0,74 | 0,64 | 0,22 | 0,63 | 0,38 | 0,42 | 0,13 | 0,45 | 0,37 | 156 | 3 |
| v2, híbrido | 0,91 | 0,80 | 0,50 | 0,88 | 0,49 | 0,61 | 0,21 | 0,67 | 0,55 | 166 | 13 |
| **v2, plan (tablas y operación de referencia)** | 0,81 | 0,61 | 0,50 | 0,80 | 0,59 | **0,71** | 0,26 | **0,73** | **0,65** | 154 | 14 |
| v2, plan con prioridad por tipo | 0,83 | 0,61 | 0,39 | 0,65 | 0,01 | 0,49 | 0,16 | 0,21 | 0,24 | 174 | 15 |
| **v2, plan real (corrida C, 25 casos de ruta libre)** | 0,78 | 0,64 | 0,50 | 0,82 | **0,81** | **0,86** | 0,30 | **0,86** | **0,81** | 119 | < 1 |

**Plan real por módulo:**

| Módulo | Recall@5 | MRR |
|---|---|---|
| Pedidos | 1,0 | 1,0 |
| Inventario | 0,94 | 0,92 |
| Compras | 0,90 | 0,80 |
| Ventas | 0,89 | 0,83 |
| Contabilidad | 0,89 | 1,0 |
| Caja | 0,33 | 0,50 (3 casos) |

**Contaminación:**

- **Frente al benchmark:** la similitud SQL máxima de los ejemplos del corpus con el Gold de 350 es 0,60, y ningún texto supera 0,6 de similitud con las 350 preguntas.
- **Frente a las referencias del conjunto propio:**
  - Un ejemplo se parece a un caso de desarrollo (similitud 0,79).
  - Dos ejemplos se parecen a casos reservados (similitud 0,65).
  - Precisamente uno de ellos (`ej_promedio_pedido`) **perjudicó** un caso reservado (RAG-015).

## 6. Configuración híbrida seleccionada

**Recuperación:** híbrida léxica + E5 (RRF) **subordinada al plan**, modo `plan`.

- Solo entran documentos cuyas tablas están todas en el prompt.
- Los documentos generales de SQL entran solo si su operación coincide con la del plan.
- Se respeta el orden de la recuperación y se eliminan duplicados.

**Integración en el prompt:**

- Se añade el contexto **después** de la evidencia v1, que queda idéntica, y nunca la desplaza.
- Solo entran documentos completos, dentro de un presupuesto en tokens: `107 + 0,56·solicitud + 0,30·esquema` caracteres, calibrado con 29 prompts reales (error máximo +36, margen de 48 tokens, límite de 768).
- Si aun así aparece `PROMPT_TOO_LONG`, el reintento quita primero el contexto y no una tabla.

**Valor de k:** en desarrollo, k = 2, 4 y 6 empataron en EX. Se eligió **k = 2** por costo.

**Descartados:**

| Variante | Motivo |
|---|---|
| Prioridad por tipo (`plan_prio`) | Peor recuperación y peor EX (21/29) |
| Top-k sin filtros (`v2_naive`) | Sin ventaja |
| Reranker | No se incorporó: la recuperación ya es alta (MRR 0,86) y el cuello de botella no está ahí |

## 7. Generación SQL, antes y después (comparación controlada)

**Condiciones constantes:** mismo XiYanSQL v1.7, OpenAI, banderas D, preguntas, referencias y validadores.

**Interpretaciones:**

- Grabadas con `AI_EVAL_LLM_REPLAY`: la configuración A las graba y las demás las reproducen.
- Control: A2, que es A reproducida, da **0 SQL distintos** frente a A.

**Conjunto:** `eval/modelo_r_rag_v2`, ruta libre. 55 preguntas nuevas: 15 descartadas por contaminación, sin datos o empate; 29 de desarrollo y 26 reservadas, selladas con SHA-256 y verificadas antes de usarse.

### Desarrollo (29; 25 por ruta libre y 4 por familia)

| Config. | EX | EX_tol | EX con columnas permutables | Columnas OK | Tablas | Filtros | Agregación | Rechazos | Reintentos | Tokens medios | p50 / p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A2 (v1) | 23 | 23 | 23 | 24 | 26 | 25 | 29 | 0 | 2 | 493 | 4 536 / 6 894 |
| B (v2 sin filtros, k = 4) | 22 | 22 | 23 | 24 | 26 | 24 | 28 | 1 | 2 | 516 | 4 540 / 7 102 |
| C (v2 plan, k = 4) | 22 | 22 | 23 | 24 | 26 | 24 | 27 | 1 | 2 | 570 | 4 761 / 7 221 |
| **C2 (v2 plan, k = 2)** | 22 | 22 | 23 | 24 | 26 | 24 | 28 | 1 | 2 | 531 | 4 550 / 6 684 |
| C6 (v2 plan, k = 6) | 22 | 22 | 23 | 24 | 26 | 24 | 27 | 1 | 2 | 604 | 4 768 / 7 047 |
| P (prioridad por tipo) | 21 | 21 | 21 | 22 | 26 | 24 | 25 | 1 | 5 | 586 | 5 042 / 12 130 |

La única diferencia entre A y v2 (RAG-024) son las mismas cifras con las columnas en otro orden.

### Reservado (26; una sola ejecución por configuración)

| Config. | EX | EX_tol | Permutables | Columnas OK | Tablas | Filtros | Agregación | Fidelidad | Rechazos | Reintentos | Tokens | p50 (ms)* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A (v1) | **16** | 16 | 16 | 20 | 23 | 23 | 25 | 24 | 1 | 3 | 510 | 10 313 |
| C2 (v2) | 15 | 16 | 16 | 21 | 22 | 22 | 23 | 23 | 2 | 4 | 555 | 5 668 |

\* La latencia de A incluye las llamadas reales a OpenAI porque grabó las interpretaciones; la de C2 las reproduce. La latencia comparable es la de desarrollo, A2 frente a C2: **+14 ms en p50 y +38 tokens de media**.

**McNemar por caso:** EX: 2 mejoran y 3 empeoran (p = 1,0). EX con columnas permutables: 2 y 2 (p = 1,0).

**Qué hizo el contexto en el reservado** (diagnóstico, sin ajustar nada):

| Caso | Efecto | Detalle |
|---|---|---|
| RAG-041, RAG-058 | ✔ corrige | Quita columnas `id` sobrantes con `sql_nombre_no_id`: justo el patrón del problema de columnas. |
| RAG-019 | = | Mismo valor redondeado a 2 decimales (66,69) por el `ROUND` del ejemplo; falla solo en EX estricto. |
| RAG-015 | ✘ empeora | Se recuperó el ejemplo «promedio por pedido» para una pregunta de total; el modelo calculó un promedio. |
| RAG-067 | ✘ empeora | El nuevo SQL usó una función prohibida (`FORBIDDEN_FUNCTION`) y se rechazó. |

## 8. Impacto por aspecto

- **Columnas:** +1 en el reservado (20 → 21) y sin cambio en desarrollo. Las restricciones de proyección ayudan cuando entran, pero solo afectan a la ruta libre. **La mayoría de los fallos de columnas del benchmark (63 de 117) están en la ruta de familia, fuera del alcance del RAG.**
- **JOIN y tablas:** sin mejora (26 → 26 en desarrollo; 23 → 22 en el reservado). Las tablas las fija el intérprete antes del RAG.
- **Filtros:** −1 en ambos conjuntos.
- **Agregación:** −1 y −2. Es el efecto negativo de los ejemplos, que inducen una agregación no pedida.
- **Recuperación frente a generación:** una mejora grande de Recall@5 (0,86) **no produjo** mejora de EX. XiYanSQL v1.7 se entrenó con evidencia breve (contrato json_v10) y no aprovecha de forma fiable conocimiento adicional en el prompt.

## 9. Latencia y recursos

| Recurso | Valor |
|---|---|
| Selección del contexto | 0–1 ms con el E5 ya cargado. Recuperación híbrida local: 13–14 ms por consulta (CPU). |
| Tokens de prompt | +38 (C2) a +111 (C6) de media. El máximo siguió en 731 (desarrollo) y 704 (reservado), sin ningún `PROMPT_TOO_LONG`. |
| Latencia | Desarrollo, p50: 4 536 ms (A2) frente a 4 550 ms (C2). |
| GPU | Sin cambios de configuración de inferencia; pico de VRAM de 5,44–5,47 GiB. |
| Memoria del servicio | Un índice local adicional de 55 documentos con el mismo E5 compartido. |

## 10. Zilliz Cloud

**Inspección en solo lectura:** `zilliz_estado.json`.

- `erp_ai_rag_v1`: 18 vectores, intacta.
- Ya existía una colección `erp_ai_rag_v2` con 18 vectores; no la creó esta intervención y no se tocó.

**Límites publicados del plan Free:** 5 colecciones, 5 GB y 2,5 M de vCU al mes, sin cargo publicado por colección. Una colección `erp_ai_rag_v2_exp` (55 × 384) ocuparía unos 85 KB.

**No se creó `erp_ai_rag_v2_exp`:**

- La fase 10 la condiciona a un beneficio medible, que no se demostró.
- La API no confirma si el clúster es Free o Serverless de pago.
- El RAG v2 funciona en memoria local y no necesita Zilliz.

## 11. Archivos modificados y nuevos

**Nuevos:**

- `knowledge/rag_v2_sql_knowledge.json`
- `src/ai_service/retrieval/sql_context.py`
- `src/ai_service/perf/replay.py`
- `tests/test_rag_v2.py`
- `scripts/eval/evaluar_rag_v2.py`
- `scripts/eval/medir_rag_v2_sql.py`
- `scripts/eval/ablacion_rag_v2.ps1`
- `eval/modelo_r_rag_v2/`: constructor, conjunto, particiones, sello y control de contaminación.
- Esta carpeta de resultados.

**Modificados**, todos reversibles y sin efecto con los valores por defecto:

| Archivo | Cambio |
|---|---|
| `config/settings.py` | `AI_RAG_CORPUS` (v1 por defecto, v2, v2_naive, v2_prio), `AI_RAG_SQL_K` (1–12) y `AI_EVAL_LLM_REPLAY` (solo con `AI_SERVICE_EVAL_MODE=1`). |
| `assembly.py` | Selector v2, `versiones["rag_sql"]` y cachés de reproducción. |
| `orchestrator/ports.py` | `ContextDoc` y `QueryPlan.contexto`. |
| `orchestrator/pipeline.py` | Selección en la ruta libre; ante `PROMPT_TOO_LONG` se quita primero el contexto; `PipelineOutcome.prompt`. |
| `orchestrator/diagnostics.py` | `TraceRecorder.prompt`. |
| `sqlgen/generator.py` | Presupuesto en tokens y composición del prompt de las rutas libre, familia y saldo en la bitácora. |
| `sqlgen/modules.py` | `evidence(..., context, limit)`: la evidencia v1 queda idéntica y el contexto se añade completo. |
| `audit/trace_file.py` | `prompt_sql` y `tokens_sql` (solo bitácora local; el contrato `Diagnostic` no cambia). |
| `knowledge/business_rules_v2.json` | Stock bajo `<=`. |

## 12. Pruebas de regresión

- **Suite completa:** **654 passed**, 6 skipped. Había 640; se añadieron 14 pruebas en `test_rag_v2.py`. Incluye:
  - Pruebas de MCP (`test_mcp_*`).
  - Ruta de métricas determinista y preguntas contables (`test_metric_route`, `test_metrics_accounting`).
  - Validación semántica, seguridad y allowlist.
- **Con las banderas por defecto:**
  - La evidencia v1 es idéntica (`test_without_context_evidence_is_unchanged`).
  - El prompt v1 no trae contexto v2.
  - Las rutas deterministas no se tocaron.
- **Contrato con el ERP:** `contract.ts` acepta la clave nueva `versiones.rag_sql`, porque no valida `versiones` clave por clave. `Diagnostic` no cambió.
- **Lotes reales:** no se repitieron las preguntas del docente ni el conjunto especializado, porque la configuración por defecto no cambió (v1). Habría que repetirlos si en el futuro se activara v2.

## 13. Costos

- **OpenAI:** 113 llamadas reales (interpretaciones y explicaciones nuevas de las corridas A de desarrollo y reservado, más algunas explicaciones). Todas las demás configuraciones usaron salidas grabadas. Coste estimado: menos de **US$ 0,05** con las tarifas configuradas (0,00011 y 0,00055 por cada 1 000 tokens).
- **Otros recursos:** Zilliz US$ 0 (solo lectura), GPU local y benchmark de 350 no ejecutado (US$ 0).

## 14. Reversión

1. **Inmediata:** `AI_RAG_CORPUS` sin definir o igual a `v1` (es el valor por defecto). `AI_RAG_SQL_K` no tiene efecto con v1, y `AI_EVAL_LLM_REPLAY` solo existe en evaluación.
2. **Código:** borrar los archivos nuevos y revertir los cambios listados en la sección 11. Con v1 no tienen efecto.
3. **Zilliz:** no hay nada que revertir. `erp_ai_rag_v1` sigue siendo la colección funcional.

## 15. Recomendación

1. **Producción:** mantener **`AI_RAG_CORPUS=v1`**. El RAG v2 no demostró mejora de la generación SQL en el conjunto reservado, y activarlo añadiría tokens y riesgo (ejemplos que inducen agregaciones no pedidas) sin beneficio neto.
2. **Lo que sí funcionó y conviene conservar:**
   - La medición de la composición del prompt y de los tokens (bitácora).
   - La reproducción de interpretaciones para evaluar componentes de forma aislada y barata.
   - El conjunto `eval/modelo_r_rag_v2`.
   - La corrección de la regla de stock bajo.
3. **Si se quiere seguir con el RAG** (experimento siguiente, con un desarrollo nuevo y no con este reservado): v2 **sin ejemplos** y solo con restricciones de proyección y relaciones. Son los únicos tipos que corrigieron casos.
4. **El problema de columnas es sobre todo estructural:**
   - 63 de 117 casos están en la ruta de familia, con forma de salida fija.
   - El resto se debe a que XiYanSQL v1.7 añade `id` y nombre por hábito de entrenamiento.
   - La palanca con más potencial es la propuesta de reentrenamiento **v2.2** (disciplina de proyección, en `08_reentrenamiento.md`), que requiere autorización, o revisar la proyección de las familias entrenadas.
   - El RAG, con este adaptador, no basta.
