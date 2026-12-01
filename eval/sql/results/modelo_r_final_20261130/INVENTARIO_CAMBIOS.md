# Inventario de cambios locales (desde `250a258`, rama `feature/mcp-modelo-r`)

Generado por `inventariar_cambios.py` (solo lectura). `eval/` se resume por carpeta.

| Tipo | Archivos | Tamaño |
|---|---|---|
| conocimiento | 5 | 0.1 MB |
| documentación/despliegue/dependencias | 23 | 0.1 MB |
| evidencia/resultados | 1659 | 153.7 MB |
| funcional | 61 | 0.8 MB |
| prueba | 26 | 0.3 MB |
| script | 41 | 0.3 MB |
| temporal (excluir) | 221 | 2.6 MB |

## Funcional

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/inference_server/app.py` | modificado | servidor XiYanSQL (WSL) |  |
| `ai-service/pyproject.toml` | modificado | — |  |
| `ai-service/src/ai_service/assembly.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/audit/masking.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/audit/trace_file.py` | nuevo | solo evaluación (AI_TRACE_FILE) |  |
| `ai-service/src/ai_service/auth/identity.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/composite/__init__.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/compute.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/executor.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/executor_v2.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/periods.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/plan.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/composite/rewrite.py` | nuevo | AI_COMPOSITE=2 (compuestas v2) |  |
| `ai-service/src/ai_service/config/settings.py` | modificado | núcleo (comportamiento por defecto sin banderas) | **sí** |
| `ai-service/src/ai_service/http/routes.py` | modificado | núcleo (comportamiento por defecto sin banderas) | **sí** |
| `ai-service/src/ai_service/http/schemas.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/knowledge/sync.py` | nuevo | sincronización de conocimiento (manual) |  |
| `ai-service/src/ai_service/llm/openai_provider.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/llm/provider.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/mcp_server/__init__.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/__main__.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/auth.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/backend.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/claves_demo.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/config.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/erp_identity.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/http_app.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/identidad_neon.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/limits.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/pruebas_claves_demo.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/pruebas_oauth.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/pruebas_seguridad.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/server.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/verificar.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/mcp_server/verificar_publico.py` | nuevo | servidor MCP (.venv-mcp) |  |
| `ai-service/src/ai_service/metrics/__init__.py` | nuevo | AI_METRICS_CATALOG (+ AI_ROBUST=metricas) |  |
| `ai-service/src/ai_service/metrics/accounting.py` | nuevo | AI_METRICS_CATALOG (+ AI_ROBUST=metricas) |  |
| `ai-service/src/ai_service/metrics/catalog.py` | nuevo | AI_METRICS_CATALOG (+ AI_ROBUST=metricas) |  |
| `ai-service/src/ai_service/orchestrator/diagnostics.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/orchestrator/model_calls.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/orchestrator/periods.py` | modificado | AI_PERIOD_YEAR / AI_PERIOD_RANGES |  |
| `ai-service/src/ai_service/orchestrator/pipeline.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/orchestrator/ports.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/orchestrator/prefilter.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/perf/console.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/perf/replay.py` | nuevo | solo evaluación (AI_EVAL_LLM_REPLAY*) |  |
| `ai-service/src/ai_service/retrieval/factory.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/retrieval/interp_context.py` | nuevo | AI_RAG_INTERPRETER=v21_familias |  |
| `ai-service/src/ai_service/retrieval/sql_context.py` | nuevo | AI_RAG_CORPUS (experimental, desactivado) |  |
| `ai-service/src/ai_service/sqlgen/family_result.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/free_result.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/generator.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/modules.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/profile.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/projection.py` | nuevo | AI_INTEGRAL=proyeccion |  |
| `ai-service/src/ai_service/sqlgen/prompt.py` | modificado | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/robust.py` | nuevo | AI_ROBUST |  |
| `ai-service/src/ai_service/sqlgen/totals.py` | nuevo | AI_INTEGRAL=cuentas |  |
| `ai-service/src/ai_service/validation/fanout.py` | nuevo | validador (siempre activo) |  |
| `components/ai-assistant/AssistantWidget.tsx` | modificado | frontend: widget | **sí** |
| `lib/ai-assistant/contract.ts` | modificado | frontend: contrato |  |

