# 3. Arquitectura mejorada y cambios implementados

## 3.1 Flujo

```
pregunta ─► prefiltro (sin modelos) ─► intérprete OpenAI (misma llamada y esquema de antes)
            │
            ├─► [AI_METRICS_CATALOG] ¿referencia a elemento/cuenta 1-2 dígitos o indicador del catálogo?
            │        sí ─► RUTA «metrica»: período resuelto en el backend (nunca inventado)
            │              plantilla SQL fija ─► SQL Validator ─► permisos por módulo ─► Executor solo lectura
            │              ─► cálculo Decimal con las fórmulas del ERP (metrics/accounting.py)
            │              ─► explicación con marcadores verificados (+ respaldo determinista)
            │              ─► notas del backend (limitaciones de datos) + detalle (fórmula, desglose)
            │        indicador fuera del catálogo (rotación, liquidez…) ─► no_resoluble explicado
            │
            ├─► familia entrenada (XiYanSQL v1.7) ─► [participación % si se pide]
            ├─► saldo de cuenta (≥3 dígitos)
            └─► ruta libre (XiYanSQL) ─► [AI_SEMANTIC_REPAIR] filtros no-op eliminados, SUM escalar → COALESCE
                                        ─► validación: + JOIN_FANOUT ─► reintento guiado con la condición incumplida
```

Todas las rutas siguen pasando por el mismo `SqlValidator` y por `execute_authorized`, en solo lectura. Ningún control se desactivó: las plantillas del catálogo también se validan (`_validated_rows`, común a todas las rutas).

## 3.2 Cambios, justificación y bandera

| Bandera (por defecto 0) | Cambio | Archivos | Justificación |
|---|---|---|---|
| `AI_METRICS_CATALOG` | Catálogo determinista: ingresos operativos, costo de ventas, utilidad bruta, operativa y neta, resultado antes de impuestos, márgenes, estado de resultados, elemento o cuenta PCGE por prefijo, comparación de dos meses con variación. También rechaza explícitamente los indicadores fuera del catálogo y calcula la participación % del grupo pedido en familias agrupadas. | `metrics/accounting.py`, `metrics/catalog.py`, `orchestrator/pipeline.py` (`_run_metric`), `sqlgen/family_result.py` | REP-001, 002, 003, 005, 007, 008 y 009: el concepto contable no existía y la jerarquía PCGE se ignoraba. |
| `AI_PERIOD_YEAR` | «ejercicio 2026», «en 2026», «de 2026» sin mes → año calendario completo. | `orchestrator/periods.py` | REP-008: el año se trataba como el mes en curso. |
| `AI_SEMANTIC_REPAIR` | Detector de fan-out (`validation/fanout.py`) con pista de reparación concreta. No marca un `GROUP BY` por el lado «muchos»: es una corrección posterior a la corrida de 350, ver `09_ex_ves_ts_350.md`; eliminación de `IN` que enumera todos los valores (`strip_noop_filters`); `SUM` escalar sin filas → 0 (`sqlgen/totals.py`). | validación, generador, pipeline | 11 facturas con varios pagos (riesgo real de duplicar importes); 32 casos del 17-11 fallaban TS solo por NULL frente a 0; falsos `FILTER_NOOP`. |
| `AI_EXPLAIN_CONTEXT` | El explicador recibe la pregunta prefiltrada, con los códigos sustituidos por «(código)». Si su redacción no pasa la verificación, se usa una redacción determinista con los mismos marcadores. | `llm/provider.py`, `llm/openai_provider.py`, `orchestrator/model_calls.py`, `pipeline.py` | En la ruta libre el explicador solo sabía «Consulta sobre {módulo}». Además, respuestas correctas se descartaban (`UNUSED_FIGURE`). |
| `AI_TRACE_FILE=<ruta>` | Bitácora JSONL local por consulta: pregunta, ruta, plan, SQL, cifras, fórmula, desglose y limitaciones. No guarda usuario ni filas. | `audit/trace_file.py`, `http/routes.py` | Las preguntas de la revisión no dejaron trazas. |

**Sin bandera, solo ampliaciones compatibles:**

- `Diagnostic.ruta` admite `"metrica"` en `http/schemas.py`, `lib/ai-assistant/contract.ts` y `AssistantWidget.tsx` («métrica contable (plantilla verificada, cálculo determinista)»).
- Hay que desplegar primero el frontend: un proxy anterior descarta las respuestas en modo diagnóstico con `ruta: "metrica"`. Las respuestas normales no cambian.

**No cambiaron:**

- Modelo de OpenAI, número de llamadas por consulta, adaptador v1.7, allowlist, permisos de BD, prefiltro.
- MCP: usa el mismo `/v1/queries`, así que hereda las mejoras según las banderas del servicio.

## 3.3 Trazabilidad de cada cifra

- **Detalle (`detalle`, «Ver detalles del cálculo»):** título, período, etiqueta de cada cifra con su fórmula o código PCGE (por ejemplo, «Ingresos operativos (70 − 709 − 74)», «701 Ventas de Mercaderías (haber − debe)») y una nota con la fórmula.
- **Diagnóstico (`diagnostico`, «Ver traza técnica»):** ruta `metrica`, consulta con el id de la métrica, SQL de la plantilla y SQL validado, filas y etapas.
- **Bitácora local (`AI_TRACE_FILE`):** fórmula, desglose debe y haber por cuenta, limitaciones y SQL.
- **Texto de la respuesta:** notas del backend con las limitaciones de datos (por ejemplo, la cuenta de prueba 709001 de tipo Activo dentro del elemento 7, o el costo de ventas estimado).
