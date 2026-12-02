# Reevaluación de los 350 casos: Modelo R v1.7 tras las correcciones del pipeline

- Benchmark `eval/sql/benchmark_cases_350.json` en `245c50ad` (último cambio del archivo: `32e286ff`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos con 350 ID únicos. Es idéntico al de las corridas anteriores: 0 preguntas y 0 SQL Gold distintas.
- Adaptador `xiyansql_v17_json_v10_balanced_full`, con el SHA-256 idéntico al de las evaluaciones anteriores. Se evaluó el pipeline completo (OpenAI → RAG Milvus → XiYanSQL → validador → Neon de solo lectura), con el código actual.

## Resumen

| Indicador | 16-11 | 17-11 | 25-11 | mejora | D | actual |
|---|---|---|---|---|---|---|
| Casos | 350 | 350 | 350 | 350 | 350 | 350 |
| Correctos | 160 | 168 | 156 | 166 | 223 | 291 |
| EX | 45,7 % | 48,0 % | 44,6 % | 47,4 % | 63,7 % | 83,1 % |
| Incorrectos | 172 | 160 | 164 | 157 | 101 | 42 |
| Errores | 18 | 22 | 30 | 27 | 26 | 17 |
| No comparables | 0 | 0 | 0 | 0 | 0 | 0 |
| Llegaron a PostgreSQL | 332 | 328 | 320 | 323 | 324 | 333 |
| Reintentos | 23 | 23 | 29 | 32 | 20 | 21 |
| Latencia media del chatbot (ms) | 12 795 | 13 068 | 11 923 | 11 400 | 13 542 | 11 850 |
| Latencia p50 / p95 del chatbot (ms) | 12 500 / 16 686 | 12 898 / 16 962 | 11 562 / 16 923 | 10 956 / 15 554 | 13 076 / 19 205 | 11 496 / 16 039 |
| Generación SQL p50 / p95 (ms) | 4 679 / 9 054 | 4 958 / 9 625 | 5 231 / 10 418 | 4 888 / 11 357 | 6 230 / 12 087 | 4 690 / 9 158 |
| Ejecución SQL en pipeline p50 / p95 (ms) | 1 123 / 1 441 | 1 114 / 1 421 | 1 184 / 1 621 | 1 208 / 1 701 | 1 426 / 1 850 | 1 210 / 2 626 |
| Tiempo total (min) | 74.6 | 76.2 | 69.5 | 66.5 | 79.0 | 69.1 |

## Comparación por ID

| Frente a | Δ EX (pp) | Mejoran | Empeoran | Siguen correctos | Siguen fallando | McNemar exacto p |
|---|---|---|---|---|---|---|
| 16-11 | +37.4 | 135 | 4 | 156 | 55 | 0.0 |
| 17-11 | +35.1 | 128 | 5 | 163 | 54 | 0.0 |
| 25-11 | +38.6 | 137 | 2 | 154 | 57 | 0.0 |
| mejora | +35.7 | 133 | 8 | 158 | 51 | 0.0 |
| D | +19.4 | 74 | 6 | 217 | 53 | 0.0 |
| *referencia: D frente a 16-11 (sin cambios en el sistema)* | +18.0 | 82 | 19 | 141 | 108 | 0.0 |

Atribución (hipótesis) frente a 16-11: mejoras {'SQL distinto con la misma ruta': 110, 'ruta distinta': 24, 'estado del pipeline distinto': 1} · empeoras {'SQL distinto con la misma ruta': 3, 'estado del pipeline distinto': 1}.

Atribución (hipótesis) frente a 17-11: mejoras {'SQL distinto con la misma ruta': 96, 'estado del pipeline distinto': 2, 'ruta distinta': 30} · empeoras {'SQL distinto con la misma ruta': 4, 'estado del pipeline distinto': 1}.

Atribución (hipótesis) frente a 25-11: mejoras {'SQL distinto con la misma ruta': 100, 'ruta distinta': 30, 'estado del pipeline distinto': 7} · empeoras {'SQL distinto con la misma ruta': 1, 'estado del pipeline distinto': 1}.

Atribución (hipótesis) frente a mejora: mejoras {'SQL distinto con la misma ruta': 89, 'ruta distinta': 29, 'estado del pipeline distinto': 15} · empeoras {'estado del pipeline distinto': 4, 'SQL distinto con la misma ruta': 4}.

Atribución (hipótesis) frente a D: mejoras {'SQL distinto con la misma ruta': 68, 'estado del pipeline distinto': 3, 'ruta distinta': 3} · empeoras {'SQL distinto con la misma ruta': 2, 'estado del pipeline distinto': 4}.

## Por módulo

| Grupo | n | 16-11 | 17-11 | 25-11 | mejora | D | actual |
|---|---|---|---|---|---|---|---|
| caja | 70 | 41 (58,6 %) | 41 (58,6 %) | 39 (55,7 %) | 42 (60,0 %) | 58 (82,9 %) | 66 (94,3 %) |
| compras | 70 | 26 (37,1 %) | 28 (40,0 %) | 29 (41,4 %) | 30 (42,9 %) | 34 (48,6 %) | 49 (70,0 %) |
| contabilidad | 70 | 28 (40,0 %) | 23 (32,9 %) | 30 (42,9 %) | 25 (35,7 %) | 43 (61,4 %) | 52 (74,3 %) |
| inventario | 70 | 36 (51,4 %) | 44 (62,9 %) | 32 (45,7 %) | 41 (58,6 %) | 43 (61,4 %) | 56 (80,0 %) |
| ventas | 70 | 29 (41,4 %) | 32 (45,7 %) | 26 (37,1 %) | 28 (40,0 %) | 45 (64,3 %) | 68 (97,1 %) |

## Por dificultad

| Grupo | n | 16-11 | 17-11 | 25-11 | mejora | D | actual |
|---|---|---|---|---|---|---|---|
| dificil | 70 | 7 (10,0 %) | 8 (11,4 %) | 8 (11,4 %) | 5 (7,1 %) | 28 (40,0 %) | 41 (58,6 %) |
| facil | 90 | 63 (70,0 %) | 60 (66,7 %) | 59 (65,6 %) | 62 (68,9 %) | 74 (82,2 %) | 88 (97,8 %) |
| medio | 190 | 90 (47,4 %) | 100 (52,6 %) | 89 (46,8 %) | 99 (52,1 %) | 121 (63,7 %) | 162 (85,3 %) |

## Errores y causas (corrida actual)

- Fallos sin ejecución en PostgreSQL, por tipo: {'validación SQL': 13, 'ejecución SQL': 3, 'infraestructura (HTTP 503)': 1}.
- Causas de los casos no correctos: {'columnas distintas': 18, 'validación del sistema rechazó el SQL': 17, 'valores distintos': 9, 'mismas claves, cifras distintas': 8, 'Modelo R sin filas': 2, 'cantidad de filas distinta': 2, 'mismas filas en distinto orden': 2, 'PostgreSQL sin filas': 1}.
- Códigos de etapa: {'UNREQUESTED_FILTER': 1, 'LEFT_JOIN_NULLIFIED': 5, 'FILTER_NOT_APPLIED': 18, 'UNUSED_FIGURE': 10, 'SQLGEN_INPUT_REJECTED': 4, 'SQLEXEC_FAILED': 5, 'SQLGEN_INVALID_OUTPUT': 1, 'SQL_REJECTED': 3, 'SQLGEN_UNAVAILABLE': 1}.
- Reintentos por motivo: {'UNREQUESTED_FILTER': 1, 'LEFT_JOIN_NULLIFIED': 3, 'FILTER_NOT_APPLIED': 9, 'PROMPT_TOO_LONG': 3, 'GROUPING_ERROR': 3, 'TRUNCATED_OUTPUT': 1, 'UNRESOLVED_REFERENCE': 1}.
- HTTP {'200': 349, '503': 1} · estados del chatbot {'respondida': 330, 'no_resoluble': 16, 'sin_datos': 3, 'None': 1} · respuestas con texto: 349/350. La calidad de la explicación no forma parte de EX; EX compara solo las filas del SQL ejecutado.

## Meta

EX 83,1 % frente a la meta del 60 %: CUMPLE.

Archivos: comparacion_350.json, comparacion_corridas.json, analisis_errores.json, control_instantanea.json, gold_350.json, resultados_350.jsonl.
