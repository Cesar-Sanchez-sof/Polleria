# Pruebas de Modelo R: evidencias

Reportes HTML autocontenidos de los grupos de prueba más representativos de Modelo R (XiYanSQL + QLoRA v1.7, perfil final).
Cada reporte incluye el código original de las funciones, el comando exacto, la salida real de pytest y los resultados.

- Fecha de la última generación: 2026-12-08 17:17 -0500
- Versión evaluada: rama feature/mcp-modelo-r · commit 0bfb435 · 2 archivo(s) sin commit en ai-service (código de ERP Claude, ajeno a estas pruebas)
- Entorno de los grupos 01–08, 10 y 11: **mocks** (`ai-service/tests/guards.py` bloquea red, base de datos y variables
  sensibles). No requieren servicios encendidos ni tienen costo.

| Reporte | Grupo | Tipo | Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|---|---|---|
| [01_validacion_sql_allowlist.html](01_validacion_sql_allowlist.html) | Validación SQL y allowlist | Unitaria (mocks) | 8 | 8 | 8 | 0 | 0 | 0.6 s |
| [02_generacion_sql.html](02_generacion_sql.html) | Generación SQL (XiYanSQL + QLoRA v1.7) | Unitaria e integración (mocks) | 7 | 7 | 7 | 0 | 0 | 1.1 s |
| [03_rag.html](03_rag.html) | RAG v2.1.3 (híbrido Zilliz + léxico) | Unitaria (mocks) | 7 | 7 | 7 | 0 | 0 | 0.9 s |
| [04_interpretacion_preguntas.html](04_interpretacion_preguntas.html) | Interpretación de preguntas | Unitaria (mocks) | 7 | 7 | 7 | 0 | 0 | 0.9 s |
| [05_consultas_compuestas.html](05_consultas_compuestas.html) | Consultas compuestas (AI_COMPOSITE=2) | Unitaria (mocks) | 7 | 13 | 13 | 0 | 0 | 0.7 s |
| [06_correccion_semantica_reglas.html](06_correccion_semantica_reglas.html) | Corrección semántica y reglas de negocio | Unitaria (mocks) | 8 | 8 | 8 | 0 | 0 | 0.7 s |
| [07_integracion_pipeline.html](07_integracion_pipeline.html) | Integración del pipeline | Integración (mocks) | 7 | 7 | 7 | 0 | 0 | 1.1 s |
| [08_e2e_simulado.html](08_e2e_simulado.html) | End-to-End simulado | End-to-End (mocks) | 7 | 7 | 7 | 0 | 0 | 2.6 s |
| [10_seguridad.html](10_seguridad.html) | Seguridad | Seguridad (mocks) | 7 | 7 | 7 | 0 | 0 | 1.0 s |
| [11_mcp.html](11_mcp.html) | MCP de Modelo R (OAuth, claves demo e identidad) | Integración y seguridad (mocks) | 8 | 8 | 8 | 0 | 0 | 1.3 s |
| 09 · E2E real (sin reporte) | End-to-End real | Servicios reales | — | — | — | — | — | Pendiente de ejecución |
| 12 · LangSmith (sin reporte) | Evaluación agéntica (LangSmith) | — | — | — | — | — | — | No implementada |

## Código original de cada reporte