## Prueba

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/tests/test_composite.py` | nuevo | — |  |
| `ai-service/tests/test_composite_v2.py` | nuevo | — |  |
| `ai-service/tests/test_definiciones_negocio.py` | nuevo | — |  |
| `ai-service/tests/test_eval_mode.py` | modificado | — |  |
| `ai-service/tests/test_integral_projection.py` | nuevo | — |  |
| `ai-service/tests/test_knowledge_sync.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_auth.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_channel.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_claves_demo.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_http.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_identidad_neon.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_public.py` | nuevo | — |  |
| `ai-service/tests/test_mcp_server.py` | nuevo | — |  |
| `ai-service/tests/test_metric_route.py` | nuevo | — |  |
| `ai-service/tests/test_metrics_accounting.py` | nuevo | — |  |
| `ai-service/tests/test_model_evidence.py` | modificado | — |  |
| `ai-service/tests/test_perfiles_modelo_r.py` | nuevo | — |  |
| `ai-service/tests/test_query_families.py` | modificado | — |  |
| `ai-service/tests/test_rag_interpreter.py` | nuevo | — |  |
| `ai-service/tests/test_rag_v2.py` | nuevo | — |  |
| `ai-service/tests/test_replay_controlled.py` | nuevo | — |  |
| `ai-service/tests/test_robust.py` | nuevo | — |  |
| `ai-service/tests/test_semantic_rag.py` | modificado | — |  |
| `ai-service/tests/test_semantic_repair.py` | nuevo | — |  |
| `ai-service/tests/test_trace_file.py` | nuevo | — |  |
| `lib/ai-assistant/contract-final.test.ts` | nuevo | frontend: contrato |  |

## Script

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/scripts/eval/ablacion_especializado.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/ablacion_rag_v2.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_agentes.py` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_compuestas.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_corridas.py` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_modelo_r_60.py` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_rag_integral.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/comparar_versiones.py` | nuevo | — |  |
| `ai-service/scripts/eval/e2e_modelo_r.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/e2e_modelo_r.py` | nuevo | — |  |
| `ai-service/scripts/eval/ejecutar_gold.py` | nuevo | — |  |
| `ai-service/scripts/eval/ejecutar_modelo_r_60.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/ejecutar_modelo_r_60.py` | nuevo | — |  |
| `ai-service/scripts/eval/evaluar_compuestas.py` | nuevo | — |  |
| `ai-service/scripts/eval/evaluar_especializado.py` | nuevo | — |  |
| `ai-service/scripts/eval/evaluar_rag_v2.py` | nuevo | — |  |
| `ai-service/scripts/eval/evaluar_reservado_integral.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/evaluar_semantica.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/experimento_longitud.ps1` | nuevo | — |  |
| `ai-service/scripts/eval/exportar_replica.py` | nuevo | — |  |
| `ai-service/scripts/eval/informe_comparacion_60.py` | nuevo | — |  |
| `ai-service/scripts/eval/medir_rag_v2.py` | nuevo | — |  |
| `ai-service/scripts/eval/medir_rag_v2_sql.py` | nuevo | — |  |
| `ai-service/scripts/eval/metricas_finales.py` | nuevo | — |  |
| `ai-service/scripts/eval/preparar_entrada.py` | nuevo | — |  |
| `ai-service/scripts/eval/recomprobar_instantanea.py` | nuevo | — |  |
| `ai-service/scripts/eval/replica_pg.py` | nuevo | — |  |
| `ai-service/scripts/eval/ts_diagnostico.py` | nuevo | — |  |
| `ai-service/scripts/eval/ts_erp.py` | nuevo | — |  |
| `ai-service/scripts/eval/ves_erp.py` | nuevo | — |  |
| `ai-service/scripts/mcp/claves_demo.ps1` | nuevo | — |  |
| `ai-service/scripts/mcp/detener_mcp.ps1` | nuevo | — |  |
| `ai-service/scripts/mcp/iniciar_mcp.ps1` | nuevo | — |  |
| `ai-service/scripts/perf/iniciar_ai_service.ps1` | modificado | — |  |
| `ai-service/scripts/perf/iniciar_xiyan.ps1` | modificado | — |  |
| `ai-service/scripts/perf/perfiles_modelo_r.json` | nuevo | — |  |
| `ai-service/scripts/presentacion/presentacion.ps1` | nuevo | — |  |
| `ai-service/scripts/rag/construir_corpus_v21.py` | nuevo | — |  |
| `ai-service/scripts/rag/inspeccionar_zilliz.py` | nuevo | — |  |
| `ai-service/scripts/rag/sincronizar_conocimiento.py` | nuevo | — |  |
| `ai-service/scripts/rag/verificar_par_rag.py` | nuevo | — |  |

## Conocimiento

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/knowledge/business_rules_v2.json` | nuevo | — |  |
| `ai-service/knowledge/manifiestos/v1.json` | nuevo | — |  |
| `ai-service/knowledge/manifiestos/v21.json` | nuevo | — |  |
| `ai-service/knowledge/rag_v21_knowledge.json` | nuevo | — |  |
| `ai-service/knowledge/rag_v2_sql_knowledge.json` | nuevo | — |  |

