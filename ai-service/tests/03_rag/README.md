# 03 · RAG v2.1.3 (híbrido Zilliz + léxico)

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Comprobar que el corpus RAG está versionado, solo nombra tablas autorizadas y no contiene preguntas ni SQL del benchmark; que el contexto respeta el presupuesto del prompt; y que la búsqueda híbrida cae al modo léxico ante fallos sin ampliar permisos.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/03_rag.html`](resultados/03_rag.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 1.04 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_corpus_is_typed_versioned_and_only_names_allowlisted_tables` | `03_rag/test_rag_v2.py` | [L35–L43](test_rag_v2.py#L35-L43) | El corpus está tipado, versionado y solo nombra tablas autorizadas. |
| `test_no_benchmark_question_or_gold_sql_in_corpus` | `03_rag/test_rag_v2.py` | [L54–L57](test_rag_v2.py#L54-L57) | Ninguna pregunta ni SQL Gold del benchmark está en el corpus (sin contaminación). |
| `test_v2_context_reaches_the_prompt_within_budget` | `03_rag/test_rag_v2.py` | [L135–L145](test_rag_v2.py#L135-L145) | El contexto v2 llega al prompt dentro del presupuesto. |
| `test_prompt_too_long_first_drops_the_context_not_a_table` | `03_rag/test_rag_v2.py` | [L147–L171](test_rag_v2.py#L147-L171) | Si el prompt es largo, se recorta el contexto antes que una tabla. |
| `test_hybrid_fuses_both_rankings` | `03_rag/test_semantic_rag.py` | [L118–L123](test_semantic_rag.py#L118-L123) | La búsqueda híbrida fusiona los rankings semántico y léxico (RRF). |
| `test_milvus_failure_falls_back_without_leaking` | `03_rag/test_semantic_rag.py` | [L189–L200](test_semantic_rag.py#L189-L200) | Si Milvus/Zilliz falla, se usa el léxico sin filtrar detalles. |
| `test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change` | `03_rag/test_semantic_rag.py` | [L251–L270](test_semantic_rag.py#L251-L270) | Las relaciones recuperadas llegan al generador sin cambiar esquema ni permisos. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 03 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/03_rag/test_rag_v2.py::CorpusTests::test_corpus_is_typed_versioned_and_only_names_allowlisted_tables tests/03_rag/test_rag_v2.py::CorpusTests::test_no_benchmark_question_or_gold_sql_in_corpus tests/03_rag/test_rag_v2.py::FreePromptIntegrationTests::test_v2_context_reaches_the_prompt_within_budget tests/03_rag/test_rag_v2.py::FreePromptIntegrationTests::test_prompt_too_long_first_drops_the_context_not_a_table tests/03_rag/test_semantic_rag.py::RetrieverTests::test_hybrid_fuses_both_rankings tests/03_rag/test_semantic_rag.py::FactoryTests::test_milvus_failure_falls_back_without_leaking tests/03_rag/test_semantic_rag.py::PipelineIntegrationTests::test_retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_rag_v2.py`](test_rag_v2.py): 14 funciones de prueba (4 seleccionadas)
- [`test_semantic_rag.py`](test_semantic_rag.py): 16 funciones de prueba (3 seleccionadas)

<details><summary>Otras 23 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_evidence_only_names_existing_columns_of_its_tables` | `test_rag_v2.py` | [L45–L52](test_rag_v2.py#L45-L52) |
| `test_plan_mode_is_subordinated_to_the_prompt_tables` | `test_rag_v2.py` | [L61–L67](test_rag_v2.py#L61-L67) |
| `test_plan_modes_respect_k_and_order` | `test_rag_v2.py` | [L69–L77](test_rag_v2.py#L69-L77) |
| `test_naive_mode_ignores_the_plan` | `test_rag_v2.py` | [L79–L82](test_rag_v2.py#L79-L82) |
| `test_operations_from_request` | `test_rag_v2.py` | [L84–L86](test_rag_v2.py#L84-L86) |
| `test_without_context_evidence_is_unchanged` | `test_rag_v2.py` | [L90–L94](test_rag_v2.py#L90-L94) |
| `test_context_is_appended_whole_after_unchanged_v1_evidence` | `test_rag_v2.py` | [L96–L104](test_rag_v2.py#L96-L104) |
| `test_v1_default_prompt_has_no_v2_context` | `test_rag_v2.py` | [L126–L133](test_rag_v2.py#L126-L133) |
| `test_flags_are_validated` | `test_rag_v2.py` | [L175–L182](test_rag_v2.py#L175-L182) |
| `test_replay_cache_persists_structured_outputs_only` | `test_rag_v2.py` | [L184–L196](test_rag_v2.py#L184-L196) |
| `test_corpus_includes_only_synthetic_approved_sources` | `test_semantic_rag.py` | [L92–L101](test_semantic_rag.py#L92-L101) |
| `test_fingerprint_detects_any_change` | `test_semantic_rag.py` | [L103–L108](test_semantic_rag.py#L103-L108) |
| `test_queries_use_the_query_prefix_and_passages_the_passage_prefix` | `test_semantic_rag.py` | [L112–L116](test_semantic_rag.py#L112-L116) |
| `test_fallback_to_lexical_when_semantic_fails_or_is_empty` | `test_semantic_rag.py` | [L125–L142](test_semantic_rag.py#L125-L142) |
| `test_default_is_lexical` | `test_semantic_rag.py` | [L146–L149](test_semantic_rag.py#L146-L149) |
| `test_semantic_mode_is_lazy_hybrid_with_fallback` | `test_semantic_rag.py` | [L151–L158](test_semantic_rag.py#L151-L158) |
| `test_semantic_mode_falls_back_when_model_is_missing` | `test_semantic_rag.py` | [L160–L167](test_semantic_rag.py#L160-L167) |
| `test_milvus_requires_the_approved_corpus` | `test_semantic_rag.py` | [L169–L172](test_semantic_rag.py#L169-L172) |
| `test_milvus_search_returns_only_local_approved_fragments` | `test_semantic_rag.py` | [L174–L187](test_semantic_rag.py#L174-L187) |
| `test_upsert_only_approved_fragments` | `test_semantic_rag.py` | [L204–L219](test_semantic_rag.py#L204-L219) |
| `test_modes_and_remote_disabled_by_default` | `test_semantic_rag.py` | [L226–L230](test_semantic_rag.py#L226-L230) |
| `test_milvus_requires_credentials_and_corpus_approval` | `test_semantic_rag.py` | [L232–L245](test_semantic_rag.py#L232-L245) |
| `test_importing_does_not_load_onnxruntime_or_pymilvus` | `test_semantic_rag.py` | [L274–L297](test_semantic_rag.py#L274-L297) |

</details>
