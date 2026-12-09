# 05 · Consultas compuestas (AI_COMPOSITE=2)

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar la mejora de consultas compuestas de la versión final: rangos continuos, comparaciones entre periodos, trimestres frente a meses, uniones agrupadas válidas, reparación de pasos y cálculos que no inventan valores.
- **Reporte HTML:** [05_consultas_compuestas.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/05_consultas_compuestas.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_continuous_ranges` | `tests/test_composite_v2.py::test_continuous_ranges` | [L36–L46](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite_v2.py#L36-L46) | Los rangos continuos de meses se interpretan como un solo intervalo. |
| `test_between_with_comparison_is_two_months` | `tests/test_composite_v2.py::test_between_with_comparison_is_two_months` | [L53–L56](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite_v2.py#L53-L56) | «Entre X e Y» con intención de comparar genera dos periodos. |
| `test_quarter_against_month_and_last_months_breakdown` | `tests/test_composite_v2.py::test_quarter_against_month_and_last_months_breakdown` | [L72–L75](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite_v2.py#L72-L75) | Trimestre frente a mes y desglose de los últimos meses. |
| `test_grouped_join_passes_the_real_validator` | `tests/test_composite_v2.py::test_grouped_join_passes_the_real_validator` | [L145–L151](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite_v2.py#L145-L151) | La unión de resultados agrupados pasa el validador real. |
| `test_step_that_swaps_the_concept_is_repaired` | `tests/test_composite_v2.py::test_step_that_swaps_the_concept_is_repaired` | [L86–L92](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite_v2.py#L86-L92) | Un paso que cambia el concepto pedido se repara. |
| `test_division_by_zero_and_missing_values_are_not_invented` | `tests/test_composite.py::test_division_by_zero_and_missing_values_are_not_invented` | [L73–L76](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite.py#L73-L76) | Divisiones por cero y valores faltantes no se inventan. |
| `test_incompatible_units_are_not_combined` | `tests/test_composite.py::test_incompatible_units_are_not_combined` | [L79–L81](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_composite.py#L79-L81) | No se combinan unidades incompatibles (p. ej., soles con unidades). |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_composite_v2.py::test_continuous_ranges tests/test_composite_v2.py::test_between_with_comparison_is_two_months tests/test_composite_v2.py::test_quarter_against_month_and_last_months_breakdown tests/test_composite_v2.py::test_grouped_join_passes_the_real_validator tests/test_composite_v2.py::test_step_that_swaps_the_concept_is_repaired tests/test_composite.py::test_division_by_zero_and_missing_values_are_not_invented tests/test_composite.py::test_incompatible_units_are_not_combined -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