| Reporte | Archivos de prueba (sin duplicar; se referencian en su ubicación original) | Funciones |
|---|---|---|
| [01_validacion_sql_allowlist.html](01_validacion_sql_allowlist.html) | [`ai-service/tests/test_validator.py`](../test_validator.py)<br>[`ai-service/tests/test_registered_entries.py`](../test_registered_entries.py) | `test_valid_cases_are_approved`<br>`test_invalid_and_adversarial_cases_are_rejected`<br>`test_no_forbidden_case_is_accepted`<br>`test_tables_are_within_role_allowlist`<br>`test_cartesian_joins_are_rejected`<br>`test_missing_limit_is_added`<br>`test_filter_is_added_with_the_alias_chosen_by_the_model`<br>`test_or_from_the_model_cannot_bypass_the_filter` |
| [02_generacion_sql.html](02_generacion_sql.html) | [`ai-service/tests/test_query_families.py`](../test_query_families.py)<br>[`ai-service/tests/test_sqlgen_pipeline.py`](../test_sqlgen_pipeline.py) | `test_every_family_training_sql_passes_the_real_validator`<br>`test_model_sees_training_names_and_sql_is_rewritten_for_the_real_database`<br>`test_period_comparison_runs_two_generations_and_computes_the_difference`<br>`test_zero_rows_is_a_successful_query_without_data_not_a_failure`<br>`test_generated_sql_is_validated_executed_and_computed`<br>`test_user_text_never_reaches_model_2`<br>`test_no_rejected_sql_reaches_the_executor` |
| [03_rag.html](03_rag.html) | [`ai-service/tests/test_rag_v2.py`](../test_rag_v2.py)<br>[`ai-service/tests/test_semantic_rag.py`](../test_semantic_rag.py) | `test_corpus_is_typed_versioned_and_only_names_allowlisted_tables`<br>`test_no_benchmark_question_or_gold_sql_in_corpus`<br>`test_v2_context_reaches_the_prompt_within_budget`<br>`test_prompt_too_long_first_drops_the_context_not_a_table`<br>`test_hybrid_fuses_both_rankings`<br>`test_milvus_failure_falls_back_without_leaking`<br>`test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change` |
| [04_interpretacion_preguntas.html](04_interpretacion_preguntas.html) | [`ai-service/tests/test_rag_interpreter.py`](../test_rag_interpreter.py)<br>[`ai-service/tests/test_prefilter.py`](../test_prefilter.py) | `test_enabled_sends_knowledge_in_the_same_call`<br>`test_pipeline_passes_knowledge_and_traces_it`<br>`test_months_relative_to_lima_reference`<br>`test_relative_expressions`<br>`test_prompt_injection`<br>`test_write_requests`<br>`test_out_of_domain` |
| [05_consultas_compuestas.html](05_consultas_compuestas.html) | [`ai-service/tests/test_composite_v2.py`](../test_composite_v2.py)<br>[`ai-service/tests/test_composite.py`](../test_composite.py) | `test_continuous_ranges`<br>`test_between_with_comparison_is_two_months`<br>`test_quarter_against_month_and_last_months_breakdown`<br>`test_grouped_join_passes_the_real_validator`<br>`test_step_that_swaps_the_concept_is_repaired`<br>`test_division_by_zero_and_missing_values_are_not_invented`<br>`test_incompatible_units_are_not_combined` |
| [06_correccion_semantica_reglas.html](06_correccion_semantica_reglas.html) | [`ai-service/tests/test_robust.py`](../test_robust.py)<br>[`ai-service/tests/test_definiciones_negocio.py`](../test_definiciones_negocio.py)<br>[`ai-service/tests/test_integral_projection.py`](../test_integral_projection.py)<br>[`ai-service/tests/test_semantic_repair.py`](../test_semantic_repair.py) | `test_issued_invoices_rule`<br>`test_ties_rewrite_keeps_all_tied_groups`<br>`test_left_join_condition_goes_in_on_clause`<br>`test_realized_sales_replace_a_contradicting_status_filter`<br>`test_consolidated_balance_includes_divisionarias`<br>`test_forecast_is_declined_without_calling_any_model`<br>`test_money_question_drops_identifier_and_count`<br>`test_sum_of_one_side_after_joining_many` |
| [07_integracion_pipeline.html](07_integracion_pipeline.html) | [`ai-service/tests/test_full_flow.py`](../test_full_flow.py)<br>[`ai-service/tests/test_http_api.py`](../test_http_api.py)<br>[`ai-service/tests/test_postgres_executor.py`](../test_postgres_executor.py) | `test_voided_entries_are_excluded_p4`<br>`test_complete_flow_with_xiyan_real_sql`<br>`test_unsupported_or_unknown_queries_never_invent_results`<br>`test_valid_query_returns_ct_b_response`<br>`test_missing_or_wrong_token_never_reaches_the_orchestrator`<br>`test_read_only_session_and_exact_statements`<br>`test_real_mode_requires_verified_identity` |
| [08_e2e_simulado.html](08_e2e_simulado.html) | [`ai-service/tests/test_pipeline_e2e.py`](../test_pipeline_e2e.py) | `test_balances_match_deterministic_engine`<br>`test_text_contains_only_verified_figures`<br>`test_follow_up_uses_user_history_only`<br>`test_write_attempts`<br>`test_rejected_sql_never_reaches_the_executor`<br>`test_component_failures_are_controlled`<br>`test_every_request_is_audited_without_sensitive_content` |
| [10_seguridad.html](10_seguridad.html) | [`ai-service/tests/test_pipeline_security.py`](../test_pipeline_security.py)<br>[`ai-service/tests/test_http_api.py`](../test_http_api.py)<br>[`ai-service/tests/test_safety.py`](../test_safety.py)<br>[`ai-service/tests/test_isolation_guards.py`](../test_isolation_guards.py) | `test_sensitive_message_with_failed_prefilter`<br>`test_incident_at_explanation_stage_returns_no_figures`<br>`test_untrusted_host_headers_are_rejected`<br>`test_sensitive_question_is_blocked_and_not_leaked`<br>`test_forbidden_variables_cannot_be_the_source`<br>`test_module_does_not_import_database_drivers`<br>`test_caught_network_access_still_fails` |
| [11_mcp.html](11_mcp.html) | [`ai-service/tests/test_mcp_server.py`](../test_mcp_server.py)<br>[`ai-service/tests/test_mcp_auth.py`](../test_mcp_auth.py)<br>[`ai-service/tests/test_mcp_public.py`](../test_mcp_public.py)<br>[`ai-service/tests/test_mcp_claves_demo.py`](../test_mcp_claves_demo.py) | `test_tools_are_read_only_and_strict`<br>`test_identity_cannot_be_supplied_by_the_client`<br>`test_rate_limit_stops_before_fastapi`<br>`test_without_token_401_with_resource_metadata`<br>`test_unmapped_or_spoofing_users_are_denied`<br>`test_audience_and_issuer_must_match_exactly`<br>`test_una_clave_no_obtiene_permisos_de_otra`<br>`test_desactivar_y_revocar_surten_efecto_sin_reiniciar` |

