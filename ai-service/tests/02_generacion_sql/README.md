# 02 · Generación SQL (XiYanSQL + QLoRA v1.7)

- **Tipo:** Unitaria e integración (mocks)
- **Objetivo:** Verificar el ciclo de generación: el SQL de cada familia del entrenamiento pasa el validador real, se reescribe para la base real, las comparaciones ejecutan dos generaciones, y el texto del usuario o un SQL rechazado nunca llegan al generador ni al ejecutor.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/02_generacion_sql.html`](resultados/02_generacion_sql.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 1.27 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_every_family_training_sql_passes_the_real_validator` | `02_generacion_sql/test_query_families.py` | [L134–L145](test_query_families.py#L134-L145) | El SQL de entrenamiento de cada familia pasa el validador real. |
| `test_model_sees_training_names_and_sql_is_rewritten_for_the_real_database` | `02_generacion_sql/test_query_families.py` | [L325–L341](test_query_families.py#L325-L341) | El modelo ve los nombres del entrenamiento y el SQL se reescribe a la base real. |
| `test_period_comparison_runs_two_generations_and_computes_the_difference` | `02_generacion_sql/test_query_families.py` | [L204–L215](test_query_families.py#L204-L215) | Una comparación de periodos genera dos consultas y calcula la diferencia. |
| `test_zero_rows_is_a_successful_query_without_data_not_a_failure` | `02_generacion_sql/test_query_families.py` | [L231–L240](test_query_families.py#L231-L240) | Cero filas es una consulta correcta sin datos, no un error. |
| `test_generated_sql_is_validated_executed_and_computed` | `02_generacion_sql/test_sqlgen_pipeline.py` | [L57–L74](test_sqlgen_pipeline.py#L57-L74) | El SQL generado se valida, se ejecuta y se calcula el resultado. |
| `test_user_text_never_reaches_model_2` | `02_generacion_sql/test_sqlgen_pipeline.py` | [L122–L129](test_sqlgen_pipeline.py#L122-L129) | El texto libre del usuario nunca llega al generador SQL. |
| `test_no_rejected_sql_reaches_the_executor` | `02_generacion_sql/test_sqlgen_pipeline.py` | [L144–L172](test_sqlgen_pipeline.py#L144-L172) | Ningún SQL rechazado llega al ejecutor. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 02 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/02_generacion_sql/test_query_families.py::CatalogTests::test_every_family_training_sql_passes_the_real_validator tests/02_generacion_sql/test_query_families.py::SchemaEquivalenceTests::test_model_sees_training_names_and_sql_is_rewritten_for_the_real_database tests/02_generacion_sql/test_query_families.py::EvaluationBatteryTests::test_period_comparison_runs_two_generations_and_computes_the_difference tests/02_generacion_sql/test_query_families.py::EvaluationBatteryTests::test_zero_rows_is_a_successful_query_without_data_not_a_failure tests/02_generacion_sql/test_sqlgen_pipeline.py::HappyPathTests::test_generated_sql_is_validated_executed_and_computed tests/02_generacion_sql/test_sqlgen_pipeline.py::Model2InputTests::test_user_text_never_reaches_model_2 tests/02_generacion_sql/test_sqlgen_pipeline.py::MaliciousSqlTests::test_no_rejected_sql_reaches_the_executor -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_query_families.py`](test_query_families.py): 36 funciones de prueba (4 seleccionadas)
- [`test_sqlgen_pipeline.py`](test_sqlgen_pipeline.py): 21 funciones de prueba (3 seleccionadas)

<details><summary>Otras 50 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_catalog_is_versioned_and_anchored_in_the_training_dataset` | `test_query_families.py` | [L101–L107](test_query_families.py#L101-L107) |
| `test_prompt_reproduces_the_training_prompt_except_for_excluded_columns` | `test_query_families.py` | [L109–L132](test_query_families.py#L109-L132) |
| `test_unknown_family_or_role_without_tables_never_reaches_the_model` | `test_query_families.py` | [L147–L158](test_query_families.py#L147-L158) |
| `test_every_question_reaches_xiyansql_with_a_dynamic_request` | `test_query_families.py` | [L178–L202](test_query_families.py#L178-L202) |
| `test_grouped_comparison_treats_an_empty_month_as_zero` | `test_query_families.py` | [L217–L229](test_query_families.py#L217-L229) |
| `test_account_balance_questions_keep_the_saldo_flow` | `test_query_families.py` | [L242–L247](test_query_families.py#L242-L247) |
| `test_rows_and_names_never_reach_the_explanation_provider` | `test_query_families.py` | [L249–L257](test_query_families.py#L249-L257) |
| `test_relative_expressions` | `test_query_families.py` | [L261–L278](test_query_families.py#L261-L278) |
| `test_two_months_and_texts` | `test_query_families.py` | [L280–L283](test_query_families.py#L280-L283) |
| `test_series_picks_the_best_day_and_total` | `test_query_families.py` | [L291–L297](test_query_families.py#L291-L297) |
| `test_comparison_difference_and_counts` | `test_query_families.py` | [L299–L304](test_query_families.py#L299-L304) |
| `test_many_rows_are_capped_with_a_note` | `test_query_families.py` | [L306–L312](test_query_families.py#L306-L312) |
| `test_unexpected_columns_are_not_guessed` | `test_query_families.py` | [L314–L318](test_query_families.py#L314-L318) |
| `test_families_without_renamed_tables_are_untouched` | `test_query_families.py` | [L343–L345](test_query_families.py#L343-L345) |
| `test_date_function_used_by_the_real_model_is_accepted` | `test_query_families.py` | [L347–L353](test_query_families.py#L347-L353) |
| `test_real_model_hallucinated_column_is_rejected` | `test_query_families.py` | [L355–L364](test_query_families.py#L355-L364) |
| `test_label_alias_used_by_the_real_model` | `test_query_families.py` | [L366–L371](test_query_families.py#L366-L371) |
| `test_explicit_account_code_takes_precedence_over_a_family` | `test_query_families.py` | [L373–L379](test_query_families.py#L373-L379) |
| `test_metric_alias_is_accepted_without_guessing` | `test_query_families.py` | [L381–L386](test_query_families.py#L381-L386) |
| `test_text_markers_are_inserted_after_validation` | `test_query_families.py` | [L390–L395](test_query_families.py#L390-L395) |
| `test_each_concept_maps_to_its_own_metric` | `test_query_families.py` | [L413–L419](test_query_families.py#L413-L419) |
| `test_purchases_and_supplier_payments_are_never_interchanged` | `test_query_families.py` | [L421–L430](test_query_families.py#L421-L430) |
| `test_every_family_declares_a_known_concept` | `test_query_families.py` | [L432–L436](test_query_families.py#L432-L436) |
| `test_pipeline_uses_purchases_when_the_concept_is_purchases` | `test_query_families.py` | [L453–L460](test_query_families.py#L453-L460) |
| `test_operating_expenses_are_reported_as_not_available` | `test_query_families.py` | [L462–L466](test_query_families.py#L462-L466) |
| `test_account_balance_concept_uses_the_saldo_flow` | `test_query_families.py` | [L468–L474](test_query_families.py#L468-L474) |
| `test_concept_outside_the_closed_list_is_ignored` | `test_query_families.py` | [L476–L481](test_query_families.py#L476-L481) |
| `test_interpreter_instructions_define_every_concept` | `test_query_families.py` | [L483–L494](test_query_families.py#L483-L494) |
| `test_extended_schema_requires_history_flag_and_english_goal` | `test_query_families.py` | [L498–L502](test_query_families.py#L498-L502) |
| `test_schema_offers_only_catalog_families_or_null` | `test_query_families.py` | [L504–L515](test_query_families.py#L504-L515) |
| `test_share_of_focus_group` | `test_query_families.py` | [L525–L532](test_query_families.py#L525-L532) |
| `test_no_share_without_request` | `test_query_families.py` | [L534–L537](test_query_families.py#L534-L537) |
| `test_no_data_period` | `test_sqlgen_pipeline.py` | [L76–L78](test_sqlgen_pipeline.py#L76-L78) |
| `test_unregistered_sql_is_503_not_false_no_data` | `test_sqlgen_pipeline.py` | [L80–L86](test_sqlgen_pipeline.py#L80-L86) |
| `test_pipeline_passes_the_revalidated_role_of_each_request` | `test_sqlgen_pipeline.py` | [L90–L106](test_sqlgen_pipeline.py#L90-L106) |
| `test_role_without_scope_never_reaches_model_2` | `test_sqlgen_pipeline.py` | [L108–L113](test_sqlgen_pipeline.py#L108-L113) |
| `test_unknown_role_is_403_before_anything` | `test_sqlgen_pipeline.py` | [L115–L118](test_sqlgen_pipeline.py#L115-L118) |
| `test_accounting_rules_are_not_sent_to_model_2` | `test_sqlgen_pipeline.py` | [L131–L135](test_sqlgen_pipeline.py#L131-L135) |
| `test_sensitive_question_never_reaches_model_2` | `test_sqlgen_pipeline.py` | [L137–L140](test_sqlgen_pipeline.py#L137-L140) |
| `test_unverifiable_shapes_are_rejected_before_execution` | `test_sqlgen_pipeline.py` | [L178–L203](test_sqlgen_pipeline.py#L178-L203) |
| `test_training_shapes_are_verifiable` | `test_sqlgen_pipeline.py` | [L205–L211](test_sqlgen_pipeline.py#L205-L211) |
| `test_categories` | `test_sqlgen_pipeline.py` | [L215–L241](test_sqlgen_pipeline.py#L215-L241) |
| `test_http_api_errors_are_generic` | `test_sqlgen_pipeline.py` | [L243–L270](test_sqlgen_pipeline.py#L243-L270) |
| `test_audit_has_no_model_input_or_secrets` | `test_sqlgen_pipeline.py` | [L272–L280](test_sqlgen_pipeline.py#L272-L280) |
| `test_no_fabricated_movement_indicator` | `test_sqlgen_pipeline.py` | [L294–L301](test_sqlgen_pipeline.py#L294-L301) |
| `test_maps_training_aliases` | `test_sqlgen_pipeline.py` | [L303–L307](test_sqlgen_pipeline.py#L303-L307) |
| `test_parity_with_b1_engine_on_verified_values` | `test_sqlgen_pipeline.py` | [L309–L317](test_sqlgen_pipeline.py#L309-L317) |
| `test_no_data_only_when_no_rows` | `test_sqlgen_pipeline.py` | [L319–L320](test_sqlgen_pipeline.py#L319-L320) |
| `test_missing_required_data_is_controlled_failure` | `test_sqlgen_pipeline.py` | [L322–L337](test_sqlgen_pipeline.py#L322-L337) |
| `test_shape_errors_are_invalid_output_not_unavailability` | `test_sqlgen_pipeline.py` | [L339–L342](test_sqlgen_pipeline.py#L339-L342) |

</details>
