# 07 · Integración del pipeline

- **Tipo:** Integración (mocks)
- **Objetivo:** Comprobar la integración API → orquestador → ejecutor de solo lectura: exclusión de asientos anulados, flujo completo con SQL de XiYanSQL, ausencia de resultados inventados, contrato CT-B, autenticación del canal y sesión READ ONLY con identidad verificada.
- **Reporte HTML:** [07_integracion_pipeline.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/07_integracion_pipeline.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_voided_entries_are_excluded_p4` | `tests/test_full_flow.py::SaldoFixtureExecutorTests::test_voided_entries_are_excluded_p4` | [L61–L67](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_full_flow.py#L61-L67) | Los asientos anulados no se suman (P-4). |
| `test_complete_flow_with_xiyan_real_sql` | `tests/test_full_flow.py::FullFlowTests::test_complete_flow_with_xiyan_real_sql` | [L158–L172](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_full_flow.py#L158-L172) | Flujo completo con SQL real producido por XiYanSQL. |
| `test_unsupported_or_unknown_queries_never_invent_results` | `tests/test_full_flow.py::SaldoFixtureExecutorTests::test_unsupported_or_unknown_queries_never_invent_results` | [L111–L129](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_full_flow.py#L111-L129) | Consultas no soportadas nunca inventan resultados. |
| `test_valid_query_returns_ct_b_response` | `tests/test_http_api.py::QueryTests::test_valid_query_returns_ct_b_response` | [L113–L124](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_http_api.py#L113-L124) | Una consulta válida devuelve la respuesta del contrato CT-B. |
| `test_missing_or_wrong_token_never_reaches_the_orchestrator` | `tests/test_http_api.py::AuthenticationTests::test_missing_or_wrong_token_never_reaches_the_orchestrator` | [L159–L173](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_http_api.py#L159-L173) | Sin token interno válido no se llega al orquestador. |
| `test_read_only_session_and_exact_statements` | `tests/test_postgres_executor.py::ExecutionTests::test_read_only_session_and_exact_statements` | [L241–L258](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_postgres_executor.py#L241-L258) | La sesión es READ ONLY y ejecuta exactamente las sentencias previstas. |
| `test_real_mode_requires_verified_identity` | `tests/test_postgres_executor.py::PipelineTests::test_real_mode_requires_verified_identity` | [L361–L367](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_postgres_executor.py#L361-L367) | Los datos reales exigen identidad verificada. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_full_flow.py::SaldoFixtureExecutorTests::test_voided_entries_are_excluded_p4 tests/test_full_flow.py::FullFlowTests::test_complete_flow_with_xiyan_real_sql tests/test_full_flow.py::SaldoFixtureExecutorTests::test_unsupported_or_unknown_queries_never_invent_results tests/test_http_api.py::QueryTests::test_valid_query_returns_ct_b_response tests/test_http_api.py::AuthenticationTests::test_missing_or_wrong_token_never_reaches_the_orchestrator tests/test_postgres_executor.py::ExecutionTests::test_read_only_session_and_exact_statements tests/test_postgres_executor.py::PipelineTests::test_real_mode_requires_verified_identity -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