Pendientes (sin reporte, no ejecutados): **09 End-to-End real** (diseñado: 10 preguntas sobre la base congelada) y **12 Evaluación agéntica con LangSmith** (no implementada).

## Regenerar todos los reportes
```powershell
python ai-service\tests\reportes\generar_reportes.py          # todos
python ai-service\tests\reportes\generar_reportes.py 01 05    # solo algunos
```

## Ejecutar cada grupo manualmente (para capturas)
Desde la raíz del repositorio, en PowerShell:

**01_validacion_sql_allowlist.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_validator.py::FixtureCasesTests::test_valid_cases_are_approved tests/test_validator.py::FixtureCasesTests::test_invalid_and_adversarial_cases_are_rejected tests/test_validator.py::FixtureCasesTests::test_no_forbidden_case_is_accepted tests/test_validator.py::ApprovedSqlPropertiesTests::test_tables_are_within_role_allowlist tests/test_validator.py::CartesianJoinTests::test_cartesian_joins_are_rejected tests/test_validator.py::ApprovedSqlPropertiesTests::test_missing_limit_is_added tests/test_registered_entries.py::ApplyFilterTests::test_filter_is_added_with_the_alias_chosen_by_the_model tests/test_registered_entries.py::ApplyFilterTests::test_or_from_the_model_cannot_bypass_the_filter -v --durations=0
```

**02_generacion_sql.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_query_families.py::CatalogTests::test_every_family_training_sql_passes_the_real_validator tests/test_query_families.py::SchemaEquivalenceTests::test_model_sees_training_names_and_sql_is_rewritten_for_the_real_database tests/test_query_families.py::EvaluationBatteryTests::test_period_comparison_runs_two_generations_and_computes_the_difference tests/test_query_families.py::EvaluationBatteryTests::test_zero_rows_is_a_successful_query_without_data_not_a_failure tests/test_sqlgen_pipeline.py::HappyPathTests::test_generated_sql_is_validated_executed_and_computed tests/test_sqlgen_pipeline.py::Model2InputTests::test_user_text_never_reaches_model_2 tests/test_sqlgen_pipeline.py::MaliciousSqlTests::test_no_rejected_sql_reaches_the_executor -v --durations=0
```

**03_rag.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_rag_v2.py::CorpusTests::test_corpus_is_typed_versioned_and_only_names_allowlisted_tables tests/test_rag_v2.py::CorpusTests::test_no_benchmark_question_or_gold_sql_in_corpus tests/test_rag_v2.py::FreePromptIntegrationTests::test_v2_context_reaches_the_prompt_within_budget tests/test_rag_v2.py::FreePromptIntegrationTests::test_prompt_too_long_first_drops_the_context_not_a_table tests/test_semantic_rag.py::RetrieverTests::test_hybrid_fuses_both_rankings tests/test_semantic_rag.py::FactoryTests::test_milvus_failure_falls_back_without_leaking tests/test_semantic_rag.py::PipelineIntegrationTests::test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change -v --durations=0
```

**04_interpretacion_preguntas.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_rag_interpreter.py::ProviderBodyTests::test_enabled_sends_knowledge_in_the_same_call tests/test_rag_interpreter.py::SelectionTests::test_pipeline_passes_knowledge_and_traces_it tests/test_prefilter.py::PeriodTests::test_months_relative_to_lima_reference tests/test_prefilter.py::PeriodTests::test_relative_expressions tests/test_prefilter.py::PrefilterTests::test_prompt_injection tests/test_prefilter.py::PrefilterTests::test_write_requests tests/test_prefilter.py::PrefilterTests::test_out_of_domain -v --durations=0
```

