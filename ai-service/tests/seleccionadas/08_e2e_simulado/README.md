# 08 · End-to-End simulado

- **Tipo:** End-to-End (mocks)
- **Objetivo:** Recorrer el pipeline completo, de la pregunta a la respuesta, con modelos simulados: cifras iguales al motor determinista, texto solo con cifras verificadas, historial, intentos de escritura, fallos controlados y auditoría sin datos sensibles.
- **Reporte HTML:** [08_e2e_simulado.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/08_e2e_simulado.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_balances_match_deterministic_engine` | `tests/test_pipeline_e2e.py::ValidQuestionsTests::test_balances_match_deterministic_engine` | [L36–L50](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L36-L50) | Los saldos coinciden con el motor determinista. |
| `test_text_contains_only_verified_figures` | `tests/test_pipeline_e2e.py::ValidQuestionsTests::test_text_contains_only_verified_figures` | [L52–L68](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L52-L68) | El texto final solo contiene cifras verificadas. |
| `test_follow_up_uses_user_history_only` | `tests/test_pipeline_e2e.py::ValidQuestionsTests::test_follow_up_uses_user_history_only` | [L97–L107](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L97-L107) | Las preguntas de seguimiento usan solo el historial del usuario. |
| `test_write_attempts` | `tests/test_pipeline_e2e.py::ControlledStatesTests::test_write_attempts` | [L136–L143](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L136-L143) | Los intentos de escritura se rechazan. |
| `test_rejected_sql_never_reaches_the_executor` | `tests/test_pipeline_e2e.py::SqlSecurityTests::test_rejected_sql_never_reaches_the_executor` | [L188–L202](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L188-L202) | Un SQL rechazado nunca llega al ejecutor. |
| `test_component_failures_are_controlled` | `tests/test_pipeline_e2e.py::FailureTests::test_component_failures_are_controlled` | [L224–L241](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L224-L241) | Las fallas de componentes se controlan. |
| `test_every_request_is_audited_without_sensitive_content` | `tests/test_pipeline_e2e.py::AuditTests::test_every_request_is_audited_without_sensitive_content` | [L276–L293](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py#L276-L293) | Cada solicitud se audita sin contenido sensible. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_pipeline_e2e.py::ValidQuestionsTests::test_balances_match_deterministic_engine tests/test_pipeline_e2e.py::ValidQuestionsTests::test_text_contains_only_verified_figures tests/test_pipeline_e2e.py::ValidQuestionsTests::test_follow_up_uses_user_history_only tests/test_pipeline_e2e.py::ControlledStatesTests::test_write_attempts tests/test_pipeline_e2e.py::SqlSecurityTests::test_rejected_sql_never_reaches_the_executor tests/test_pipeline_e2e.py::FailureTests::test_component_failures_are_controlled tests/test_pipeline_e2e.py::AuditTests::test_every_request_is_audited_without_sensitive_content -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
