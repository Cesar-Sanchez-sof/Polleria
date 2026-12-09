# 05 · Consultas compuestas (AI_COMPOSITE=2)

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar la mejora de consultas compuestas de la versión final: rangos continuos, comparaciones entre periodos, trimestres frente a meses, uniones agrupadas válidas, reparación de pasos y cálculos que no inventan valores.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/05_consultas_compuestas.html`](resultados/05_consultas_compuestas.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 13 | 13 | 0 | 0 | 0.85 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_continuous_ranges` | `05_consultas_compuestas/test_composite_v2.py` | [L37–L47](test_composite_v2.py#L37-L47) | Los rangos continuos de meses se interpretan como un solo intervalo. |
| `test_between_with_comparison_is_two_months` | `05_consultas_compuestas/test_composite_v2.py` | [L54–L57](test_composite_v2.py#L54-L57) | «Entre X e Y» con intención de comparar genera dos periodos. |
| `test_quarter_against_month_and_last_months_breakdown` | `05_consultas_compuestas/test_composite_v2.py` | [L73–L76](test_composite_v2.py#L73-L76) | Trimestre frente a mes y desglose de los últimos meses. |
| `test_grouped_join_passes_the_real_validator` | `05_consultas_compuestas/test_composite_v2.py` | [L146–L152](test_composite_v2.py#L146-L152) | La unión de resultados agrupados pasa el validador real. |
| `test_step_that_swaps_the_concept_is_repaired` | `05_consultas_compuestas/test_composite_v2.py` | [L87–L93](test_composite_v2.py#L87-L93) | Un paso que cambia el concepto pedido se repara. |
| `test_division_by_zero_and_missing_values_are_not_invented` | `05_consultas_compuestas/test_composite.py` | [L73–L76](test_composite.py#L73-L76) | Divisiones por cero y valores faltantes no se inventan. |
| `test_incompatible_units_are_not_combined` | `05_consultas_compuestas/test_composite.py` | [L79–L81](test_composite.py#L79-L81) | No se combinan unidades incompatibles (p. ej., soles con unidades). |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 05 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/05_consultas_compuestas/test_composite_v2.py::test_continuous_ranges tests/05_consultas_compuestas/test_composite_v2.py::test_between_with_comparison_is_two_months tests/05_consultas_compuestas/test_composite_v2.py::test_quarter_against_month_and_last_months_breakdown tests/05_consultas_compuestas/test_composite_v2.py::test_grouped_join_passes_the_real_validator tests/05_consultas_compuestas/test_composite_v2.py::test_step_that_swaps_the_concept_is_repaired tests/05_consultas_compuestas/test_composite.py::test_division_by_zero_and_missing_values_are_not_invented tests/05_consultas_compuestas/test_composite.py::test_incompatible_units_are_not_combined -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_composite.py`](test_composite.py): 20 funciones de prueba (2 seleccionadas)
- [`test_composite_v2.py`](test_composite_v2.py): 22 funciones de prueba (5 seleccionadas)

<details><summary>Otras 35 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_comparison_periods` | `test_composite.py` | [L28–L41](test_composite.py#L28-L41) |
| `test_in_progress_period_is_flagged` | `test_composite.py` | [L44–L47](test_composite.py#L44-L47) |
| `test_ambiguous_or_future_periods_return_none` | `test_composite.py` | [L50–L53](test_composite.py#L50-L53) |
| `test_operations_with_decimal` | `test_composite.py` | [L62–L70](test_composite.py#L62-L70) |
| `test_valid_plan` | `test_composite.py` | [L94–L95](test_composite.py#L94-L95) |
| `test_invalid_plans_are_rejected` | `test_composite.py` | [L98–L112](test_composite.py#L98-L112) |
| `test_period_comparison_needs_one_step_and_ignores_operations` | `test_composite.py` | [L115–L120](test_composite.py#L115-L120) |
| `test_step_questions_are_sanitized` | `test_composite.py` | [L123–L126](test_composite.py#L123-L126) |
| `test_rewrite_keeps_filters_and_moves_dates` | `test_composite.py` | [L135–L137](test_composite.py#L135-L137) |
| `test_rewrite_inclusive_end_and_refusal` | `test_composite.py` | [L140–L144](test_composite.py#L140-L144) |
| `test_single_row_detection_and_cross_join` | `test_composite.py` | [L147–L152](test_composite.py#L147-L152) |
| `test_swap_period_phrase` | `test_composite.py` | [L155–L157](test_composite.py#L155-L157) |
| `test_step_value_prefers_period_total` | `test_composite.py` | [L162–L168](test_composite.py#L162-L168) |
| `test_step_value_without_data` | `test_composite.py` | [L171–L172](test_composite.py#L171-L172) |
| `test_schema_and_instructions_unchanged_without_flag` | `test_composite.py` | [L177–L181](test_composite.py#L177-L181) |
| `test_to_output_parses_or_drops_the_plan` | `test_composite.py` | [L184–L196](test_composite.py#L184-L196) |
| `test_ratio_amount_per_quantity_is_an_amount` | `test_composite.py` | [L199–L201](test_composite.py#L199-L201) |
| `test_step_subject_has_no_period_or_digits` | `test_composite.py` | [L204–L212](test_composite.py#L204-L212) |
| `test_ranges_are_opt_in` | `test_composite_v2.py` | [L50–L51](test_composite_v2.py#L50-L51) |
| `test_monthly_breakdown_expands_all_months` | `test_composite_v2.py` | [L62–L65](test_composite_v2.py#L62-L65) |
| `test_interval_without_breakdown_is_not_a_comparison` | `test_composite_v2.py` | [L68–L70](test_composite_v2.py#L68-L70) |
| `test_accounting_only_goes_to_metric_route` | `test_composite_v2.py` | [L81–L84](test_composite_v2.py#L81-L84) |
| `test_steps_with_requested_concepts_are_kept` | `test_composite_v2.py` | [L96–L101](test_composite_v2.py#L96-L101) |
| `test_required_filters` | `test_composite_v2.py` | [L106–L115](test_composite_v2.py#L106-L115) |
| `test_literal_applied` | `test_composite_v2.py` | [L118–L121](test_composite_v2.py#L118-L121) |
| `test_focus_value_is_taken_from_the_focused_group` | `test_composite_v2.py` | [L124–L128](test_composite_v2.py#L124-L128) |
| `test_grouped_columns_and_key_join` | `test_composite_v2.py` | [L138–L143](test_composite_v2.py#L138-L143) |
| `test_missing_operations_are_reported` | `test_composite_v2.py` | [L157–L160](test_composite_v2.py#L157-L160) |
| `test_plain_meanings_fit_the_explainer_contract` | `test_composite_v2.py` | [L163–L165](test_composite_v2.py#L163-L165) |
| `test_v1_instructions_unchanged_and_v2_extends_them` | `test_composite_v2.py` | [L168–L170](test_composite_v2.py#L168-L170) |
| `test_grouped_detection_through_family_projection_wrapper` | `test_composite_v2.py` | [L173–L180](test_composite_v2.py#L173-L180) |
| `test_from_to_with_comparison_cue_compares_endpoints` | `test_composite_v2.py` | [L183–L187](test_composite_v2.py#L183-L187) |
| `test_filter_on_a_table_the_query_does_not_read_is_not_injected` | `test_composite_v2.py` | [L190–L198](test_composite_v2.py#L190-L198) |
| `test_named_value_for_results_without_primary` | `test_composite_v2.py` | [L201–L207](test_composite_v2.py#L201-L207) |
| `test_period_shapes_ignore_only_dates` | `test_composite_v2.py` | [L210–L214](test_composite_v2.py#L210-L214) |

</details>
