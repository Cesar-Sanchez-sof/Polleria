# 9. Benchmark de 350 casos: EX, VES y TS con la versión final (D)

## Condiciones

- **Benchmark:** `eval/sql/benchmark_cases_350.json`. Commit `245c50ad`, el mismo blob que en `8a550b5`. SHA-256 CRLF `65fa5ba6…`. 350 casos, 350 id únicos. Es el mismo de las corridas del 17-11 y del 25-11 (`comparacion_corridas.json`: `mismo_benchmark_que_previas = true`).
- **Modelo:**
  - XiYanSQL-QwenCoder-7B con el adaptador `xiyansql_v17_json_v10_balanced_full` (v1.7), sin modificaciones y con el SHA verificado.
  - Mismo modelo de OpenAI y mismo esfuerzo de razonamiento que en las corridas anteriores.
- **Banderas:** `AI_METRICS_CATALOG=1`, `AI_PERIOD_YEAR=1`, `AI_SEMANTIC_REPAIR=1`, `AI_EXPLAIN_CONTEXT=1`, `AI_TRACE_FILE` local.
- **Base de datos:** Neon, usuario `xiyansql_readonly`, `transaction_read_only = on` al inicio y al final.
- **Gold:** se ejecutó sobre los datos actuales (`gold_350.json`, 0 errores). El SQL Gold **no** se entrega al pipeline; solo lo usa el evaluador.
- **VES:** réplica nueva de los datos actuales (`replica_neon.json`, 25 tablas, 3 341 filas). Gold idéntico a Neon en 350/350 casos. 100 iteraciones con tiempo del servidor.
- **TS:** suite congelada del 17-11 (`ts/ts_suite.json`, SHA `415d3147…` verificado), sin reconstruir. El control con el Gold como predicción da 350/350.
- **Carpeta:** `eval/sql/results/mejora_2026-11/modelo_r_350_mejorado/`.

## Resultado

| Métrica | Meta | 17-11 | 25-11 (post-optimización) | **Mejora 2026-11 (D)** | Cumplimiento |
|---|---|---|---|---|---|
| EX | 60 % | 48,0 % (168) | 44,6 % (156) | **47,4 % (166)** | NO CUMPLE |
| VES | 60 % | 49,28 | 45,64 | **48,20** | NO CUMPLE |
| R-VES | — | 46,81 | 43,19 | **45,63** | — |
| TS | 73 % | 23,7 % (83) | 20,9 % (73) | **32,0 % (112)** | NO CUMPLE |

### Ejecución y latencia

| Indicador | 17-11 | 25-11 | D |
|---|---|---|---|
| Llegaron a PostgreSQL | 328 | 320 | 323 |
| Errores | 22 | 30 | 27 |
| Reintentos | 23 | 29 | 32 |
| Latencia p50 / p95 del chatbot (ms) | 12 898 / 16 962 | 11 562 / 16 923 | 10 956 / 15 554 |
| Tiempo total (min) | 76,2 | 69,5 | 66,5 |

## Significancia (McNemar exacto, por caso)

| Métrica | Frente a | Mejoran | Empeoran | p |
|---|---|---|---|---|
| EX | 17-11 | 27 | 29 | 0,89 |
| EX | 25-11 | 33 | 23 | 0,23 |
| *EX* | *17-11 frente a 25-11 (sin cambios funcionales)* | *17* | *29* | *0,10* |
| **TS** | **17-11** | **46** | **17** | **3,4·10⁻⁴** |
| **TS** | **25-11** | **49** | **10** | **2,7·10⁻⁷** |

## Lectura honesta: qué movió cada métrica

1. **La ruta de métricas no interviene en el benchmark de 350.**
   - Ninguna de las 350 preguntas activa el catálogo, el rechazo de indicadores ni la referencia a elemento o cuenta. Se comprobó sin conexión con `detect_metric`, `parse_account_ref` y `unavailable_indicator`: 0 coincidencias.
   - Las 350 preguntas son de detalle y listado. Todas se resolvieron con XiYanSQL: entrenada 83, ampliada 257, saldo 10.
   - La mejora del conjunto especializado (de 52,1 % a 83,3 %) **no se refleja** en este benchmark, ni debe atribuírsele.
