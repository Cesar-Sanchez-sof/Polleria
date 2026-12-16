# Modelo R: resultados por caso de las 7 corridas de estabilidad

Asistente híbrido del ERP sobre el benchmark congelado de 350 casos (`test/agents/text-to-sql/benchmark_cases_350.json`). El pipeline es:

1. Intérprete OpenAI con RAG.
2. Planificador determinista.
3. XiYanSQL + QLoRA v1.7, que genera el SQL.
4. Reparaciones y validador SQL.
5. Ejecución en solo lectura.

**Configuración:** perfil `final` de `ai-service/scripts/perf/perfiles_modelo_r.json` (commit `9dd6129`, del 30-11). Es la consolidada, más las reglas semánticas del 29-11 (`AI_ROBUST=claves,estados,sin_movimientos,metricas,empates`), más «definiciones» del 30-11 (`pedidos,inventario,jerarquia,periodos,pronosticos`). No es la configuración B del 29-11, que se midió en una sola corrida (EX 82,29 %).

Son 7 corridas independientes (`corrida_1` a `corrida_7`) y un `control`. El control reproduce las interpretaciones grabadas de la corrida 1 y no entra en las estadísticas.

Los genera `ai-service/scripts/eval/exportar_modelo_r_por_caso.py`. Para comprobar las cifras desde estos archivos:

```bash
python ai-service/scripts/eval/exportar_modelo_r_por_caso.py --recalcular
```

| Archivo | Contenido |
|---|---|
| `por_caso_y_corrida.csv` | Una fila por caso y corrida (8 × 350) |
| `matriz_ex_oficial.csv`, `matriz_ex_replica.csv`, `matriz_ts.csv` | Una fila por caso: resultado 1/0 en cada corrida, aciertos en las 7 y control |
| `resumen.json` | Métricas por corrida, media ± DE, estabilidad por pregunta, configuración de cada corrida, decodificación y semillas, y SHA-256 de las fuentes |

Columnas de `por_caso_y_corrida.csv`:

| Columna | Significado |
|---|---|
| `ruta` | Camino del pipeline: familia entrenada, consulta libre, compuesta… |
| `estado_modelo_r` | `respondida`, `rechazada`, etc. |
| `estado_comparacion` / `ex_oficial` | Filas de Modelo R frente al SQL Gold ejecutado en Neon, en solo lectura: `CORRECTO` = 1 |
| `ex_replica` | Igual, sobre la réplica congelada de PostgreSQL 16 |
| `ts`, `ts_estado`, `ts_instancias` | Test-suite: pasa si coincide con el Gold en todas las instancias válidas |
| `ves_aporte`, `rves_aporte`, `time_ratio` | Aporte del caso a VES y R-VES (VES = 100 · media de los aportes) |
| `categoria`, `motivos_rechazo` | Causa del fallo según el comparador o el validador, sin cifras |
| `sql_generado` | Salida de XiYanSQL + QLoRA v1.7 |
| `sql_validado` | SQL que se ejecutó después de las reparaciones y del validador |
| `duracion_servidor_ms`, `latencia_modelo_ms` | Latencias. La explicación generativa se sustituyó por un texto determinista |

No incluye las filas devueltas por la base, las respuestas en texto ni las grabaciones del intérprete.

Semillas y temperatura: ver [`ai-service/docs/REPRODUCIR_EVALUACION.md`](../../../../../ai-service/docs/REPRODUCIR_EVALUACION.md).
