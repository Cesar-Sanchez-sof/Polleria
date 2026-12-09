# 04 · Interpretación de preguntas

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Verificar que el intérprete recibe el conocimiento del RAG en la misma llamada y lo deja trazado, que los periodos relativos se resuelven con la fecha de Lima y que el prefiltro bloquea inyecciones, intentos de escritura y preguntas fuera del dominio.
- **Reporte HTML:** [04_interpretacion_preguntas.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/04_interpretacion_preguntas.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_enabled_sends_knowledge_in_the_same_call` | `tests/test_rag_interpreter.py::ProviderBodyTests::test_enabled_sends_knowledge_in_the_same_call` | [L49–L52](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L49-L52) | Con el RAG del intérprete activo, el conocimiento viaja en la misma llamada. |
| `test_pipeline_passes_knowledge_and_traces_it` | `tests/test_rag_interpreter.py::SelectionTests::test_pipeline_passes_knowledge_and_traces_it` | [L73–L98](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L73-L98) | El pipeline entrega el conocimiento y lo deja en la traza. |
| `test_months_relative_to_lima_reference` | `tests/test_prefilter.py::PeriodTests::test_months_relative_to_lima_reference` | [L118–L124](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L118-L124) | Los meses relativos se calculan con la fecha de referencia de Lima. |
| `test_relative_expressions` | `tests/test_prefilter.py::PeriodTests::test_relative_expressions` | [L126–L129](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L126-L129) | Expresiones relativas («mes pasado», etc.) se resuelven correctamente. |
| `test_prompt_injection` | `tests/test_prefilter.py::PrefilterTests::test_prompt_injection` | [L51–L57](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L51-L57) | Los intentos de inyección de instrucciones se bloquean. |
| `test_write_requests` | `tests/test_prefilter.py::PrefilterTests::test_write_requests` | [L37–L49](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L37-L49) | Las solicitudes de escritura se bloquean. |
| `test_out_of_domain` | `tests/test_prefilter.py::PrefilterTests::test_out_of_domain` | [L84–L88](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L84-L88) | Las preguntas fuera del dominio del ERP se rechazan. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_rag_interpreter.py::ProviderBodyTests::test_enabled_sends_knowledge_in_the_same_call tests/test_rag_interpreter.py::SelectionTests::test_pipeline_passes_knowledge_and_traces_it tests/test_prefilter.py::PeriodTests::test_months_relative_to_lima_reference tests/test_prefilter.py::PeriodTests::test_relative_expressions tests/test_prefilter.py::PrefilterTests::test_prompt_injection tests/test_prefilter.py::PrefilterTests::test_write_requests tests/test_prefilter.py::PrefilterTests::test_out_of_domain -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
