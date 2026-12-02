# Reevaluación de los 350 casos: Modelo R v1.7 tras las correcciones del pipeline

- Benchmark `eval/sql/benchmark_cases_350.json` en `245c50ad` (último cambio del archivo: `32e286ff`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos con 350 ID únicos. Es idéntico al de las corridas anteriores: 0 preguntas y 0 SQL Gold distintas.
- Adaptador `xiyansql_v17_json_v10_balanced_full`, con el SHA-256 idéntico al de las evaluaciones anteriores. Se evaluó el pipeline completo (OpenAI → RAG Milvus → XiYanSQL → validador → Neon de solo lectura), con el código actual.

## Resumen

| Indicador | 16-11 | 17-11 | actual |
|---|---|---|---|
| Casos | 350 | 350 | 350 |
| Correctos | 160 | 168 | 156 |
| EX | 45,7 % | 48,0 % | 44,6 % |
| Incorrectos | 172 | 160 | 164 |
| Errores | 18 | 22 | 30 |
| No comparables | 0 | 0 | 0 |
| Llegaron a PostgreSQL | 332 | 328 | 320 |
| Reintentos | 23 | 23 | 29 |
| Latencia media del chatbot (ms) | 12 795 | 13 068 | 11 923 |
| Latencia p50 / p95 del chatbot (ms) | 12 500 / 16 686 | 12 898 / 16 962 | 11 562 / 16 923 |
| Generación SQL p50 / p95 (ms) | 4 679 / 9 054 | 4 958 / 9 625 | 5 231 / 10 418 |
| Ejecución SQL en pipeline p50 / p95 (ms) | 1 123 / 1 441 | 1 114 / 1 421 | 1 184 / 1 621 |
| Tiempo total (min) | 74.6 | 76.2 | 69.5 |

## Comparación por ID

| Frente a | Δ EX (pp) | Mejoran | Empeoran | Siguen correctos | Siguen fallando | McNemar exacto p |
|---|---|---|---|---|---|---|
| 16-11 | -1.1 | 22 | 26 | 134 | 168 | 0.6655 |
| 17-11 | -3.4 | 17 | 29 | 139 | 165 | 0.1038 |
| *referencia: 17-11 frente a 16-11 (sin cambios en el sistema)* | +2.3 | 25 | 17 | 143 | 165 | 0.28 |

Atribución (hipótesis) frente a 16-11: mejoras {'ruta distinta': 4, 'SQL distinto con la misma ruta': 18} · empeoras {'ruta distinta': 10, 'pipeline': 2, 'SQL distinto con la misma ruta': 13, 'estado del pipeline distinto': 1}.

Atribución (hipótesis) frente a 17-11: mejoras {'ruta distinta': 6, 'SQL distinto con la misma ruta': 11} · empeoras {'SQL distinto con la misma ruta': 16, 'ruta distinta': 9, 'pipeline': 3, 'estado del pipeline distinto': 1}.

## Por módulo

| Grupo | n | 16-11 | 17-11 | actual |
|---|---|---|---|---|
| caja | 70 | 41 (58,6 %) | 41 (58,6 %) | 39 (55,7 %) |
| compras | 70 | 26 (37,1 %) | 28 (40,0 %) | 29 (41,4 %) |
| contabilidad | 70 | 28 (40,0 %) | 23 (32,9 %) | 30 (42,9 %) |
| inventario | 70 | 36 (51,4 %) | 44 (62,9 %) | 32 (45,7 %) |
| ventas | 70 | 29 (41,4 %) | 32 (45,7 %) | 26 (37,1 %) |

## Por dificultad

| Grupo | n | 16-11 | 17-11 | actual |
|---|---|---|---|---|
| dificil | 70 | 7 (10,0 %) | 8 (11,4 %) | 8 (11,4 %) |
| facil | 90 | 63 (70,0 %) | 60 (66,7 %) | 59 (65,6 %) |
| medio | 190 | 90 (47,4 %) | 100 (52,6 %) | 89 (46,8 %) |

## Errores y causas (corrida actual)

- Fallos sin ejecución en PostgreSQL, por tipo: {'validación SQL': 24, 'aclaración solicitada (MISSING_ACCOUNT)': 5, 'ejecución SQL': 1}.
- Causas de los casos no correctos: {'columnas distintas': 130, 'validación del sistema rechazó el SQL': 30, 'Modelo R sin filas': 15, 'cantidad de filas distinta': 10, 'valores distintos': 6, 'mismas claves, cifras distintas': 2, 'NULL distintos': 1}.
- Códigos de etapa: {'SQLGEN_INPUT_REJECTED': 3, 'MISLEADING_ALIAS': 11, 'LEFT_JOIN_NULLIFIED': 12, 'FILTER_NOOP': 20, 'MISSING_ACCOUNT': 5, 'SQL_REJECTED': 5, 'SQLEXEC_FAILED': 2, 'UNREQUESTED_FILTER': 1}.
- Reintentos por motivo: {'PROMPT_TOO_LONG': 3, 'MISLEADING_ALIAS': 5, 'LEFT_JOIN_NULLIFIED': 6, 'FILTER_NOOP': 10, 'UNRESOLVED_REFERENCE': 3, 'GROUPING_ERROR': 1, 'UNREQUESTED_FILTER': 1}.
- HTTP {'200': 350} · estados del chatbot {'respondida': 303, 'no_resoluble': 25, 'requiere_aclaracion': 5, 'sin_datos': 17} · respuestas con texto: 350/350. La calidad de la explicación no forma parte de EX; EX compara solo las filas del SQL ejecutado.

## Control de datos (misma instantánea)

Se recomprobaron 320 casos, ejecutando el SQL del pipeline y el Gold en la misma transacción REPEATABLE READ. Correctos en la instantánea: 156. Cambia el veredicto: ninguno. La predicción difiere de la corrida en 0 casos y el Gold difiere de gold_350 en 0. Errores del control: ninguno. El EX principal no se modifica.

## Meta

EX 44,6 % frente a la meta del 60 %: NO CUMPLE.

Archivos: comparacion_350.json, comparacion_corridas.json, analisis_errores.json, control_instantanea.json, gold_350.json, resultados_350.jsonl.

## VES y TS (misma metodología que el 17-11)

| Métrica | Meta | 17-11 | Actual | Cumplimiento |
|---|---|---|---|---|
| EX | 60 % | 48,0 % | 44,6 % | NO CUMPLE |
| VES | 60 % | 49,3 % | 45,6 % (R-VES 43,2 %) | NO CUMPLE |
| TS (benchmark ERP) | 73 % | 23,7 % | 20,9 % (73/350) | NO CUMPLE |

- **VES.** Se calculó en una réplica nueva de los datos actuales, con el Gold idéntico a Neon en 350/350 casos. Se cronometraron 156 pares equivalentes con 100 iteraciones cada uno, usando el tiempo del servidor (no la latencia del chatbot). La primera pasada se ejecutó en paralelo con TS (`metricas_ves_concurrente_con_ts.json`, 45,38) y se repitió sola (45,64). La segunda es la métrica.
- **TS.**
  - Se reutilizó la suite congelada del 17-11 (`ts/`), con el SHA-256 `415d3147…` verificado, el mismo benchmark y la misma réplica de construcción. La suite se construyó sin leer predicciones.
  - El control con el Gold como predicción pasa 350/350.
  - 83 casos son correctos en EX pero fallan TS. Las causas principales son NULL en lugar de 0 (falta COALESCE) en 32 casos, filas de más en 17 y orden distinto en 14.

## Incidencias y análisis de sensibilidad (no cambian la métrica)

- **Suspensión del equipo.** El equipo entró en Modern Standby a las 05:57 UTC y en S3 a las 08:58 UTC, según los eventos Kernel-Power.
  - TEST-236, 237 y 238 dieron HTTP 503 por falta de red; están en `intentos_infraestructura.jsonl`, con una copia en `resultados_350.antes_reanudacion.jsonl`.
  - Se repitieron después de verificar los servicios con una prueba de humo real. Resultado al repetirlos: CORRECTO, ERROR e INCORRECTO.
  - Si se contaran los primeros intentos como ERROR, EX sería 155/350 (44,3 %).
- **MISLEADING_ALIAS** (comprobación nueva).
  - Se activó en 6 casos y los 6 terminaron en ERROR: el reintento devolvió el mismo SQL.
  - Al ejecutar los 5 SQL rechazados contra el Gold, solo TEST-052 habría sido correcto (ambos sin filas). En los otros 4, el modelo devuelve `payment_type_id` donde el Gold devuelve el nombre del medio de pago.
  - Efecto neto sobre EX: −1 caso como máximo (`sensibilidad_misleading_alias.json`).
- **Datos.** Ningún veredicto cambia al recomprobar en la misma instantánea (`control_instantanea.json`, 320 casos). El LSN de Neon avanzó durante la corrida, pero no afectó al resultado.

## Conclusión

- EX baja de 48,0 % (17-11) a 44,6 % (−3,4 pp) y de 45,7 % (16-11) a 44,6 % (−1,1 pp).
- Ninguna de las dos diferencias es estadísticamente significativa: McNemar exacto p = 0,10 y p = 0,67.
- La diferencia entre las dos corridas anteriores, sin ningún cambio en el sistema, fue de +2,3 pp (p = 0,28).
- Las correcciones del pipeline (masking, prefilter, free_result, zona horaria, explicaciones) mejoran la presentación y la fidelidad de la respuesta, pero no cambian el SQL que se ejecuta. Por eso no mueven EX, que compara solo filas.
- La variación observada se explica por la no determinación de la interpretación (OpenAI) y de la generación: 27 de 46 transiciones se deben a SQL distinto con la misma ruta y 15 a un cambio de ruta.
- Solo 3 empeoras se atribuyen al pipeline nuevo, por MISLEADING_ALIAS o validación.
- No se atribuye nada a QLoRA: el adaptador es idéntico.

## Reproducción y visor

    cd eval/sql/results/modelo_r_v17_350_post_optimizacion
    python mostrar_metricas.py 1   # benchmark, modelo e integridad
    python mostrar_metricas.py 2   # ejecución y EX
    python mostrar_metricas.py 3   # VES
    python mostrar_metricas.py 4   # TS y cumplimiento
    type INFORME_EVALUACION_350_POST.md   # comparación con 16-11 y 17-11, transiciones e incidencias
