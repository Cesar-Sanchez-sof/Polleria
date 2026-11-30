# 10. Latencia y recursos

## Latencia del chatbot, medida en el cliente

| Conjunto | Base | D (final) |
|---|---|---|
| Preguntas contables del docente (10) | unos 11 s | **unos 6,5 s** (ruta `metrica`, sin XiYanSQL) |
| Especializado, desarrollo (59): p50 / p95 | 9 818 / 15 676 ms | 8 626 / 14 505 ms |
| Especializado, reservado (50): p50 / p95 | 9 967 / 14 123 ms | 8 185 / 12 848 ms |
| Benchmark 350: p50 / p95 | 12 898 / 16 962 ms (17-11) | 10 956 / 15 554 ms |

**Coste por componente:**

- **Ruta `metrica`:**
  - Interpretación (OpenAI), una plantilla SQL (unos 1,2 s en Neon) y la explicación (OpenAI).
  - No añade llamadas a OpenAI y evita los 4–10 s de XiYanSQL.
  - El cálculo en `Decimal` cuesta menos de 1 ms.
- **`AI_SEMANTIC_REPAIR`:**
  - El análisis AST de fan-out, `COALESCE` y filtros no-op cuesta menos de 5 ms.
  - El reintento guiado usa el presupuesto `FREE_RETRY_BUDGET_MS` existente.
  - Reintentos en el benchmark: 32, frente a 23 y 29 en las corridas previas.
- **`AI_EXPLAIN_CONTEXT`:** unos 50–100 tokens de entrada adicionales por explicación (la pregunta saneada).
- **`AI_TRACE_FILE`:** una escritura JSONL local por consulta. Está desactivada por defecto.

## Recursos locales

| Recurso | Uso |
|---|---|
| GPU (XiYanSQL v1.7, WSL :8011) | unos 5,2 GiB de 8 GiB, sin cambios |
| CPU (RAG local, E5 ONNX) | Solo en la medición de `05_rag.md`; no se añadió al camino de inferencia |
| PostgreSQL embebido (WSL) | Réplica desechable para VES y TS; nunca conecta con Neon |
| Neon | Solo lectura (`xiyansql_readonly`, `transaction_read_only = on`), sin escrituras |
| Zilliz/Milvus | Sin cambios; no se creó ninguna colección |

## Consumo de la API de OpenAI

Mismo modelo y mismo esfuerzo de razonamiento que en las corridas anteriores, como exige la comparabilidad.

| Lote | Consultas |
|---|---|
| Reproducción del docente, antes y después | 20 |
| Lotes de desarrollo (15 + 12) | 27 |
| Ablación, desarrollo (59 × 4) | 236 |
| Reservado (50 × 2) | 100 |
| Benchmark de 350 | 350 |
| Sensibilidad de `JOIN_FANOUT` | 9 |
| **Total** | **unas 742** |

- Cada consulta hace 1 o 2 llamadas: interpretación y, si hay datos, explicación.
- **Coste estimado: unos US$ 1,1–1,5**, en línea con la estimación autorizada de US$ 1,0–1,4 para 686 consultas, más los 56 lotes pequeños. No se superó el umbral del +50 % acordado.
- El importe exacto está en el panel de facturación de OpenAI: el servicio no registra los tokens por consulta.
- No hubo gasto en la nube por entrenamiento ni en Zilliz.
