# 06 · Corrección semántica y reglas de negocio

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Verificar las correcciones de la versión final: comprobantes emitidos, empates en rankings, uniones externas, ventas realizadas, saldos consolidados con divisionarias, rechazo de pronósticos, proyección integral y sumas con relaciones uno a muchos.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/06_correccion_semantica_reglas.html`](resultados/06_correccion_semantica_reglas.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 8 | 8 | 8 | 0 | 0 | 0.83 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_issued_invoices_rule` | `06_correccion_semantica_reglas/test_robust.py` | [L63–L67](test_robust.py#L63-L67) | Los importes facturados solo cuentan comprobantes emitidos. |
| `test_ties_rewrite_keeps_all_tied_groups` | `06_correccion_semantica_reglas/test_robust.py` | [L132–L138](test_robust.py#L132-L138) | En un «top», se conservan todos los empatados. |
| `test_left_join_condition_goes_in_on_clause` | `06_correccion_semantica_reglas/test_robust.py` | [L86–L91](test_robust.py#L86-L91) | La condición de un LEFT JOIN va en ON, no en WHERE. |
| `test_realized_sales_replace_a_contradicting_status_filter` | `06_correccion_semantica_reglas/test_definiciones_negocio.py` | [L69–L74](test_definiciones_negocio.py#L69-L74) | «Ventas realizadas» corrige un filtro de estado contradictorio. |
| `test_consolidated_balance_includes_divisionarias` | `06_correccion_semantica_reglas/test_definiciones_negocio.py` | [L304–L313](test_definiciones_negocio.py#L304-L313) | El saldo consolidado de una cuenta incluye sus divisionarias. |
| `test_forecast_is_declined_without_calling_any_model` | `06_correccion_semantica_reglas/test_definiciones_negocio.py` | [L337–L342](test_definiciones_negocio.py#L337-L342) | Los pronósticos se rechazan sin llamar a ningún modelo. |
| `test_money_question_drops_identifier_and_count` | `06_correccion_semantica_reglas/test_integral_projection.py` | [L61–L66](test_integral_projection.py#L61-L66) | Una pregunta de importes no devuelve identificadores ni conteos extra. |
| `test_sum_of_one_side_after_joining_many` | `06_correccion_semantica_reglas/test_semantic_repair.py` | [L16–L19](test_semantic_repair.py#L16-L19) | Se corrige la suma duplicada tras unir con el lado «muchos». |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 06 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/06_correccion_semantica_reglas/test_robust.py::test_issued_invoices_rule tests/06_correccion_semantica_reglas/test_robust.py::test_ties_rewrite_keeps_all_tied_groups tests/06_correccion_semantica_reglas/test_robust.py::test_left_join_condition_goes_in_on_clause tests/06_correccion_semantica_reglas/test_definiciones_negocio.py::test_realized_sales_replace_a_contradicting_status_filter tests/06_correccion_semantica_reglas/test_definiciones_negocio.py::HierarchyRouteTest::test_consolidated_balance_includes_divisionarias tests/06_correccion_semantica_reglas/test_definiciones_negocio.py::ForecastTest::test_forecast_is_declined_without_calling_any_model tests/06_correccion_semantica_reglas/test_integral_projection.py::test_money_question_drops_identifier_and_count tests/06_correccion_semantica_reglas/test_semantic_repair.py::FanoutTest::test_sum_of_one_side_after_joining_many -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_definiciones_negocio.py`](test_definiciones_negocio.py): 24 funciones de prueba (3 seleccionadas)
- [`test_integral_projection.py`](test_integral_projection.py): 14 funciones de prueba (1 seleccionadas)
- [`test_robust.py`](test_robust.py): 14 funciones de prueba (3 seleccionadas)
- [`test_semantic_repair.py`](test_semantic_repair.py): 10 funciones de prueba (1 seleccionadas)

<details><summary>Otras 54 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_order_state_intent` | `test_definiciones_negocio.py` | [L48–L61](test_definiciones_negocio.py#L48-L61) |
| `test_registered_orders_keep_or_add_not_cancelled` | `test_definiciones_negocio.py` | [L77–L80](test_definiciones_negocio.py#L77-L80) |
| `test_pending_orders_count` | `test_definiciones_negocio.py` | [L83–L89](test_definiciones_negocio.py#L83-L89) |
| `test_realized_sales_already_closed_is_untouched` | `test_definiciones_negocio.py` | [L92–L94](test_definiciones_negocio.py#L92-L94) |
| `test_other_tables_are_not_touched` | `test_definiciones_negocio.py` | [L97–L99](test_definiciones_negocio.py#L97-L99) |
| `test_canonical_filters_use_the_order_state` | `test_definiciones_negocio.py` | [L102–L106](test_definiciones_negocio.py#L102-L106) |
| `test_inventory_movement_questions` | `test_definiciones_negocio.py` | [L111–L121](test_definiciones_negocio.py#L111-L121) |
| `test_not_inventory_movements` | `test_definiciones_negocio.py` | [L124–L130](test_definiciones_negocio.py#L124-L130) |
| `test_movement_word_without_reason_keeps_previous_behaviour` | `test_definiciones_negocio.py` | [L133–L135](test_definiciones_negocio.py#L133-L135) |
| `test_forecast_requests` | `test_definiciones_negocio.py` | [L140–L145](test_definiciones_negocio.py#L140-L145) |
| `test_not_forecast` | `test_definiciones_negocio.py` | [L148–L153](test_definiciones_negocio.py#L148-L153) |
| `test_period_problem` | `test_definiciones_negocio.py` | [L159–L171](test_definiciones_negocio.py#L159-L171) |
| `test_account_subtree_follows_the_ledger_tree` | `test_definiciones_negocio.py` | [L188–L192](test_definiciones_negocio.py#L188-L192) |
| `test_account_reference_with_hierarchy` | `test_definiciones_negocio.py` | [L195–L204](test_definiciones_negocio.py#L195-L204) |
| `test_without_hierarchy_three_digit_accounts_keep_the_balance_route` | `test_definiciones_negocio.py` | [L207–L208](test_definiciones_negocio.py#L207-L208) |
| `test_account_sql_uses_the_exact_list_and_passes_the_validator` | `test_definiciones_negocio.py` | [L211–L222](test_definiciones_negocio.py#L211-L222) |
| `test_direct_movements_only` | `test_definiciones_negocio.py` | [L315–L320](test_definiciones_negocio.py#L315-L320) |
| `test_specific_divisionaria` | `test_definiciones_negocio.py` | [L322–L326](test_definiciones_negocio.py#L322-L326) |
| `test_unknown_account` | `test_definiciones_negocio.py` | [L328–L333](test_definiciones_negocio.py#L328-L333) |
| `test_without_the_option_the_question_follows_the_normal_flow` | `test_definiciones_negocio.py` | [L344–L347](test_definiciones_negocio.py#L344-L347) |
| `test_milvus_requires_an_explicit_collection` | `test_definiciones_negocio.py` | [L352–L361](test_definiciones_negocio.py#L352-L361) |
| `test_total_without_breakdown_collapses_to_one_sum` | `test_integral_projection.py` | [L39–L46](test_integral_projection.py#L39-L46) |
| `test_breakdown_requests_keep_the_family_shape` | `test_integral_projection.py` | [L49–L58](test_integral_projection.py#L49-L58) |
| `test_count_question_keeps_the_count` | `test_integral_projection.py` | [L69–L72](test_integral_projection.py#L69-L72) |
| `test_both_units_keep_both_metrics` | `test_integral_projection.py` | [L75–L78](test_integral_projection.py#L75-L78) |
| `test_metric_chosen_by_the_plan_wins` | `test_integral_projection.py` | [L81–L85](test_integral_projection.py#L81-L85) |
| `test_accounting_and_scalar_families_are_never_touched` | `test_integral_projection.py` | [L88–L91](test_integral_projection.py#L88-L91) |
| `test_unparseable_or_star_sql_is_left_unchanged` | `test_integral_projection.py` | [L94–L97](test_integral_projection.py#L94-L97) |
| `test_extended_account_refs` | `test_integral_projection.py` | [L102–L110](test_integral_projection.py#L102-L110) |
| `test_extended_is_opt_in` | `test_integral_projection.py` | [L113–L114](test_integral_projection.py#L113-L114) |
| `test_extended_account_refs_no_false_positives` | `test_integral_projection.py` | [L117–L123](test_integral_projection.py#L117-L123) |
| `test_free_route_drops_identifier_when_a_name_is_present` | `test_integral_projection.py` | [L128–L133](test_integral_projection.py#L128-L133) |
| `test_free_route_keeps_identifier_when_needed` | `test_integral_projection.py` | [L136–L147](test_integral_projection.py#L136-L147) |
| `test_identifier_question_is_detected` | `test_integral_projection.py` | [L150–L152](test_integral_projection.py#L150-L152) |
| `test_dimension_name_gets_its_key` | `test_robust.py` | [L32–L37](test_robust.py#L32-L37) |
| `test_entity_keys_leave_other_groupings` | `test_robust.py` | [L40–L51](test_robust.py#L40-L51) |
| `test_entity_keys_pass_the_validator` | `test_robust.py` | [L54–L58](test_robust.py#L54-L58) |
| `test_existing_filter_or_other_state_is_respected` | `test_robust.py` | [L70–L75](test_robust.py#L70-L75) |
| `test_order_amounts_exclude_cancelled_only_when_summing_items` | `test_robust.py` | [L78–L83](test_robust.py#L78-L83) |
| `test_informal_purchases_exclude_annulled` | `test_robust.py` | [L94–L96](test_robust.py#L94-L96) |
| `test_wants_all_entities` | `test_robust.py` | [L101–L108](test_robust.py#L101-L108) |
| `test_outer_join_detection` | `test_robust.py` | [L111–L114](test_robust.py#L111-L114) |
| `test_account_total_sql_uses_erp_nature_and_passes_validator` | `test_robust.py` | [L119–L127](test_robust.py#L119-L127) |
| `test_ties_rewrite_only_for_top_one_aggregates` | `test_robust.py` | [L141–L147](test_robust.py#L141-L147) |
| `test_ties_cue_is_explicit` | `test_robust.py` | [L150–L152](test_robust.py#L150-L152) |
| `test_reverse_condition_order` | `test_semantic_repair.py` | [L21–L23](test_semantic_repair.py#L21-L23) |
| `test_safe_patterns` | `test_semantic_repair.py` | [L25–L37](test_semantic_repair.py#L25-L37) |
| `test_grouped_by_many_side_is_safe` | `test_semantic_repair.py` | [L39–L51](test_semantic_repair.py#L39-L51) |
| `test_scalar_sum_is_wrapped` | `test_semantic_repair.py` | [L55–L58](test_semantic_repair.py#L55-L58) |
| `test_untouched_cases` | `test_semantic_repair.py` | [L60–L63](test_semantic_repair.py#L60-L63) |
| `test_unaliased_keeps_postgres_name` | `test_semantic_repair.py` | [L65–L66](test_semantic_repair.py#L65-L66) |
| `test_strip_only_full_enumerations_in_and` | `test_semantic_repair.py` | [L71–L83](test_semantic_repair.py#L71-L83) |
| `test_disabled_is_unchanged` | `test_semantic_repair.py` | [L104–L107](test_semantic_repair.py#L104-L107) |
| `test_enabled_sends_question` | `test_semantic_repair.py` | [L109–L112](test_semantic_repair.py#L109-L112) |

</details>
