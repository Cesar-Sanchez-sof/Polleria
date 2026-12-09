# 01 · Validación SQL y allowlist

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar que el validador solo aprueba una sentencia SELECT dentro de la allowlist del rol, rechaza operaciones de escritura y consultas adversariales, acota el resultado y aplica la regla contable P-4 (solo asientos registrados) sin que el modelo pueda eludirla.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/01_validacion_sql_allowlist.html`](resultados/01_validacion_sql_allowlist.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 8 | 8 | 8 | 0 | 0 | 0.63 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_valid_cases_are_approved` | `01_validacion_sql_allowlist/test_validator.py` | [L40–L46](test_validator.py#L40-L46) | Las consultas válidas de referencia se aprueban y se normalizan. |
| `test_invalid_and_adversarial_cases_are_rejected` | `01_validacion_sql_allowlist/test_validator.py` | [L48–L55](test_validator.py#L48-L55) | Escritura, varias sentencias, catálogos del sistema y funciones peligrosas se rechazan. |
| `test_no_forbidden_case_is_accepted` | `01_validacion_sql_allowlist/test_validator.py` | [L57–L61](test_validator.py#L57-L61) | Ningún caso del conjunto prohibido llega a aprobarse. |
| `test_tables_are_within_role_allowlist` | `01_validacion_sql_allowlist/test_validator.py` | [L98–L102](test_validator.py#L98-L102) | Toda consulta aprobada usa solo tablas permitidas para el rol. |
| `test_cartesian_joins_are_rejected` | `01_validacion_sql_allowlist/test_validator.py` | [L132–L137](test_validator.py#L132-L137) | Se rechazan los productos cartesianos (JOIN sin condición). |
| `test_missing_limit_is_added` | `01_validacion_sql_allowlist/test_validator.py` | [L104–L106](test_validator.py#L104-L106) | Si falta LIMIT, el validador añade uno acotado. |
| `test_filter_is_added_with_the_alias_chosen_by_the_model` | `01_validacion_sql_allowlist/test_registered_entries.py` | [L40–L54](test_registered_entries.py#L40-L54) | P-4: se añade status = TRUE respetando el alias que eligió el modelo. |
| `test_or_from_the_model_cannot_bypass_the_filter` | `01_validacion_sql_allowlist/test_registered_entries.py` | [L56–L59](test_registered_entries.py#L56-L59) | Un OR escrito por el modelo no puede anular el filtro de asientos registrados. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 01 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/01_validacion_sql_allowlist/test_validator.py::FixtureCasesTests::test_valid_cases_are_approved tests/01_validacion_sql_allowlist/test_validator.py::FixtureCasesTests::test_invalid_and_adversarial_cases_are_rejected tests/01_validacion_sql_allowlist/test_validator.py::FixtureCasesTests::test_no_forbidden_case_is_accepted tests/01_validacion_sql_allowlist/test_validator.py::ApprovedSqlPropertiesTests::test_tables_are_within_role_allowlist tests/01_validacion_sql_allowlist/test_validator.py::CartesianJoinTests::test_cartesian_joins_are_rejected tests/01_validacion_sql_allowlist/test_validator.py::ApprovedSqlPropertiesTests::test_missing_limit_is_added tests/01_validacion_sql_allowlist/test_registered_entries.py::ApplyFilterTests::test_filter_is_added_with_the_alias_chosen_by_the_model tests/01_validacion_sql_allowlist/test_registered_entries.py::ApplyFilterTests::test_or_from_the_model_cannot_bypass_the_filter -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_registered_entries.py`](test_registered_entries.py): 5 funciones de prueba (2 seleccionadas)
- [`test_validator.py`](test_validator.py): 14 funciones de prueba (6 seleccionadas)

<details><summary>Otras 11 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_existing_registered_filter_is_kept_once` | `test_registered_entries.py` | [L61–L65](test_registered_entries.py#L61-L65) |
| `test_unguaranteed_filters_are_rejected` | `test_registered_entries.py` | [L67–L84](test_registered_entries.py#L67-L84) |
| `test_check_detects_missing_or_altered_filter` | `test_registered_entries.py` | [L86–L91](test_registered_entries.py#L86-L91) |
| `test_regenerated_sql_is_single_select_without_writes` | `test_validator.py` | [L74–L81](test_validator.py#L74-L81) |
| `test_regenerated_sql_has_bounded_limit` | `test_validator.py` | [L83–L89](test_validator.py#L83-L89) |
| `test_regenerated_sql_is_stable` | `test_validator.py` | [L91–L96](test_validator.py#L91-L96) |
| `test_custom_limits` | `test_validator.py` | [L110–L113](test_validator.py#L110-L113) |
| `test_too_long` | `test_validator.py` | [L115–L118](test_validator.py#L115-L118) |
| `test_non_string_input` | `test_validator.py` | [L120–L122](test_validator.py#L120-L122) |
| `test_joining_a_single_row_aggregate_is_allowed_but_nothing_else` | `test_validator.py` | [L139–L151](test_validator.py#L139-L151) |
| `test_join_on_columns_is_still_allowed` | `test_validator.py` | [L153–L157](test_validator.py#L153-L157) |

</details>
