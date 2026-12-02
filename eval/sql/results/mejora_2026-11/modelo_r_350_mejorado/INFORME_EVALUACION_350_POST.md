# Reevaluación de los 350 casos: Modelo R v1.7 tras las correcciones del pipeline

- Benchmark `eval/sql/benchmark_cases_350.json` en `245c50ad` (último cambio del archivo: `32e286ff`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos con 350 ID únicos. Es idéntico al de las corridas anteriores: 0 preguntas y 0 SQL Gold distintas.
- Adaptador `xiyansql_v17_json_v10_balanced_full`, con el SHA-256 idéntico al de las evaluaciones anteriores. Se evaluó el pipeline completo (OpenAI → RAG Milvus → XiYanSQL → validador → Neon de solo lectura), con el código actual.

## Resumen

| Indicador | 17-11 | 25-11 | actual |
|---|---|---|---|
| Casos | 350 | 350 | 350 |
| Correctos | 168 | 156 | 166 |
| EX | 48,0 % | 44,6 % | 47,4 % |
| Incorrectos | 160 | 164 | 157 |
| Errores | 22 | 30 | 27 |
| No comparables | 0 | 0 | 0 |
| Llegaron a PostgreSQL | 328 | 320 | 323 |
| Reintentos | 23 | 29 | 32 |
| Latencia media del chatbot (ms) | 13 068 | 11 923 | 11 400 |
| Latencia p50 / p95 del chatbot (ms) | 12 898 / 16 962 | 11 562 / 16 923 | 10 956 / 15 554 |
| Generación SQL p50 / p95 (ms) | 4 958 / 9 625 | 5 231 / 10 418 | 4 888 / 11 357 |
| Ejecución SQL en pipeline p50 / p95 (ms) | 1 114 / 1 421 | 1 184 / 1 621 | 1 208 / 1 701 |
| Tiempo total (min) | 76.2 | 69.5 | 66.5 |

## Comparación por ID

| Frente a | Δ EX (pp) | Mejoran | Empeoran | Siguen correctos | Siguen fallando | McNemar exacto p |
|---|---|---|---|---|---|---|
| 17-11 | -0.6 | 27 | 29 | 139 | 155 | 0.8939 |
| 25-11 | +2.9 | 33 | 23 | 133 | 161 | 0.2288 |
| *referencia: 25-11 frente a 17-11 (sin cambios en el sistema)* | -3.4 | 17 | 29 | 139 | 165 | 0.1038 |

Atribución (hipótesis) frente a 17-11: mejoras {'estado del pipeline distinto': 4, 'SQL distinto con la misma ruta': 16, 'ruta distinta': 7} · empeoras {'ruta distinta': 7, 'SQL distinto con la misma ruta': 17, 'estado del pipeline distinto': 2, 'pipeline': 3}.

Atribución (hipótesis) frente a 25-11: mejoras {'ruta distinta': 8, 'estado del pipeline distinto': 8, 'SQL distinto con la misma ruta': 17} · empeoras {'SQL distinto con la misma ruta': 14, 'ruta distinta': 6, 'estado del pipeline distinto': 1, 'pipeline': 2}.

## Por módulo

| Grupo | n | 17-11 | 25-11 | actual |
|---|---|---|---|---|
| caja | 70 | 41 (58,6 %) | 39 (55,7 %) | 42 (60,0 %) |
| compras | 70 | 28 (40,0 %) | 29 (41,4 %) | 30 (42,9 %) |
| contabilidad | 70 | 23 (32,9 %) | 30 (42,9 %) | 25 (35,7 %) |
| inventario | 70 | 44 (62,9 %) | 32 (45,7 %) | 41 (58,6 %) |
| ventas | 70 | 32 (45,7 %) | 26 (37,1 %) | 28 (40,0 %) |

## Por dificultad

| Grupo | n | 17-11 | 25-11 | actual |
|---|---|---|---|---|
| dificil | 70 | 8 (11,4 %) | 8 (11,4 %) | 5 (7,1 %) |
| facil | 90 | 60 (66,7 %) | 59 (65,6 %) | 62 (68,9 %) |
| medio | 190 | 100 (52,6 %) | 89 (46,8 %) | 99 (52,1 %) |

## Errores y causas (corrida actual)

- Fallos sin ejecución en PostgreSQL, por tipo: {'validación SQL': 25, 'ejecución SQL': 1, 'aclaración solicitada (MISSING_ACCOUNT)': 1}.
- Causas de los casos no correctos: {'columnas distintas': 117, 'validación del sistema rechazó el SQL': 27, 'Modelo R sin filas': 18, 'cantidad de filas distinta': 9, 'valores distintos': 8, 'mismas claves, cifras distintas': 4, 'coincide solo permutando columnas': 1}.
- Códigos de etapa: {'JOIN_FANOUT': 12, 'SQLGEN_INPUT_REJECTED': 5, 'SQLGEN_INVALID_OUTPUT': 1, 'UNUSED_FIGURE': 10, 'SQL_REJECTED': 8, 'LEFT_JOIN_NULLIFIED': 6, 'FILTER_NOT_APPLIED': 14, 'SQLEXEC_FAILED': 2, 'UNREQUESTED_FILTER': 2, 'MISLEADING_ALIAS': 8, 'MISSING_ACCOUNT': 1}.
- Reintentos por motivo: {'JOIN_FANOUT': 9, 'PROMPT_TOO_LONG': 5, 'TRUNCATED_OUTPUT': 1, 'UNRESOLVED_REFERENCE': 2, 'FILTER_NOT_APPLIED': 7, 'LEFT_JOIN_NULLIFIED': 2, 'SQLEXEC_FAILED': 1, 'MISLEADING_ALIAS': 4, 'SQL_REJECTED': 1}.
- HTTP {'200': 350} · estados del chatbot {'respondida': 303, 'no_resoluble': 26, 'sin_datos': 20, 'requiere_aclaracion': 1} · respuestas con texto: 350/350. La calidad de la explicación no forma parte de EX; EX compara solo las filas del SQL ejecutado.

## Meta

EX 47,4 % frente a la meta del 60 %: NO CUMPLE.

Archivos: comparacion_350.json, comparacion_corridas.json, analisis_errores.json, control_instantanea.json, gold_350.json, resultados_350.jsonl.
