# Evaluación de 350 casos con la estrategia D y configuración recomendada

**Fecha:** 2026-11-26.
**Carpeta de evidencias:** `modelo_r_350_estrategia_D/`.

## 1. Qué se ejecutó

| Elemento | Valor |
|---|---|
| Benchmark | 350 casos congelados (commit `245c50ad`). Entrada `cb16d732…`; benchmark `171879872881…` (mismos hashes que las corridas anteriores). |
| Modelo SQL | XiYanSQL-QwenCoder-7B-2504 + QLoRA v1.7 (`xiyansql_v17_json_v10_balanced_full`), sin cambios. Perfil estable: 1 024 tokens totales, es decir, 768 de entrada. |
| Intérprete y explicador | `gpt-6-luna` con esfuerzo `low` (sin cambios). |
| Banderas | Base estable: `AI_METRICS_CATALOG`, `AI_PERIOD_YEAR`, `AI_SEMANTIC_REPAIR`, `AI_EXPLAIN_CONTEXT`.<br>Estrategia D: `AI_RAG_INTERPRETER=v21_familias`, que usa el corpus v2.1 y las fichas de familia en la misma llamada de interpretación.<br>Sin `AI_RAG_CORPUS` (v1), sin reproducción y sin tokens experimentales. |
| Base de datos | Neon en solo lectura (`transaction_read_only=on`, usuario `xiyansql_readonly`). LSN `0/2CDD3DF0` → `0/2CDE1A48`. |
| Criterios | Los mismos que en las corridas anteriores: EX (`comparar_modelo_r_60`), VES/R-VES (`ves_erp`), TS (suite congelada, sha `415d3147…`). El Gold se ejecutó **después** de la corrida y no se entregó al modelo. |
| Réplica para VES/TS | PostgreSQL 16 embebido en WSL. El Gold de la réplica es **idéntico al de Neon en 350/350 casos**. |

Durante la corrida no se hizo ninguna otra modificación. La ejecución tardó 79 minutos, sin abortos.

## 2. Resultados globales

| Indicador | 17-11 | 25-11 | mejora (25-11) | **D (26-11)** |
|---|---|---|---|---|
| **EX** | 48,0 % | 44,6 % | 47,4 % | **63,7 %** (223/350) |
| **VES** | 49,28 | 45,64 | 48,20 | **64,95** |
| **R-VES** | 46,81 | 43,19 | 45,63 | **61,11** |
| **TS** | 23,7 % | 20,9 % | 32,0 % | **40,6 %** (142/350) |
| Incorrectos | 160 | 164 | 157 | 101 |
| Errores o rechazos | 22 | 30 | 27 | 26 |
| Reintentos | 23 | 29 | 32 | 20 |
| Latencia del chatbot p50 / p95 (ms) | 12 898 / 16 962 | 11 562 / 16 923 | 10 956 / 15 554 | 13 076 / 19 205 |

**Significación (McNemar exacto sobre EX por caso):**

| Comparación de D con… | Casos que mejoran | Casos que empeoran | p |
|---|---|---|---|
| mejora | 77 | 20 | 4,6·10⁻⁹ |
| 17-11 | 79 | 24 | 5,0·10⁻⁸ |
| 25-11 | 85 | 18 | 1,4·10⁻¹¹ |

**TS frente a «mejora»:** 45 casos mejoran y 15 empeoran (p = 1,3·10⁻⁴).

Las tres metas tienen estado distinto:

- **EX ≥ 60 %:** alcanzada.
- **VES ≥ 60 %:** alcanzada.
- **TS ≥ 73 %:** no alcanzada. 81 casos correctos por EX fallan en TS (ver §6).

### Por módulo (EX)

| Módulo | mejora | D |
|---|---|---|
| Caja | 42/70 | **58/70** |
| Compras | 30/70 | 34/70 |
| Contabilidad | 25/70 | **43/70** |
| Inventario | 41/70 | 43/70 |
| Ventas | 28/70 | **45/70** |

### Por dificultad (EX de D)

| Dificultad | EX |
|---|---|
| Fácil | 82,2 % |
| Media | 63,7 % |
| Difícil | 40,0 % (antes 7,1 %) |

### Por ruta

| Ruta | mejora | D |
|---|---|---|
| Familia (consulta entrenada) | 20/83 | 10/29 |
| Libre (XiYanSQL) | 146/257 (56,8 %) | **213/313 (68,1 %)** |
| Saldo | 0/10 | 0/8 |

