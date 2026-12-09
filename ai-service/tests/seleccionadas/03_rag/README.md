# 03 · RAG v2.1.3 (híbrido Zilliz + léxico)

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar que el corpus RAG está versionado, solo nombra tablas autorizadas y no contiene preguntas ni SQL del benchmark; que el contexto respeta el presupuesto del prompt; y que la búsqueda híbrida cae al modo léxico ante fallos sin ampliar permisos.
- **Reporte HTML:** [03_rag.html](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/03_rag.html)

| Función | Node ID | Código (líneas) | Qué verifica |
|---|---|---|---|
| `test_corpus_is_typed_versioned_and_only_names_allowlisted_tables` | `tests/test_rag_v2.py::CorpusTests::test_corpus_is_typed_versioned_and_only_names_allowlisted_tables` | [L34–L42](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_v2.py#L34-L42) | El corpus está tipado, versionado y solo nombra tablas autorizadas. |
| `test_no_benchmark_question_or_gold_sql_in_corpus` | `tests/test_rag_v2.py::CorpusTests::test_no_benchmark_question_or_gold_sql_in_corpus` | [L53–L56](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_v2.py#L53-L56) | Ninguna pregunta ni SQL Gold del benchmark está en el corpus (sin contaminación). |
| `test_v2_context_reaches_the_prompt_within_budget` | `tests/test_rag_v2.py::FreePromptIntegrationTests::test_v2_context_reaches_the_prompt_within_budget` | [L134–L144](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_v2.py#L134-L144) | El contexto v2 llega al prompt dentro del presupuesto. |
| `test_prompt_too_long_first_drops_the_context_not_a_table` | `tests/test_rag_v2.py::FreePromptIntegrationTests::test_prompt_too_long_first_drops_the_context_not_a_table` | [L146–L170](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_v2.py#L146-L170) | Si el prompt es largo, se recorta el contexto antes que una tabla. |
| `test_hybrid_fuses_both_rankings` | `tests/test_semantic_rag.py::RetrieverTests::test_hybrid_fuses_both_rankings` | [L117–L122](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_semantic_rag.py#L117-L122) | La búsqueda híbrida fusiona los rankings semántico y léxico (RRF). |
| `test_milvus_failure_falls_back_without_leaking` | `tests/test_semantic_rag.py::FactoryTests::test_milvus_failure_falls_back_without_leaking` | [L188–L199](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_semantic_rag.py#L188-L199) | Si Milvus/Zilliz falla, se usa el léxico sin filtrar detalles. |
| `test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change` | `tests/test_semantic_rag.py::PipelineIntegrationTests::test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change` | [L250–L269](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_semantic_rag.py#L250-L269) | Las relaciones recuperadas llegan al generador sin cambiar esquema ni permisos. |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/test_rag_v2.py::CorpusTests::test_corpus_is_typed_versioned_and_only_names_allowlisted_tables tests/test_rag_v2.py::CorpusTests::test_no_benchmark_question_or_gold_sql_in_corpus tests/test_rag_v2.py::FreePromptIntegrationTests::test_v2_context_reaches_the_prompt_within_budget tests/test_rag_v2.py::FreePromptIntegrationTests::test_prompt_too_long_first_drops_the_context_not_a_table tests/test_semantic_rag.py::RetrieverTests::test_hybrid_fuses_both_rankings tests/test_semantic_rag.py::FactoryTests::test_milvus_failure_falls_back_without_leaking tests/test_semantic_rag.py::PipelineIntegrationTests::test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change -v --durations=0
```

Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md).