## Documentación/despliegue/dependencias

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/.gitignore` | modificado | — |  |
| `ai-service/deploy/mcp/ADMIN_NEON.md` | nuevo | — |  |
| `ai-service/deploy/mcp/PUBLICO.md` | nuevo | — |  |
| `ai-service/deploy/mcp/mcp_identity.sql` | nuevo | — |  |
| `ai-service/docs/mcp/EVIDENCIAS.md` | nuevo | — |  |
| `ai-service/docs/mcp/PRESENTACION.md` | nuevo | — |  |
| `ai-service/docs/mcp/README.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/00_INDICE.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/01_diagnostico_revision.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/02_inventario_reglas.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/03_arquitectura_y_cambios.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/04_pruebas_antes_despues.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/05_rag.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/06_evaluacion_especializada.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/07_reversion.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/08_reentrenamiento.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/09_ex_ves_ts_350.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/10_latencia_recursos.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/11_integracion_erp_mcp.md` | nuevo | — |  |
| `ai-service/docs/modelo_r/mejora_2026-11/12_limitaciones.md` | nuevo | — |  |
| `ai-service/requirements/mcp-constraints.txt` | nuevo | — |  |
| `ai-service/requirements/mcp-dev.txt` | nuevo | — |  |
| `ai-service/requirements/mcp-lock.txt` | nuevo | — |  |

## Temporal (excluir)

| Archivo | Estado | Activado por | Conflicto con develop |
|---|---|---|---|
| `ai-service/src/ai_service/sqlgen/evidence.py.v184_backup` | nuevo | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/src/ai_service/sqlgen/evidence.py.v184_compact_backup` | nuevo | núcleo (comportamiento por defecto sin banderas) |  |
| `ai-service/tests/test_sqlgen_prompt.py.v184_compact_backup` | nuevo | — |  |
| `eval/modelo_r_sin_entrenamiento/__pycache__/construir_conjunto.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_final_20261130/pruebas_funcionales/__pycache__/ejecutar_pruebas.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_final_20261130/pruebas_funcionales/__pycache__/validacion_final.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_semantica/diagnostico/__pycache__/diagnosticar_brecha_ex_ts.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/codigo/ai-service/src/ai_service/sqlgen/evidence.py.v184_backup` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/codigo/ai-service/src/ai_service/sqlgen/evidence.py.v184_compact_backup` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/codigo/ai-service/tests/test_sqlgen_prompt.py.v184_compact_backup` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/assembly.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/assembly.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/main.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/__pycache__/preflight.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/masking.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/masking.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/record.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/record.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/audit/__pycache__/trace_file.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/auth/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/auth/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/auth/__pycache__/identity.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/auth/__pycache__/identity.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/config/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/config/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/config/__pycache__/safety.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/config/__pycache__/settings.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/config/__pycache__/settings.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/execution/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/execution/__pycache__/check_connection.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/execution/__pycache__/postgres_readonly.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/execution/__pycache__/readonly_role.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/explanation/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/explanation/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/explanation/__pycache__/markers.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/explanation/__pycache__/markers.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/balances.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/balances.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/engine.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/engine.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/indicators.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/money.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/finance/__pycache__/money.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/agent.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/agent.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/client.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/client.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/config.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/gemini_sql/__pycache__/config.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/app.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/app.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/routes.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/routes.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/schemas.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/http/__pycache__/schemas.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/knowledge/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/knowledge/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/knowledge/__pycache__/corpus.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/knowledge/__pycache__/corpus.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/knowledge/__pycache__/schema_metadata.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/budget.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/budget.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/openai_provider.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/provider.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/llm/__pycache__/provider.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/__main__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/auth.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/backend.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/claves_demo.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/config.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/erp_identity.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/http_app.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/identidad_neon.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/limits.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/pruebas_claves_demo.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/pruebas_oauth.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/pruebas_seguridad.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/server.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/verificar.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/mcp_server/__pycache__/verificar_publico.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/metrics/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/metrics/__pycache__/accounting.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/metrics/__pycache__/catalog.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/diagnostics.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/diagnostics.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/model_calls.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/model_calls.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/periods.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/periods.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/pipeline.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/pipeline.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/ports.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/ports.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/prefilter.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/prefilter.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/security.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/orchestrator/__pycache__/security.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/benchmark.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/cache.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/console.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/console.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/perf/__pycache__/replay.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/policies/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/policies/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/policies/__pycache__/registered_entries.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/policies/__pycache__/registered_entries.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/e5_embedder.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/embedder.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/embedder.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/factory.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/factory.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/fallback.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/fallback.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/hybrid.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/hybrid.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/memory_index.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/memory_index.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/metrics.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/milvus_index.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/milvus_sync.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/retrieval/__pycache__/sql_context.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/components.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/components.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/llm.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/simulation/__pycache__/llm.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/client.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/client.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/dev_fixtures.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/dev_fixtures.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/evidence.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/evidence.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/families.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/families.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/family_result.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/family_result.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/free_result.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/free_result.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/generator.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/generator.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/modules.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/modules.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/mschema.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/mschema.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/output_parser.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/output_parser.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/plan_to_request.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/plan_to_request.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/profile.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/profile.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/prompt.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/prompt.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/result_adapter.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/result_adapter.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/totals.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/wire.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/__pycache__/wire.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/evidence.py.v184_backup` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/sqlgen/evidence.py.v184_compact_backup` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/allowlist.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/allowlist.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/fanout.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/semantic.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/semantic.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/validator.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/ai_service_src/validation/__pycache__/validator.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/comparar_agentes.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/comparar_corridas.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/comparar_modelo_r_60.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/comparar_modelo_r_60.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/ejecutar_gold.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/evaluar_especializado.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/metricas_finales.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/recomprobar_instantanea.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/replica_pg.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/scripts_eval/__pycache__/ts_erp.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/ai_service_src/sqlgen/evidence.py.v184_backup` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/ai_service_src/sqlgen/evidence.py.v184_compact_backup` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/__init__.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/__init__.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/app.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/app.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/config.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/config.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/engine.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/engine.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/main.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/inference_server/__pycache__/main.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/comparar_agentes.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/comparar_corridas.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/comparar_modelo_r_60.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/comparar_modelo_r_60.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/ejecutar_gold.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/metricas_finales.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/recomprobar_instantanea.cpython-311.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/replica_pg.cpython-312.pyc` | nuevo | — |  |
| `eval/sql/results/respaldo_pre_mejora_20261125/scripts_eval/__pycache__/ts_erp.cpython-312.pyc` | nuevo | — |  |

## Evidencias y resultados (`eval/`, por carpeta)

| Carpeta | Archivos |
|---|---|
| `eval/modelo_r_compuestas/SELLO.sha256` | 1 |
| `eval/modelo_r_compuestas/construir_conjunto.py` | 1 |
| `eval/modelo_r_compuestas/control_contaminacion.txt` | 1 |
| `eval/modelo_r_compuestas/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_compuestas/entrada_reservado.json` | 1 |
| `eval/modelo_r_compuestas/meta.json` | 1 |
| `eval/modelo_r_compuestas/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_compuestas/referencias_reservado.json` | 1 |
| `eval/modelo_r_compuestas_v2/SELLO.sha256` | 1 |
| `eval/modelo_r_compuestas_v2/construir_conjunto.py` | 1 |
| `eval/modelo_r_compuestas_v2/control_contaminacion.txt` | 1 |
| `eval/modelo_r_compuestas_v2/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_compuestas_v2/entrada_reservado.json` | 1 |
| `eval/modelo_r_compuestas_v2/evaluador_sha256.txt` | 1 |
| `eval/modelo_r_compuestas_v2/meta.json` | 1 |
| `eval/modelo_r_compuestas_v2/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_compuestas_v2/referencias_reservado.json` | 1 |
| `eval/modelo_r_especializado/SELLO_RESERVADO.sha256` | 1 |
| `eval/modelo_r_especializado/conjunto_completo.json` | 1 |
| `eval/modelo_r_especializado/construir_conjunto.py` | 1 |
| `eval/modelo_r_especializado/control_contaminacion.txt` | 1 |
| `eval/modelo_r_especializado/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_especializado/entrada_reservado.json` | 1 |
| `eval/modelo_r_especializado/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_especializado/referencias_reservado.json` | 1 |
| `eval/modelo_r_integral/SELLO.sha256` | 1 |
| `eval/modelo_r_integral/construir_conjunto.py` | 1 |
| `eval/modelo_r_integral/control_contaminacion.txt` | 1 |
| `eval/modelo_r_integral/entrada_reservado.json` | 1 |
| `eval/modelo_r_integral/meta.json` | 1 |
| `eval/modelo_r_integral/referencias_reservado.json` | 1 |
| `eval/modelo_r_rag_v2/SELLO.sha256` | 1 |
| `eval/modelo_r_rag_v2/conjunto_completo.json` | 1 |
| `eval/modelo_r_rag_v2/construir_conjunto.py` | 1 |
| `eval/modelo_r_rag_v2/control_contaminacion.txt` | 1 |
| `eval/modelo_r_rag_v2/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_rag_v2/entrada_reservado.json` | 1 |
| `eval/modelo_r_rag_v2/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_rag_v2/referencias_reservado.json` | 1 |
| `eval/modelo_r_semantica/SELLO.sha256` | 1 |
| `eval/modelo_r_semantica/construir_conjunto.py` | 1 |
| `eval/modelo_r_semantica/control_contaminacion.txt` | 1 |
| `eval/modelo_r_semantica/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_semantica/entrada_metricas.json` | 1 |
| `eval/modelo_r_semantica/entrada_reservado.json` | 1 |
| `eval/modelo_r_semantica/meta.json` | 1 |
| `eval/modelo_r_semantica/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_semantica/referencias_metricas.json` | 1 |
| `eval/modelo_r_semantica/referencias_reservado.json` | 1 |
| `eval/modelo_r_sin_entrenamiento/SELLO.sha256` | 1 |
| `eval/modelo_r_sin_entrenamiento/conjunto_completo.json` | 1 |
| `eval/modelo_r_sin_entrenamiento/construir_conjunto.py` | 1 |
| `eval/modelo_r_sin_entrenamiento/control_contaminacion.txt` | 1 |
| `eval/modelo_r_sin_entrenamiento/entrada_desarrollo.json` | 1 |
| `eval/modelo_r_sin_entrenamiento/entrada_reservado.json` | 1 |
| `eval/modelo_r_sin_entrenamiento/referencias_desarrollo.json` | 1 |
| `eval/modelo_r_sin_entrenamiento/referencias_reservado.json` | 1 |
| `eval/sql/results/mejora_2026-11` | 87 |
| `eval/sql/results/modelo_r_350_consolidado` | 37 |
| `eval/sql/results/modelo_r_comparacion_robust` | 67 |
| `eval/sql/results/modelo_r_compuestas` | 63 |
| `eval/sql/results/modelo_r_compuestas_v2` | 57 |
| `eval/sql/results/modelo_r_final_20261130` | 369 |
| `eval/sql/results/modelo_r_optimizacion_semantica` | 370 |
| `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento` | 186 |
| `eval/sql/results/modelo_r_v17_350_post_optimizacion` | 48 |
| `eval/sql/results/optimizacion_rag_v2` | 37 |
| `eval/sql/results/rag_actualizacion` | 146 |
| `eval/sql/results/respaldo_pre_mejora_20261125` | 135 |