## 3. Precisión estructural frente al Gold (350 casos)

| Indicador | 17-11 | 25-11 | mejora | **D** | D frente a mejora (corregidos / rotos, p) |
|---|---|---|---|---|---|
| Columnas (mismo número que el Gold) | 191 | 175 | 187 | **251** | 81 / 17, p = 3,6·10⁻¹¹ |
| Filtros (literales del Gold presentes) | 272 | 268 | 270 | **285** | 24 / 9, p = 0,014 |
| Tablas (las mismas que el Gold) | 321 | 318 | 317 | 324 | 28 / 21, p = 0,39 |
| Agregación (mismas funciones) | 329 | 322 | 317 | 319 | 18 / 16, p = 0,86 |
| EX con tolerancia numérica | 167 | 156 | 166 | 224 | — |

Archivos: `modelo_r_350_estrategia_D/analisis/estructura_*.json` y `referencias_350.json`.

**Errores de columnas corregidos:** 81 casos pasan a tener el número correcto de columnas y 17 lo pierden. Es el efecto principal de D: de los 77 casos que mejoran en EX, **66** lo hacen porque se corrigió la proyección.

## 4. De dónde viene la mejora

### Cambios de ruta (mejora → D)

| Transición | Casos | EX antes → después |
|---|---|---|
| Libre → libre | 256 | 146 → 180 |
| **Familia → libre** | 54 | **10 → 33** |
| Familia → familia | 28 | 10 → 10 |
| Saldo → saldo | 7 | 0 → 0 |
| Saldo → libre | 3 | 0 → 0 |
| Familia → saldo | 1 | 0 → 0 |
| Libre → familia | 1 | 0 → 0 |

Con las fichas de forma, el intérprete deja de elegir una consulta entrenada cuando su proyección fija no coincide con lo que se pregunta. La ruta de familia baja de 83 a 29 casos.

### Atribución de los 77 casos que mejoran

