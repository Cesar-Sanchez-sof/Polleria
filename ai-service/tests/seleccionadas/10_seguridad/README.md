# 10 · Seguridad

- **Tipo:** Seguridad (mocks)
- **Objetivo:** Comprobar la defensa en capas: datos sensibles aun si falla el prefiltro, incidentes sin cifras, cabeceras Host no confiables, preguntas sensibles sin filtración y barreras que impiden a las propias pruebas acceder a red, bases de datos o variables protegidas.
- **Reporte HTML:** [10_seguridad.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/10_seguridad.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_sensitive_message_with_failed_prefilter` | `tests/test_pipeline_security.py::GatewayBlocksSensitiveDataTests::test_sensitive_message_with_failed_prefilter` | [L79–L83](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_security.py#L79-L83) | Si el prefiltro falla, un mensaje sensible sigue sin reenviarse. |
| `test_incident_at_explanation_stage_returns_no_figures` | `tests/test_pipeline_security.py::ProviderDetectsSensitiveDataTests::test_incident_at_explanation_stage_returns_no_figures` | [L121–L139](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_security.py#L121-L139) | Un incidente en la explicación no devuelve cifras. |
| `test_untrusted_host_headers_are_rejected` | `tests/test_http_api.py::HostTests::test_untrusted_host_headers_are_rejected` | [L186–L193](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_http_api.py#L186-L193) | Se rechazan cabeceras Host no confiables. |
| `test_sensitive_question_is_blocked_and_not_leaked` | `tests/test_http_api.py::LeakageTests::test_sensitive_question_is_blocked_and_not_leaked` | [L234–L239](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_http_api.py#L234-L239) | Una pregunta sensible se bloquea y no se filtra. |
| `test_forbidden_variables_cannot_be_the_source` | `tests/test_safety.py::DisposableConfigTests::test_forbidden_variables_cannot_be_the_source` | [L83–L88](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_safety.py#L83-L88) | Las variables prohibidas (p. ej., credenciales del ERP) no pueden usarse como origen. |
| `test_module_does_not_import_database_drivers` | `tests/test_safety.py::DisposableConfigTests::test_module_does_not_import_database_drivers` | [L121–L123](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_safety.py#L121-L123) | El módulo no carga controladores de base de datos. |
| `test_caught_network_access_still_fails` | `tests/test_isolation_guards.py::IsolationGuardTests::test_caught_network_access_still_fails` | [L52–L69](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_isolation_guards.py#L52-L69) | Un acceso a red capturado por la prueba sigue haciéndola fallar. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_pipeline_security.py::GatewayBlocksSensitiveDataTests::test_sensitive_message_with_failed_prefilter tests/test_pipeline_security.py::ProviderDetectsSensitiveDataTests::test_incident_at_explanation_stage_returns_no_figures tests/test_http_api.py::HostTests::test_untrusted_host_headers_are_rejected tests/test_http_api.py::LeakageTests::test_sensitive_question_is_blocked_and_not_leaked tests/test_safety.py::DisposableConfigTests::test_forbidden_variables_cannot_be_the_source tests/test_safety.py::DisposableConfigTests::test_module_does_not_import_database_drivers tests/test_isolation_guards.py::IsolationGuardTests::test_caught_network_access_still_fails -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
