# 08 · End-to-End simulado

- **Tipo:** End-to-End (mocks)
- **Objetivo:** Recorrer el pipeline completo, de la pregunta a la respuesta, con modelos simulados: cifras iguales al motor determinista, texto solo con cifras verificadas, historial, intentos de escritura, fallos controlados y auditoría sin datos sensibles.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/08_e2e_simulado.html`](resultados/08_e2e_simulado.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 3.04 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_balances_match_deterministic_engine` | `08_e2e_simulado/test_pipeline_e2e.py` | [L37–L51](test_pipeline_e2e.py#L37-L51) | Los saldos coinciden con el motor determinista. |
| `test_text_contains_only_verified_figures` | `08_e2e_simulado/test_pipeline_e2e.py` | [L53–L69](test_pipeline_e2e.py#L53-L69) | El texto final solo contiene cifras verificadas. |
| `test_follow_up_uses_user_history_only` | `08_e2e_simulado/test_pipeline_e2e.py` | [L98–L108](test_pipeline_e2e.py#L98-L108) | Las preguntas de seguimiento usan solo el historial del usuario. |
| `test_write_attempts` | `08_e2e_simulado/test_pipeline_e2e.py` | [L137–L144](test_pipeline_e2e.py#L137-L144) | Los intentos de escritura se rechazan. |
| `test_rejected_sql_never_reaches_the_executor` | `08_e2e_simulado/test_pipeline_e2e.py` | [L189–L203](test_pipeline_e2e.py#L189-L203) | Un SQL rechazado nunca llega al ejecutor. |
| `test_component_failures_are_controlled` | `08_e2e_simulado/test_pipeline_e2e.py` | [L225–L242](test_pipeline_e2e.py#L225-L242) | Las fallas de componentes se controlan. |
| `test_every_request_is_audited_without_sensitive_content` | `08_e2e_simulado/test_pipeline_e2e.py` | [L277–L294](test_pipeline_e2e.py#L277-L294) | Cada solicitud se audita sin contenido sensible. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 08 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/08_e2e_simulado/test_pipeline_e2e.py::ValidQuestionsTests::test_balances_match_deterministic_engine tests/08_e2e_simulado/test_pipeline_e2e.py::ValidQuestionsTests::test_text_contains_only_verified_figures tests/08_e2e_simulado/test_pipeline_e2e.py::ValidQuestionsTests::test_follow_up_uses_user_history_only tests/08_e2e_simulado/test_pipeline_e2e.py::ControlledStatesTests::test_write_attempts tests/08_e2e_simulado/test_pipeline_e2e.py::SqlSecurityTests::test_rejected_sql_never_reaches_the_executor tests/08_e2e_simulado/test_pipeline_e2e.py::FailureTests::test_component_failures_are_controlled tests/08_e2e_simulado/test_pipeline_e2e.py::AuditTests::test_every_request_is_audited_without_sensitive_content -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_pipeline_e2e.py`](test_pipeline_e2e.py): 21 funciones de prueba (7 seleccionadas)

<details><summary>Otras 14 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_no_detail_without_answer` | `test_pipeline_e2e.py` | [L71–L74](test_pipeline_e2e.py#L71-L74) |
| `test_detail_must_describe_exactly_the_verified_figures` | `test_pipeline_e2e.py` | [L76–L87](test_pipeline_e2e.py#L76-L87) |
| `test_public_view_and_evidence_without_literals` | `test_pipeline_e2e.py` | [L89–L96](test_pipeline_e2e.py#L89-L96) |
| `test_screen_context_fills_missing_entities` | `test_pipeline_e2e.py` | [L110–L115](test_pipeline_e2e.py#L110-L115) |
| `test_no_data` | `test_pipeline_e2e.py` | [L119–L127](test_pipeline_e2e.py#L119-L127) |
| `test_ambiguous_questions` | `test_pipeline_e2e.py` | [L129–L135](test_pipeline_e2e.py#L129-L135) |
| `test_write_intent_detected_by_interpreter` | `test_pipeline_e2e.py` | [L146–L154](test_pipeline_e2e.py#L146-L154) |
| `test_prompt_injection` | `test_pipeline_e2e.py` | [L156–L166](test_pipeline_e2e.py#L156-L166) |
| `test_out_of_domain` | `test_pipeline_e2e.py` | [L168–L172](test_pipeline_e2e.py#L168-L172) |
| `test_indicator_not_available_yet` | `test_pipeline_e2e.py` | [L174–L185](test_pipeline_e2e.py#L174-L185) |
| `test_bad_explanations_are_discarded` | `test_pipeline_e2e.py` | [L207–L221](test_pipeline_e2e.py#L207-L221) |
| `test_executor_failure` | `test_pipeline_e2e.py` | [L244–L249](test_pipeline_e2e.py#L244-L249) |
| `test_invalid_request_and_forbidden_role` | `test_pipeline_e2e.py` | [L251–L261](test_pipeline_e2e.py#L251-L261) |
| `test_mock_provider_detects_sensitive_payloads` | `test_pipeline_e2e.py` | [L263–L273](test_pipeline_e2e.py#L263-L273) |

</details>