| Causa | Casos | Origen |
|---|---|---|
| Ruta de familia → libre (fichas de familia) | 23 | **Estrategia D (intérprete)** |
| Misma ruta libre, mejor interpretación (columnas, filtros, conceptos del corpus v2.1) | 46 | **Estrategia D (intérprete)** |
| Corrección del detector de fan-out (`validation/fanout.py`: `GROUP BY` en el lado «muchos` ya no se marca) | 8 | **Pipeline determinista**, corregido en la etapa RAG anterior. Fuera de la estrategia D. |
| Regla `inventario_minimo` corregida | 0 | Ningún SQL generado usó `minimum_stock`. |

Los 8 casos de fan-out son TEST-007, 042, 077, 112, 182, 252, 287 y 322. Sin ellos, D sigue en unos 215 correctos frente a 166.

La variabilidad entre corridas sin cambios de código fue de unos ±6 casos (156–168 en las tres históricas), muy por debajo de la diferencia observada.

### Casos que empeoran (20)

- **10 por valores:** misma forma, filtro o agregado distinto, por variación de la interpretación.
- **9 por proyección:** columnas de más o de menos.
- **1 rechazado.**

IDs: TEST-008, 011, 027, 053, 081, 113, 129, 130, 151, 163, 215, 277, 288, 303, 305, 312, 326, 338, 339, 347.

### Modelo entrenado frente a pipeline

**XiYanSQL + QLoRA v1.7 no cambió.** Toda la ganancia viene del pipeline:

- La interpretación, con el RAG v2.1 y las fichas de familia en la misma llamada.
- La validación determinista, con la corrección del fan-out.

En los 256 casos que van por la ruta libre en ambas corridas, el mismo modelo SQL pasa de 146 a 180 aciertos porque recibe una solicitud mejor planteada. No se usó el Gold para modificar ningún comportamiento: los documentos del corpus v2.1 salen del código del ERP, de Prisma y del catálogo real, y pasaron el control de contaminación.

## 5. Errores residuales

### Ruta de familia (19 de 29 casos fallan)

Las 19 fallan por **proyección**. Las consultas implicadas son `ventas_cobradas_por_medio_pago` (10), `ventas_facturadas_por_comprobante` (7), `compras_por_proveedor` (1) y `ventas_por_plato` (1).

Ejemplo, TEST-001: se pide el total y la familia devuelve el desglose por tipo de comprobante. Las cifras son correctas, pero la forma no coincide.

**Solución propuesta:** una capa de proyección determinista para la ruta de familia (fase 2 de la optimización integral).

### Ruta de saldo (0 de 8)

Las 8 preguntas son del tipo «¿Cuál fue el saldo neto del elemento contable N en <mes>?». Ninguna llega a PostgreSQL: antes respondían `sin_datos` y ahora piden aclaración («no identifiqué a qué cuenta…»).

**Causa:** falta resolver «elemento N» como prefijo PCGE. Es la brecha de `account_ref` del plan de mejora.

**Estado:** queda pendiente, porque durante la evaluación no se debían introducir cambios.

### Otros puntos

- **Errores de infraestructura:** 4 (2 `SQLGEN_TIMEOUT` y 2 `READ_TIMEOUT`).
- **TS:** 81 casos correctos por EX fallan en TS (`ts_diagnostico.json`). En las bases sintéticas, el SQL generado se comporta así:

  | Causa | Casos | Ejemplo |
  |---|---|---|
  | Menos filas que el Gold (filtro de más o JOIN interno) | 33 | TEST-010 |
  | Más filas que el Gold (filtro ausente o JOIN) | 21 | TEST-002 |
  | Mismo contenido, distinto orden | 15 | TEST-020 |
  | Valores distintos con el mismo número de filas (agregación o filtro) | 12 | TEST-017 |

  El control del Gold usado como predicción pasa en 350/350 casos, así que la suite es válida.

## 6. Latencia, tokens y costo

| Etapa (p50 / p95, ms) | mejora | D |
|---|---|---|
| Interpretación | 3 330 / 4 257 | 3 533 / 4 795 |
| Selección de conocimiento del intérprete | — | 40 / 107 |
| Recuperación (RAG v1 del pipeline) | 75 / 320 | 22 / 295 |
| Generación SQL | 4 893 / 7 077 | 6 179 / 10 088 |
| Ejecución SQL | 1 209 / 1 627 | 1 427 / 1 796 |
| Explicación | 1 653 / 2 908 | 1 656 / 3 178 |
| **Chatbot completo** | 10 956 / 15 554 | **13 076 / 19 205** |

- **Latencia:** +2,1 s en la mediana. Se debe sobre todo a que D envía más preguntas a la ruta libre (313 frente a 257), cuya generación es más larga que la de familia. La selección de conocimiento solo añade 40 ms y la interpretación, unos 200 ms.
- **Tokens de XiYanSQL:** media de 551 tokens de entrada y máximo de 768, el límite del perfil. Hubo **0** `PROMPT_TOO_LONG` y **0** truncamientos.
- **Contexto añadido al intérprete:** media de 769 caracteres (máximo 991), es decir, unos 200–250 tokens más por interpretación.
- **Llamadas a OpenAI:** 350 interpretaciones y 311 explicaciones, 661 en total.
- **Costo estimado:** ≈ US$ 0,40–0,50, **dentro del rango autorizado** (US$ 0,40–0,60). El servicio no guarda el uso por llamada, así que el importe exacto está en el panel de OpenAI.
- **Zilliz:** US$ 0, solo lectura.

## 7. Consolidación del conocimiento

### Corpus vigente

**v2.1** (`knowledge/rag_v21_knowledge.json`, 69 documentos, versión `rag-v2.1-2026-11-26`) con manifiesto `knowledge/manifiestos/v21.json`.

Se sincroniza con `scripts/rag/sincronizar_conocimiento.py --corpus v21 --pg`, que compara con Prisma, las migraciones, el catálogo real de PostgreSQL (solo lectura), los servicios y la allowlist.

El corpus v1 se conserva sin cambios para la ruta de saldo.

### 69 frente a 88 documentos

| Origen | Documentos |
|---|---|
| Corpus v2.1 en disco | 69 |
| De ellos, solo para el intérprete (`destinos: ["interprete"]`): los ejemplos `ej_*` | 5 |
| Fichas de forma de las familias, generadas al arrancar desde `query_families_v1.json` (una por consulta entrenada; no se guardan en el corpus) | 19 |
| **Índice local del intérprete** | **88** (69 + 19) |

### Qué queda local y qué se envía a OpenAI

| Se queda en el equipo | Se envía a OpenAI (dentro de la misma llamada de interpretación) |
|---|---|
| El corpus completo y sus manifiestos | Hasta 4 documentos seleccionados (como máximo 2 fichas de familia) |
| Los embeddings E5 y el índice léxico | Solo el texto en español de cada documento, de 400 caracteres como máximo (media total de 769 caracteres) |
| La recuperación y el ranking (RRF) | — |
| Las fichas de familia | — |
| La instantánea del catálogo de PostgreSQL | — |
| Todas las filas, cifras y resultados del ERP | — |

- Los documentos enviados describen tablas, reglas y formas de consulta. **No contienen datos del ERP ni cifras.**
- No hay llamadas adicionales a OpenAI.
- La ruta de saldo usa Milvus/Zilliz y envía el vector de la pregunta a Zilliz, como antes.

### Archivo histórico de grabaciones

- `optimizacion_rag_v2/llm_grabado.jsonl` se verificó reconstruyendo las claves: 113 registros, 55 interpretaciones, todas del formato anterior.
- SHA-256 de referencia: `3ff79d68bd7f673d1d519411c0aea11da1dc49d5a3f54916255a1faf4731510e`.
- Detalle en `auditoria/verificacion_grabaciones_historicas.md`.

### Milvus/Zilliz

- No se escribió, eliminó ni sobrescribió ninguna colección.
- Procedimiento azul/verde y comparación local frente a Milvus en `PROCEDIMIENTO_MILVUS_ZILLIZ.md`.
- Recomendación:
  - Recuperación **local** para el corpus v2.1.
  - Mantener `erp_ai_rag_v1` para la ruta de saldo y resincronizarla en una colección nueva cuando se autorice.
  - No usar `erp_ai_rag_v2`, que en realidad contiene el corpus v1.

## 8. Configuración recomendada

| Componente | Recomendación |
|---|---|
| Intérprete | **`AI_RAG_INTERPRETER=v21_familias` (estrategia D).** Validada en desarrollo (+9, p = 0,035), en el reservado (+2, no significativo) y en el benchmark de 350 (+57, p < 10⁻⁸). **No se ha activado en producción:** requiere tu autorización. |
| Base estable | Mantener `AI_METRICS_CATALOG`, `AI_PERIOD_YEAR`, `AI_SEMANTIC_REPAIR` y `AI_EXPLAIN_CONTEXT`. |
| Validación | Mantener la corrección del fan-out, que ya está en el código. |
| RAG del pipeline SQL | `AI_RAG_CORPUS=v1`: sin inyección directa en XiYanSQL, que no mejoró. |
| Inferencia | Perfil estable de 1 024 tokens totales. No usar `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`, porque más contexto no aumentó el EX. |
| Modelo | XiYanSQL + QLoRA v1.7 y modelo base intactos. Sin entrenamiento. |
| Conocimiento | Corpus v2.1 con sincronización por manifiesto. |

**Reversión:** quitar `AI_RAG_INTERPRETER` devuelve exactamente el comportamiento estable, porque el cuerpo de la petición a OpenAI queda idéntico.

## 9. Siguiente etapa: optimización integral sin entrenamiento

**Nuevo reservado independiente:** `eval/modelo_r_integral/`.

- 34 casos: familia 10, libre 11, compuesta 7, contable 2 y conversacional 4.
- Sellado con `SELLO.sha256` (`898f263c…`) y control de contaminación frente al benchmark de 350 y a todos los conjuntos anteriores. Se descartaron 5 casos por similitud y 2 por no tener filas.
- **No se ha ejecutado nunca.** Se usará una sola vez, al final.

**Prioridades, según los errores residuales de esta corrida:**

1. **Proyección determinista de la ruta de familia:** 19 casos fallan solo por la forma.
2. **Resolución de «elemento / cuenta N» por prefijo PCGE en la ruta de saldo:** 8 casos fallan siempre.
3. **Normalización NULL → 0 y orden en totales:** la brecha EX → TS de 81 casos.
4. **Estabilidad de la interpretación:** los 20 casos que empeoran por variación.
5. Consultas compuestas y conversacionales.

## 10. Restricciones respetadas

- Sin commits, push, despliegues ni entrenamientos.
- Estrategia D no activada en producción.
- Modelo base, QLoRA v1.7, validaciones de seguridad y mejoras contables intactos.
- Base de datos solo en lectura.
- Zilliz sin escrituras.
- Ningún cambio de código durante la evaluación.
