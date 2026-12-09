# 01 · Validación SQL y allowlist

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar que el validador solo aprueba una sentencia SELECT dentro de la allowlist del rol, rechaza operaciones de escritura y consultas adversariales, acota el resultado y aplica la regla contable P-4 (solo asientos registrados) sin que el modelo pueda eludirla.
- **Reporte HTML:** [01_validacion_sql_allowlist.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/01_validacion_sql_allowlist.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_valid_cases_are_approved` | `tests/test_validator.py::FixtureCasesTests::test_valid_cases_are_approved` | [L39–L45](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L39-L45) | Las consultas válidas de referencia se aprueban y se normalizan. |
| `test_invalid_and_adversarial_cases_are_rejected` | `tests/test_validator.py::FixtureCasesTests::test_invalid_and_adversarial_cases_are_rejected` | [L47–L54](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L47-L54) | Escritura, varias sentencias, catálogos del sistema y funciones peligrosas se rechazan. |
| `test_no_forbidden_case_is_accepted` | `tests/test_validator.py::FixtureCasesTests::test_no_forbidden_case_is_accepted` | [L56–L60](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L56-L60) | Ningún caso del conjunto prohibido llega a aprobarse. |
| `test_tables_are_within_role_allowlist` | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_tables_are_within_role_allowlist` | [L97–L101](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L97-L101) | Toda consulta aprobada usa solo tablas permitidas para el rol. |
| `test_cartesian_joins_are_rejected` | `tests/test_validator.py::CartesianJoinTests::test_cartesian_joins_are_rejected` | [L131–L136](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L131-L136) | Se rechazan los productos cartesianos (JOIN sin condición). |
| `test_missing_limit_is_added` | `tests/test_validator.py::ApprovedSqlPropertiesTests::test_missing_limit_is_added` | [L103–L105](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_validator.py#L103-L105) | Si falta LIMIT, el validador añade uno acotado. |
| `test_filter_is_added_with_the_alias_chosen_by_the_model` | `tests/test_registered_entries.py::ApplyFilterTests::test_filter_is_added_with_the_alias_chosen_by_the_model` | [L39–L53](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L39-L53) | P-4: se añade status = TRUE respetando el alias que eligió el modelo. |
| `test_or_from_the_model_cannot_bypass_the_filter` | `tests/test_registered_entries.py::ApplyFilterTests::test_or_from_the_model_cannot_bypass_the_filter` | [L55–L58](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_registered_entries.py#L55-L58) | Un OR escrito por el modelo no puede anular el filtro de asientos registrados. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_validator.py::FixtureCasesTests::test_valid_cases_are_approved tests/test_validator.py::FixtureCasesTests::test_invalid_and_adversarial_cases_are_rejected tests/test_validator.py::FixtureCasesTests::test_no_forbidden_case_is_accepted tests/test_validator.py::ApprovedSqlPropertiesTests::test_tables_are_within_role_allowlist tests/test_validator.py::CartesianJoinTests::test_cartesian_joins_are_rejected tests/test_validator.py::ApprovedSqlPropertiesTests::test_missing_limit_is_added tests/test_registered_entries.py::ApplyFilterTests::test_filter_is_added_with_the_alias_chosen_by_the_model tests/test_registered_entries.py::ApplyFilterTests::test_or_from_the_model_cannot_bypass_the_filter -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