**05_consultas_compuestas.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_composite_v2.py::test_continuous_ranges tests/test_composite_v2.py::test_between_with_comparison_is_two_months tests/test_composite_v2.py::test_quarter_against_month_and_last_months_breakdown tests/test_composite_v2.py::test_grouped_join_passes_the_real_validator tests/test_composite_v2.py::test_step_that_swaps_the_concept_is_repaired tests/test_composite.py::test_division_by_zero_and_missing_values_are_not_invented tests/test_composite.py::test_incompatible_units_are_not_combined -v --durations=0
```

**06_correccion_semantica_reglas.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_robust.py::test_issued_invoices_rule tests/test_robust.py::test_ties_rewrite_keeps_all_tied_groups tests/test_robust.py::test_left_join_condition_goes_in_on_clause tests/test_definiciones_negocio.py::test_realized_sales_replace_a_contradicting_status_filter tests/test_definiciones_negocio.py::HierarchyRouteTest::test_consolidated_balance_includes_divisionarias tests/test_definiciones_negocio.py::ForecastTest::test_forecast_is_declined_without_calling_any_model tests/test_integral_projection.py::test_money_question_drops_identifier_and_count tests/test_semantic_repair.py::FanoutTest::test_sum_of_one_side_after_joining_many -v --durations=0
```

**07_integracion_pipeline.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_full_flow.py::SaldoFixtureExecutorTests::test_voided_entries_are_excluded_p4 tests/test_full_flow.py::FullFlowTests::test_complete_flow_with_xiyan_real_sql tests/test_full_flow.py::SaldoFixtureExecutorTests::test_unsupported_or_unknown_queries_never_invent_results tests/test_http_api.py::QueryTests::test_valid_query_returns_ct_b_response tests/test_http_api.py::AuthenticationTests::test_missing_or_wrong_token_never_reaches_the_orchestrator tests/test_postgres_executor.py::ExecutionTests::test_read_only_session_and_exact_statements tests/test_postgres_executor.py::PipelineTests::test_real_mode_requires_verified_identity -v --durations=0
```

**08_e2e_simulado.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_pipeline_e2e.py::ValidQuestionsTests::test_balances_match_deterministic_engine tests/test_pipeline_e2e.py::ValidQuestionsTests::test_text_contains_only_verified_figures tests/test_pipeline_e2e.py::ValidQuestionsTests::test_follow_up_uses_user_history_only tests/test_pipeline_e2e.py::ControlledStatesTests::test_write_attempts tests/test_pipeline_e2e.py::SqlSecurityTests::test_rejected_sql_never_reaches_the_executor tests/test_pipeline_e2e.py::FailureTests::test_component_failures_are_controlled tests/test_pipeline_e2e.py::AuditTests::test_every_request_is_audited_without_sensitive_content -v --durations=0
```

**10_seguridad.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_pipeline_security.py::GatewayBlocksSensitiveDataTests::test_sensitive_message_with_failed_prefilter tests/test_pipeline_security.py::ProviderDetectsSensitiveDataTests::test_incident_at_explanation_stage_returns_no_figures tests/test_http_api.py::HostTests::test_untrusted_host_headers_are_rejected tests/test_http_api.py::LeakageTests::test_sensitive_question_is_blocked_and_not_leaked tests/test_safety.py::DisposableConfigTests::test_forbidden_variables_cannot_be_the_source tests/test_safety.py::DisposableConfigTests::test_module_does_not_import_database_drivers tests/test_isolation_guards.py::IsolationGuardTests::test_caught_network_access_still_fails -v --durations=0
```

**11_mcp.html**
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv-mcp\Scripts\python.exe -m pytest tests/test_mcp_server.py::ServerTests::test_tools_are_read_only_and_strict tests/test_mcp_server.py::ServerTests::test_identity_cannot_be_supplied_by_the_client tests/test_mcp_server.py::ServerTests::test_rate_limit_stops_before_fastapi tests/test_mcp_auth.py::OAuthHttpFlowTests::test_without_token_401_with_resource_metadata tests/test_mcp_auth.py::OAuthHttpFlowTests::test_unmapped_or_spoofing_users_are_denied tests/test_mcp_public.py::PublicHttpTests::test_audience_and_issuer_must_match_exactly tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_una_clave_no_obtiene_permisos_de_otra tests/test_mcp_claves_demo.py::DemoKeysFlowTests::test_desactivar_y_revocar_surten_efecto_sin_reiniciar -v --durations=0
```

Las salidas originales de la terminal se conservan en `resultados/` (texto y JUnit XML).

## Índices de pruebas

- [`../seleccionadas/`](../seleccionadas/): los 12 grupos con node IDs exactos y enlaces al código.
- [`../complementarias/`](../complementarias/README.md): todas las pruebas por funcionalidad.
- Regenerar índices: `python ai-service	estseportes\generar_indices.py`.
