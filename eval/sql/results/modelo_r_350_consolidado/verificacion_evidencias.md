# Verificación de evidencias históricas (antes de la evaluación consolidada, 2026-11-26)

## Incidentes documentados

| Evidencia | Incidente | Verificación | Resultado |
|---|---|---|---|
| `optimizacion_rag_v2/llm_grabado.jsonl` | La primera corrida del experimento de longitud le añadió 38 líneas; se restauró. | SHA-256 frente al de referencia registrado en `rag_actualizacion/auditoria/verificacion_grabaciones_historicas.md` | `3ff79d68…510e`, 113 líneas: **coincide** |
| `modelo_r_compuestas/desarrollo/` | Un parámetro inexistente (`-Conjunto`) relanzó ACT y CMP sobre este conjunto. | Hora de modificación de resultados y trazas | `ACT.jsonl` y `trazas_ACT.jsonl` a las 12:13, `CMP.jsonl` y `trazas_CMP.jsonl` a las 12:28 (**originales, sin repetir casos**). Se regeneraron `eval_ACT.json` y `eval_CMP.json` con las mismas entradas y cifras, y `configuracion_ejecucion.json` (13:02, marcas de base de datos nuevas). |
| `knowledge/rag_v21_knowledge.json` (v2.1, el que usó la corrida de 350 con D) | Se regeneró como v2.1.1. | Copia en `modelo_r_optimizacion_sin_entrenamiento/respaldo_fase2/` | `9ccd2e4b…05d9`: **coincide** con `sha256_corpus_v21_previo.txt` |

## Reservados sellados

| Conjunto | Sello | SHA-256 actual |
|---|---|---|
| `eval/modelo_r_integral` (consumido) | `898f263c…` | **Coincide** |
| `eval/modelo_r_compuestas` (consumido) | `d3d20667…` | **Coincide** |
| `eval/modelo_r_compuestas_v2`, reservado | `e2eb4a52…` | **Coincide** |

`sha256sum -c` falla con estos sellos por el final de línea CRLF del archivo. La comparación se hizo calculando el hash del archivo y comparándolo con el valor del sello.

## Entradas del benchmark de 350

| Archivo | SHA-256 |
|---|---|
| `casos_350_entrada.json` | `cb16d732…3151` |
| `benchmark_congelado.json` | `17187987…6b5b` |

Ambos son iguales a los de todas las corridas comparables anteriores.