2. **EX no cambia de forma significativa** (47,4 % frente a 48,0 %, p = 0,89).
   - La diferencia está dentro de la variabilidad entre corridas sin cambios (17-11 frente a 25-11: −3,4 pp, p = 0,10).
   - Lo que cambia EX es el SQL de la ruta libre, y eso depende del intérprete y de XiYanSQL v1.7, que no se modificaron.
3. **TS sube 8,3 pp sobre el 17-11 (p < 0,001). Se debe casi por completo a una corrección determinista posterior a la generación, no al modelo.**
   - Los 29 casos con `TOTAL_COALESCED` (un `SUM` escalar envuelto en `COALESCE(…, 0)`) pasan TS, y los 29 están entre las mejoras frente al 17-11. Ese día fallaban por NULL frente a 0.
   - Sin esa corrección, TS quedaría en unos 83 casos, como el 17-11.
   - El resto de transiciones (15 a favor y 10 en contra con `TIME_CONCEPT_ADJUSTED`) es variabilidad de la generación.
4. **VES** sube frente al 25-11 y queda 1,1 puntos bajo el 17-11. La diferencia sigue a EX, porque VES solo mide casos EX-correctos (166 medidos). No hay cambio de eficiencia atribuible: `VES_solo_equivalentes` es 101,6 frente a 102,7.
5. **Nada se atribuye a QLoRA:** el adaptador es idéntico.

## Por qué EX no llega al 60 % (184 casos no correctos)

| Causa (`analisis_errores.json`) | Casos |
|---|---|
| Columnas distintas: el SQL proyecta columnas de más o de menos que el Gold | 117 |
| El validador rechazó el SQL | 27 |
| Modelo R sin filas | 18 |
| Cantidad de filas distinta | 9 |
| Valores distintos | 8 |
| Mismas claves, cifras distintas | 4 |
| Coincide solo al permutar columnas | 1 |

- **Columnas distintas** es la causa dominante (64 %).
  - El chatbot devuelve columnas descriptivas o agrupaciones que el Gold no tiene, por ejemplo el tipo de comprobante junto al total, como en TEST-001.
  - Es un desajuste entre la proyección del SQL que genera XiYanSQL y la forma exacta del Gold. Corregirlo con reglas mirando el benchmark sería **ajustarse al conjunto de evaluación**, así que no se hizo.
  - Es candidato a reentrenamiento (ver `08_reentrenamiento.md`).
- **TS: 54 casos son correctos en EX pero fallan TS** (`ts_diagnostico.json`). En el 17-11 eran 85.

  | Causa | Casos |
  |---|---|
  | Más filas que el Gold (filtro ausente o JOIN) | 18 |
  | Menos filas (filtro extra o JOIN interno) | 14 |
  | Orden distinto | 12 |
  | Valores distintos en bases sintéticas | 8 |
  | Columnas distintas | 2 |

## Corrección posterior detectada en esta corrida: falso positivo de `JOIN_FANOUT`

- **Problema:** 9 casos de pedidos por mesa (TEST-007, 042, 077, 112, 182, 217, 252, 287 y 322) se rechazaron como fan-out. El SQL `COUNT(so.id) … JOIN order_table … GROUP BY dt.id` cuenta pedidos por mesa: cada grupo es una fila del lado «muchos» y no duplica nada.
- **Corrección** en `validation/fanout.py`: no se marca fan-out cuando el `GROUP BY` usa el lado «muchos» o una tabla que este referencia. Se añadió una prueba.
  - TEST-294 sigue marcado y es un fan-out real: suma el total de la factura una vez por cada pago.
- **Sensibilidad** (`mejora_2026-11/sensibilidad_fanout/`): se repitieron solo esos 9 casos.
  - 8 pasan a «respondida» y 1 sigue rechazado por otro motivo (`UNRESOLVED_REFERENCE`).
  - Ninguno pasa EX: devuelven 3 columnas frente a 2 del Gold.
  - **EX oficial sin cambios (166)**. Mejora la cobertura del chatbot, no la métrica.
- La métrica oficial es la de la corrida completa. La corrección se aplicó **después** y se documenta como tal.

## Archivos

`resultados_350.jsonl`, `trazas_350.jsonl`, `gold_350.json`, `comparacion_350.json`, `comparacion_corridas.json`, `analisis_errores.json`, `metricas_ex.json`, `metricas_ves.json`, `metricas_ts.json`, `ts_diagnostico.json`, `replica_validacion.json`, `INFORME_METRICAS.md`, `INFORME_EVALUACION_350_POST.md` (generado por `comparar_corridas.py`).
