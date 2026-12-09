# 06 · Corrección semántica y reglas de negocio

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Verificar las correcciones de la versión final: comprobantes emitidos, empates en rankings, uniones externas, ventas realizadas, saldos consolidados con divisionarias, rechazo de pronósticos, proyección integral y sumas con relaciones uno a muchos.
- **Reporte HTML:** [06_correccion_semantica_reglas.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/06_correccion_semantica_reglas.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_issued_invoices_rule` | `tests/test_robust.py::test_issued_invoices_rule` | [L62–L66](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_robust.py#L62-L66) | Los importes facturados solo cuentan comprobantes emitidos. |
| `test_ties_rewrite_keeps_all_tied_groups` | `tests/test_robust.py::test_ties_rewrite_keeps_all_tied_groups` | [L131–L137](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_robust.py#L131-L137) | En un «top», se conservan todos los empatados. |
| `test_left_join_condition_goes_in_on_clause` | `tests/test_robust.py::test_left_join_condition_goes_in_on_clause` | [L85–L90](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_robust.py#L85-L90) | La condición de un LEFT JOIN va en ON, no en WHERE. |
| `test_realized_sales_replace_a_contradicting_status_filter` | `tests/test_definiciones_negocio.py::test_realized_sales_replace_a_contradicting_status_filter` | [L68–L73](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_definiciones_negocio.py#L68-L73) | «Ventas realizadas» corrige un filtro de estado contradictorio. |
| `test_consolidated_balance_includes_divisionarias` | `tests/test_definiciones_negocio.py::HierarchyRouteTest::test_consolidated_balance_includes_divisionarias` | [L303–L312](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_definiciones_negocio.py#L303-L312) | El saldo consolidado de una cuenta incluye sus divisionarias. |
| `test_forecast_is_declined_without_calling_any_model` | `tests/test_definiciones_negocio.py::ForecastTest::test_forecast_is_declined_without_calling_any_model` | [L336–L341](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_definiciones_negocio.py#L336-L341) | Los pronósticos se rechazan sin llamar a ningún modelo. |
| `test_money_question_drops_identifier_and_count` | `tests/test_integral_projection.py::test_money_question_drops_identifier_and_count` | [L60–L65](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_integral_projection.py#L60-L65) | Una pregunta de importes no devuelve identificadores ni conteos extra. |
| `test_sum_of_one_side_after_joining_many` | `tests/test_semantic_repair.py::FanoutTest::test_sum_of_one_side_after_joining_many` | [L15–L18](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_semantic_repair.py#L15-L18) | Se corrige la suma duplicada tras unir con el lado «muchos». |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_robust.py::test_issued_invoices_rule tests/test_robust.py::test_ties_rewrite_keeps_all_tied_groups tests/test_robust.py::test_left_join_condition_goes_in_on_clause tests/test_definiciones_negocio.py::test_realized_sales_replace_a_contradicting_status_filter tests/test_definiciones_negocio.py::HierarchyRouteTest::test_consolidated_balance_includes_divisionarias tests/test_definiciones_negocio.py::ForecastTest::test_forecast_is_declined_without_calling_any_model tests/test_integral_projection.py::test_money_question_drops_identifier_and_count tests/test_semantic_repair.py::FanoutTest::test_sum_of_one_side_after_joining_many -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
