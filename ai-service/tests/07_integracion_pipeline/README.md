# 07 · Integración del pipeline

- **Tipo:** Integración (mocks)
- **Objetivo:** Comprobar la integración API → orquestador → ejecutor de solo lectura: exclusión de asientos anulados, flujo completo con SQL de XiYanSQL, ausencia de resultados inventados, contrato CT-B, autenticación del canal y sesión READ ONLY con identidad verificada.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/07_integracion_pipeline.html`](resultados/07_integracion_pipeline.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 1.41 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_voided_entries_are_excluded_p4` | `07_integracion_pipeline/test_full_flow.py` | [L62–L68](test_full_flow.py#L62-L68) | Los asientos anulados no se suman (P-4). |
| `test_complete_flow_with_xiyan_real_sql` | `07_integracion_pipeline/test_full_flow.py` | [L159–L173](test_full_flow.py#L159-L173) | Flujo completo con SQL real producido por XiYanSQL. |
| `test_unsupported_or_unknown_queries_never_invent_results` | `07_integracion_pipeline/test_full_flow.py` | [L112–L130](test_full_flow.py#L112-L130) | Consultas no soportadas nunca inventan resultados. |
| `test_valid_query_returns_ct_b_response` | `07_integracion_pipeline/test_http_api.py` | [L113–L124](test_http_api.py#L113-L124) | Una consulta válida devuelve la respuesta del contrato CT-B. |
| `test_missing_or_wrong_token_never_reaches_the_orchestrator` | `07_integracion_pipeline/test_http_api.py` | [L159–L173](test_http_api.py#L159-L173) | Sin token interno válido no se llega al orquestador. |
| `test_read_only_session_and_exact_statements` | `07_integracion_pipeline/test_postgres_executor.py` | [L242–L259](test_postgres_executor.py#L242-L259) | La sesión es READ ONLY y ejecuta exactamente las sentencias previstas. |
| `test_real_mode_requires_verified_identity` | `07_integracion_pipeline/test_postgres_executor.py` | [L362–L368](test_postgres_executor.py#L362-L368) | Los datos reales exigen identidad verificada. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 07 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/07_integracion_pipeline/test_full_flow.py::SaldoFixtureExecutorTests::test_voided_entries_are_excluded_p4 tests/07_integracion_pipeline/test_full_flow.py::FullFlowTests::test_complete_flow_with_xiyan_real_sql tests/07_integracion_pipeline/test_full_flow.py::SaldoFixtureExecutorTests::test_unsupported_or_unknown_queries_never_invent_results tests/07_integracion_pipeline/test_http_api.py::QueryTests::test_valid_query_returns_ct_b_response tests/07_integracion_pipeline/test_http_api.py::AuthenticationTests::test_missing_or_wrong_token_never_reaches_the_orchestrator tests/07_integracion_pipeline/test_postgres_executor.py::ExecutionTests::test_read_only_session_and_exact_statements tests/07_integracion_pipeline/test_postgres_executor.py::PipelineTests::test_real_mode_requires_verified_identity -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_full_flow.py`](test_full_flow.py): 14 funciones de prueba (3 seleccionadas)
- [`test_http_api.py`](test_http_api.py): 16 funciones de prueba (4 seleccionadas)
- [`test_postgres_executor.py`](test_postgres_executor.py): 25 funciones de prueba (2 seleccionadas)

<details><summary>Otras 46 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_period_with_only_voided_entries_has_no_rows` | `test_full_flow.py` | [L70–L72](test_full_flow.py#L70-L72) |
| `test_sql_without_registered_filter_is_never_answered` | `test_full_flow.py` | [L74–L79](test_full_flow.py#L74-L79) |
| `test_equivalent_sql_variants_return_the_same_fixture_rows` | `test_full_flow.py` | [L81–L93](test_full_flow.py#L81-L93) |
| `test_rows_use_the_aliases_chosen_by_the_sql` | `test_full_flow.py` | [L95–L101](test_full_flow.py#L95-L101) |
| `test_known_empty_period_is_no_data` | `test_full_flow.py` | [L103–L104](test_full_flow.py#L103-L104) |
| `test_registered_filter_written_by_the_model_is_accepted_once` | `test_full_flow.py` | [L106–L110](test_full_flow.py#L106-L110) |
| `test_only_approved_verdicts` | `test_full_flow.py` | [L132–L136](test_full_flow.py#L132-L136) |
| `test_other_accounts_and_no_data` | `test_full_flow.py` | [L175–L183](test_full_flow.py#L175-L183) |
| `test_period_without_fictitious_data_is_controlled` | `test_full_flow.py` | [L185–L189](test_full_flow.py#L185-L189) |
| `test_executed_sql_always_filters_registered_entries` | `test_full_flow.py` | [L195–L203](test_full_flow.py#L195-L203) |
| `test_period_with_only_voided_entries_is_no_data` | `test_full_flow.py` | [L205–L208](test_full_flow.py#L205-L208) |
| `test_health` | `test_http_api.py` | [L93–L96](test_http_api.py#L93-L96) |
| `test_documentation_is_disabled` | `test_http_api.py` | [L98–L104](test_http_api.py#L98-L104) |
| `test_method_not_allowed_is_generic` | `test_http_api.py` | [L106–L109](test_http_api.py#L106-L109) |
| `test_no_data` | `test_http_api.py` | [L126–L128](test_http_api.py#L126-L128) |
| `test_invalid_json_and_contract_errors_are_400_without_echo` | `test_http_api.py` | [L130–L146](test_http_api.py#L130-L146) |
| `test_non_utf8_body_is_400` | `test_http_api.py` | [L148–L150](test_http_api.py#L148-L150) |
| `test_forbidden_role_is_403` | `test_http_api.py` | [L152–L155](test_http_api.py#L152-L155) |
| `test_wrong_content_type_and_oversized_body_never_reach_the_orchestrator` | `test_http_api.py` | [L175–L182](test_http_api.py#L175-L182) |
| `test_budget_exhausted_is_503_without_economic_details` | `test_http_api.py` | [L197–L209](test_http_api.py#L197-L209) |
| `test_security_incident_is_503_generic` | `test_http_api.py` | [L211–L218](test_http_api.py#L211-L218) |
| `test_unexpected_error_is_500_without_details` | `test_http_api.py` | [L220–L230](test_http_api.py#L220-L230) |
| `test_audit_traces_have_no_clear_figures_or_question` | `test_http_api.py` | [L241–L245](test_http_api.py#L241-L245) |
| `test_fixture_executor_is_default_and_dsn_is_not_read` | `test_postgres_executor.py` | [L136–L149](test_postgres_executor.py#L136-L149) |
| `test_explicit_activation` | `test_postgres_executor.py` | [L151–L155](test_postgres_executor.py#L151-L155) |
| `test_invalid_configurations` | `test_postgres_executor.py` | [L157–L169](test_postgres_executor.py#L157-L169) |
| `test_execute_without_authorization_context_is_always_refused` | `test_postgres_executor.py` | [L183–L184](test_postgres_executor.py#L183-L184) |
| `test_unapproved_or_forged_verdicts` | `test_postgres_executor.py` | [L186–L205](test_postgres_executor.py#L186-L205) |
| `test_scope_of_the_request_role_is_enforced` | `test_postgres_executor.py` | [L207–L211](test_postgres_executor.py#L207-L211) |
| `test_untrusted_origin_and_production_default` | `test_postgres_executor.py` | [L213–L222](test_postgres_executor.py#L213-L222) |
| `test_sql_without_registered_entries_filter_is_refused` | `test_postgres_executor.py` | [L224–L234](test_postgres_executor.py#L224-L234) |
| `test_row_limit_is_bounded` | `test_postgres_executor.py` | [L236–L238](test_postgres_executor.py#L236-L238) |
| `test_session_not_read_only_is_refused_before_the_query` | `test_postgres_executor.py` | [L261–L266](test_postgres_executor.py#L261-L266) |
| `test_row_limit_is_not_truncated` | `test_postgres_executor.py` | [L268–L272](test_postgres_executor.py#L268-L272) |
| `test_ambiguous_columns_are_rejected` | `test_postgres_executor.py` | [L274–L277](test_postgres_executor.py#L274-L277) |
| `test_database_errors_are_classified_without_details` | `test_postgres_executor.py` | [L279–L304](test_postgres_executor.py#L279-L304) |
| `test_connection_failure_is_classified` | `test_postgres_executor.py` | [L306–L312](test_postgres_executor.py#L306-L312) |
| `test_importing_never_loads_psycopg` | `test_postgres_executor.py` | [L333–L341](test_postgres_executor.py#L333-L341) |
| `test_missing_driver_is_controlled` | `test_postgres_executor.py` | [L343–L348](test_postgres_executor.py#L343-L348) |
| `test_real_mode_with_verified_identity_applies_p4_filter` | `test_postgres_executor.py` | [L370–L379](test_postgres_executor.py#L370-L379) |
| `test_verified_role_must_match_the_request` | `test_postgres_executor.py` | [L381–L386](test_postgres_executor.py#L381-L386) |
| `test_pipeline_passes_authorization_and_computes_from_returned_totals` | `test_postgres_executor.py` | [L395–L403](test_postgres_executor.py#L395-L403) |
| `test_pipeline_error_classification` | `test_postgres_executor.py` | [L405–L421](test_postgres_executor.py#L405-L421) |
| `test_untrusted_origin_in_pipeline_is_no_resoluble_without_connection` | `test_postgres_executor.py` | [L423–L428](test_postgres_executor.py#L423-L428) |
| `test_probe_runs_only_safe_catalog_queries` | `test_postgres_executor.py` | [L458–L469](test_postgres_executor.py#L458-L469) |
| `test_probe_reports_missing_privileges_and_classifies_errors` | `test_postgres_executor.py` | [L471–L481](test_postgres_executor.py#L471-L481) |

</details>
