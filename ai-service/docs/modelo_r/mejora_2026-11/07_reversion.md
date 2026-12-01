# 7. Procedimiento de reversión

1. **Reversión inmediata, sin tocar código.** Apagar las banderas en el entorno de `ai-service` (`.env`, Vercel o el proceso):

   ```
   AI_METRICS_CATALOG=0  AI_PERIOD_YEAR=0  AI_SEMANTIC_REPAIR=0  AI_EXPLAIN_CONTEXT=0   (y quitar AI_TRACE_FILE)
   ```

   Con todas en 0, el pipeline se comporta como antes:
   - El cuerpo enviado a OpenAI es idéntico (prueba `ExplainContextTest.test_disabled_is_unchanged`).
   - Los SQL de XiYanSQL no se modifican.
   - El período «2026» vuelve al comportamiento anterior (prueba `YearPeriodTest.test_disabled_keeps_previous_behavior`).
   - La ruta `metrica` no se usa (prueba `MetricRouteTest.test_disabled_flag_keeps_previous_behavior`).

2. **Reversión de código.** El respaldo completo previo a la mejora está en `eval/sql/results/respaldo_pre_mejora_20261125/`:
   - `cambios_locales.patch`: diff de la rama frente a HEAD `250a258` antes de empezar.
   - `ai_service_src/`, `scripts_eval/`, `inference_server/` y `contract.ts`, con hashes en `manifest_sha256.txt`.

   Para restaurar: copiar `ai_service_src/` sobre `ai-service/src/ai_service/` y `contract.ts` sobre `lib/ai-assistant/`. En `AssistantWidget.tsx` revertir una línea (la etiqueta de la ruta `metrica`). Los archivos nuevos se pueden borrar sin efecto con las banderas apagadas: `metrics/`, `validation/fanout.py`, `sqlgen/totals.py`, `audit/trace_file.py`, las pruebas nuevas y `knowledge/business_rules_v2.json`.

3. **Modelos y datos.**
   - Los adaptadores v1.7 y v2.1 no se modificaron; sus SHA-256 se verificaron en `adaptadores_sha256_verificacion.txt`.
   - La colección Milvus `erp_ai_rag_v1` no se tocó.
   - No se escribió nada en PostgreSQL: todas las consultas fueron de solo lectura (`SHOW transaction_read_only = on`).

4. **Despliegue.** Si se despliega el backend con `ruta="metrica"` antes que el frontend, solo se afecta el modo diagnóstico: el proxy anterior rechaza esa traza. Hay que desplegar primero el frontend o mantener `AI_METRICS_CATALOG=0` hasta hacerlo.
