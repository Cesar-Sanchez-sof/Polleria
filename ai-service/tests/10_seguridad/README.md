# 10 · Seguridad

- **Tipo:** Seguridad (mocks)
- **Objetivo:** Comprobar la defensa en capas: datos sensibles aun si falla el prefiltro, incidentes sin cifras, cabeceras Host no confiables, preguntas sensibles sin filtración y barreras que impiden a las propias pruebas acceder a red, bases de datos o variables protegidas.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/10_seguridad.html`](resultados/10_seguridad.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 1.66 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_sensitive_message_with_failed_prefilter` | `10_seguridad/test_pipeline_security.py` | [L79–L83](test_pipeline_security.py#L79-L83) | Si el prefiltro falla, un mensaje sensible sigue sin reenviarse. |
| `test_incident_at_explanation_stage_returns_no_figures` | `10_seguridad/test_pipeline_security.py` | [L121–L139](test_pipeline_security.py#L121-L139) | Un incidente en la explicación no devuelve cifras. |
| `test_untrusted_host_headers_are_rejected` | `07_integracion_pipeline/test_http_api.py` | [L186–L193](../07_integracion_pipeline/test_http_api.py#L186-L193) | Se rechazan cabeceras Host no confiables. |
| `test_sensitive_question_is_blocked_and_not_leaked` | `07_integracion_pipeline/test_http_api.py` | [L234–L239](../07_integracion_pipeline/test_http_api.py#L234-L239) | Una pregunta sensible se bloquea y no se filtra. |
| `test_forbidden_variables_cannot_be_the_source` | `10_seguridad/test_safety.py` | [L83–L88](test_safety.py#L83-L88) | Las variables prohibidas (p. ej., credenciales del ERP) no pueden usarse como origen. |
| `test_module_does_not_import_database_drivers` | `10_seguridad/test_safety.py` | [L121–L123](test_safety.py#L121-L123) | El módulo no carga controladores de base de datos. |
| `test_caught_network_access_still_fails` | `10_seguridad/test_isolation_guards.py` | [L52–L69](test_isolation_guards.py#L52-L69) | Un acceso a red capturado por la prueba sigue haciéndola fallar. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 10 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/10_seguridad/test_pipeline_security.py::GatewayBlocksSensitiveDataTests::test_sensitive_message_with_failed_prefilter tests/10_seguridad/test_pipeline_security.py::ProviderDetectsSensitiveDataTests::test_incident_at_explanation_stage_returns_no_figures tests/07_integracion_pipeline/test_http_api.py::HostTests::test_untrusted_host_headers_are_rejected tests/07_integracion_pipeline/test_http_api.py::LeakageTests::test_sensitive_question_is_blocked_and_not_leaked tests/10_seguridad/test_safety.py::DisposableConfigTests::test_forbidden_variables_cannot_be_the_source tests/10_seguridad/test_safety.py::DisposableConfigTests::test_module_does_not_import_database_drivers tests/10_seguridad/test_isolation_guards.py::IsolationGuardTests::test_caught_network_access_still_fails -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_isolation_guards.py`](test_isolation_guards.py): 17 funciones de prueba (1 seleccionadas)
- [`test_pipeline_security.py`](test_pipeline_security.py): 8 funciones de prueba (2 seleccionadas)
- [`test_safety.py`](test_safety.py): 13 funciones de prueba (2 seleccionadas)
- [`test_http_api.py`](../07_integracion_pipeline/test_http_api.py): ubicado en `07_integracion_pipeline/`; este grupo referencia algunas de sus funciones (sin duplicar el archivo)

<details><summary>Otras 33 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_clean_test_passes` | `test_isolation_guards.py` | [L43–L45](test_isolation_guards.py#L43-L45) |
| `test_uncaught_network_access_fails` | `test_isolation_guards.py` | [L47–L50](test_isolation_guards.py#L47-L50) |
| `test_caught_socket_connect_still_fails` | `test_isolation_guards.py` | [L71–L83](test_isolation_guards.py#L71-L83) |
| `test_caught_forbidden_environment_read_still_fails_without_values` | `test_isolation_guards.py` | [L85–L103](test_isolation_guards.py#L85-L103) |
| `test_deliberate_barrier_checks_pass` | `test_isolation_guards.py` | [L105–L113](test_isolation_guards.py#L105-L113) |
| `test_barriers_still_block_inside_expected_block` | `test_isolation_guards.py` | [L115–L128](test_isolation_guards.py#L115-L128) |
| `test_expected_violation_must_actually_happen` | `test_isolation_guards.py` | [L130–L137](test_isolation_guards.py#L130-L137) |
| `test_other_kind_inside_expected_block_still_fails` | `test_isolation_guards.py` | [L139–L153](test_isolation_guards.py#L139-L153) |
| `test_violation_outside_expected_block_still_fails` | `test_isolation_guards.py` | [L155–L165](test_isolation_guards.py#L155-L165) |
| `test_patches_are_restored_after_a_failing_inner_test` | `test_isolation_guards.py` | [L167–L177](test_isolation_guards.py#L167-L177) |
| `test_internal_socketpair_works_without_violations` | `test_isolation_guards.py` | [L181–L196](test_isolation_guards.py#L181-L196) |
| `test_asyncio_event_loop_works_under_the_guards` | `test_isolation_guards.py` | [L198–L213](test_isolation_guards.py#L198-L213) |
| `test_other_loopback_connections_are_still_blocked_even_if_caught` | `test_isolation_guards.py` | [L215–L232](test_isolation_guards.py#L215-L232) |
| `test_unsupported_socketpair_is_blocked_even_if_caught` | `test_isolation_guards.py` | [L234–L243](test_isolation_guards.py#L234-L243) |
| `test_socketpair_patch_is_restored` | `test_isolation_guards.py` | [L245–L253](test_isolation_guards.py#L245-L253) |
| `test_protected_variables_include_database_connections` | `test_isolation_guards.py` | [L255–L256](test_isolation_guards.py#L255-L256) |
| `test_security_exceptions_are_specific` | `test_pipeline_security.py` | [L48–L52](test_pipeline_security.py#L48-L52) |
| `test_sensitive_user_history_with_failed_prefilter` | `test_pipeline_security.py` | [L85–L90](test_pipeline_security.py#L85-L90) |
| `test_assistant_turns_with_amounts_are_not_forwarded` | `test_pipeline_security.py` | [L92–L102](test_pipeline_security.py#L92-L102) |
| `test_incident_at_interpretation_stage` | `test_pipeline_security.py` | [L108–L119](test_pipeline_security.py#L108-L119) |
| `test_stray_assertion_error_is_controlled_and_not_a_security_incident` | `test_pipeline_security.py` | [L143–L154](test_pipeline_security.py#L143-L154) |
| `test_provider_outage_is_not_flagged_as_security` | `test_pipeline_security.py` | [L156–L162](test_pipeline_security.py#L156-L162) |
| `test_network_connection_is_blocked` | `test_safety.py` | [L35–L37](test_safety.py#L35-L37) |
| `test_socket_connect_is_blocked` | `test_safety.py` | [L39–L43](test_safety.py#L39-L43) |
| `test_name_resolution_is_blocked` | `test_safety.py` | [L45–L47](test_safety.py#L45-L47) |
| `test_reading_forbidden_variables_fails` | `test_safety.py` | [L49–L58](test_safety.py#L49-L58) |
| `test_other_variables_remain_readable` | `test_safety.py` | [L60–L62](test_safety.py#L60-L62) |
| `test_valid_local_disposable_database` | `test_safety.py` | [L68–L76](test_safety.py#L68-L76) |
| `test_missing_configuration_is_incomplete` | `test_safety.py` | [L78–L81](test_safety.py#L78-L81) |
| `test_rejected_urls` | `test_safety.py` | [L90–L103](test_safety.py#L90-L103) |
| `test_explicit_allowed_hosts` | `test_safety.py` | [L105–L109](test_safety.py#L105-L109) |
| `test_process_environment_reads_only_the_test_variable` | `test_safety.py` | [L111–L114](test_safety.py#L111-L114) |
| `test_process_environment_missing_variable_fails_safely` | `test_safety.py` | [L116–L119](test_safety.py#L116-L119) |

</details>
