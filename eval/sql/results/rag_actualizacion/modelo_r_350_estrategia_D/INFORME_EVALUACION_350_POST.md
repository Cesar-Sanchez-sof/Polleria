# Reevaluación de los 350 casos: Modelo R v1.7 tras las correcciones del pipeline

- Benchmark `eval/sql/benchmark_cases_350.json` en `245c50ad` (último cambio del archivo: `32e286ff`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos con 350 ID únicos. Es idéntico al de las corridas anteriores: 0 preguntas y 0 SQL Gold distintas.
- Adaptador `xiyansql_v17_json_v10_balanced_full`, con el SHA-256 idéntico al de las evaluaciones anteriores. Se evaluó el pipeline completo (OpenAI → RAG Milvus → XiYanSQL → validador → Neon de solo lectura), con el código actual.

## Resumen

| Indicador | 17-11 | 25-11 | mejora | actual |
|---|---|---|---|---|
| Casos | 350 | 350 | 350 | 350 |
| Correctos | 168 | 156 | 166 | 223 |
| EX | 48,0 % | 44,6 % | 47,4 % | 63,7 % |
| Incorrectos | 160 | 164 | 157 | 101 |
| Errores | 22 | 30 | 27 | 26 |
| No comparables | 0 | 0 | 0 | 0 |
| Llegaron a PostgreSQL | 328 | 320 | 323 | 324 |
| Reintentos | 23 | 29 | 32 | 20 |
| Latencia media del chatbot (ms) | 13 068 | 11 923 | 11 400 | 13 542 |
| Latencia p50 / p95 del chatbot (ms) | 12 898 / 16 962 | 11 562 / 16 923 | 10 956 / 15 554 | 13 076 / 19 205 |
| Generación SQL p50 / p95 (ms) | 4 958 / 9 625 | 5 231 / 10 418 | 4 888 / 11 357 | 6 230 / 12 087 |
| Ejecución SQL en pipeline p50 / p95 (ms) | 1 114 / 1 421 | 1 184 / 1 621 | 1 208 / 1 701 | 1 426 / 1 850 |
| Tiempo total (min) | 76.2 | 69.5 | 66.5 | 79.0 |

## Comparación por ID

| Frente a | Δ EX (pp) | Mejoran | Empeoran | Siguen correctos | Siguen fallando | McNemar exacto p |
|---|---|---|---|---|---|---|
| 17-11 | +15.7 | 79 | 24 | 144 | 103 | 0.0 |
| 25-11 | +19.1 | 85 | 18 | 138 | 109 | 0.0 |
| mejora | +16.3 | 77 | 20 | 146 | 107 | 0.0 |
| *referencia: mejora frente a 17-11 (sin cambios en el sistema)* | -0.6 | 27 | 29 | 139 | 155 | 0.8939 |

Atribución (hipótesis) frente a 17-11: mejoras {'SQL distinto con la misma ruta': 53, 'ruta distinta': 23, 'estado del pipeline distinto': 3} · empeoras {'SQL distinto con la misma ruta': 23, 'ruta distinta': 1}.

Atribución (hipótesis) frente a 25-11: mejoras {'SQL distinto con la misma ruta': 52, 'ruta distinta': 23, 'estado del pipeline distinto': 10} · empeoras {'SQL distinto con la misma ruta': 17, 'ruta distinta': 1}.

Atribución (hipótesis) frente a mejora: mejoras {'estado del pipeline distinto': 14, 'ruta distinta': 23, 'SQL distinto con la misma ruta': 40} · empeoras {'SQL distinto con la misma ruta': 19, 'estado del pipeline distinto': 1}.

## Por módulo

| Grupo | n | 17-11 | 25-11 | mejora | actual |
|---|---|---|---|---|---|
| caja | 70 | 41 (58,6 %) | 39 (55,7 %) | 42 (60,0 %) | 58 (82,9 %) |
| compras | 70 | 28 (40,0 %) | 29 (41,4 %) | 30 (42,9 %) | 34 (48,6 %) |
| contabilidad | 70 | 23 (32,9 %) | 30 (42,9 %) | 25 (35,7 %) | 43 (61,4 %) |
| inventario | 70 | 44 (62,9 %) | 32 (45,7 %) | 41 (58,6 %) | 43 (61,4 %) |
| ventas | 70 | 32 (45,7 %) | 26 (37,1 %) | 28 (40,0 %) | 45 (64,3 %) |

## Por dificultad

| Grupo | n | 17-11 | 25-11 | mejora | actual |
|---|---|---|---|---|---|
| dificil | 70 | 8 (11,4 %) | 8 (11,4 %) | 5 (7,1 %) | 28 (40,0 %) |
| facil | 90 | 60 (66,7 %) | 59 (65,6 %) | 62 (68,9 %) | 74 (82,2 %) |
| medio | 190 | 100 (52,6 %) | 89 (46,8 %) | 99 (52,1 %) | 121 (63,7 %) |

## Errores y causas (corrida actual)

- Fallos sin ejecución en PostgreSQL, por tipo: {'validación SQL': 12, 'aclaración solicitada (MISSING_ACCOUNT)': 8, 'ejecución SQL': 4, 'infraestructura (HTTP 503)': 2}.
- Causas de los casos no correctos: {'columnas distintas': 73, 'validación del sistema rechazó el SQL': 26, 'mismas claves, cifras distintas': 10, 'valores distintos': 10, 'Modelo R sin filas': 3, 'cantidad de filas distinta': 3, 'PostgreSQL sin filas': 1, 'mismas filas en distinto orden': 1}.
- Códigos de etapa: {'SQLEXEC_FAILED': 9, 'FILTER_NOT_APPLIED': 13, 'SQLGEN_INPUT_REJECTED': 3, 'SQL_REJECTED': 7, 'FILTER_NOOP': 2, 'MISSING_ACCOUNT': 8, 'UNUSED_FIGURE': 9, 'LEFT_JOIN_NULLIFIED': 2, 'SQLGEN_TIMEOUT': 2}.
- Reintentos por motivo: {'GROUPING_ERROR': 5, 'FILTER_NOT_APPLIED': 7, 'PROMPT_TOO_LONG': 3, 'FORBIDDEN_FUNCTION': 3, 'FILTER_NOOP': 1, 'LEFT_JOIN_NULLIFIED': 1}.
- HTTP {'200': 348, '503': 2} · estados del chatbot {'respondida': 320, 'sin_datos': 4, 'no_resoluble': 16, 'requiere_aclaracion': 8, 'None': 2} · respuestas con texto: 348/350. La calidad de la explicación no forma parte de EX; EX compara solo las filas del SQL ejecutado.

## Meta

EX 63,7 % frente a la meta del 60 %: CUMPLE.

Archivos: comparacion_350.json, comparacion_corridas.json, analisis_errores.json, control_instantanea.json, gold_350.json, resultados_350.jsonl.
