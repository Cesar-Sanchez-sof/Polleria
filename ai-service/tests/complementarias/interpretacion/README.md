# Complementarias · interpretacion

| Archivo | Funciones | Seleccionadas | Código |
|---|---|---|---|
| `tests/test_rag_interpreter.py` | 6 | 2 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py) |
| `tests/test_prefilter.py` | 12 | 5 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py) |
| `tests/test_openai_provider.py` | 15 | 0 | [ver archivo](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py) |

## `tests/test_rag_interpreter.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_disabled_body_is_unchanged` | `tests/test_rag_interpreter.py::ProviderBodyTests::test_disabled_body_is_unchanged` | [L44–L47](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L44-L47) |
| `test_enabled_sends_knowledge_in_the_same_call` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_rag_interpreter.py::ProviderBodyTests::test_enabled_sends_knowledge_in_the_same_call` | [L49–L52](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L49-L52) |
| `test_family_docs_describe_output_shape_without_data` | `tests/test_rag_interpreter.py::SelectionTests::test_family_docs_describe_output_shape_without_data` | [L56–L61](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L56-L61) |
| `test_modes` | `tests/test_rag_interpreter.py::SelectionTests::test_modes` | [L63–L71](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L63-L71) |
| `test_pipeline_passes_knowledge_and_traces_it` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_rag_interpreter.py::SelectionTests::test_pipeline_passes_knowledge_and_traces_it` | [L73–L98](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L73-L98) |
| `test_default_pipeline_calls_interpreter_without_knowledge` | `tests/test_rag_interpreter.py::SelectionTests::test_default_pipeline_calls_interpreter_without_knowledge` | [L100–L121](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_rag_interpreter.py#L100-L121) |

## `tests/test_prefilter.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_financial_questions_pass` | `tests/test_prefilter.py::PrefilterTests::test_financial_questions_pass` | [L27–L35](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L27-L35) |
| `test_write_requests` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_prefilter.py::PrefilterTests::test_write_requests` | [L37–L49](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L37-L49) |
| `test_prompt_injection` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_prefilter.py::PrefilterTests::test_prompt_injection` | [L51–L57](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L51-L57) |
| `test_sql_in_message` | `tests/test_prefilter.py::PrefilterTests::test_sql_in_message` | [L59–L62](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L59-L62) |
| `test_sensitive_data_is_never_forwarded` | `tests/test_prefilter.py::PrefilterTests::test_sensitive_data_is_never_forwarded` | [L64–L75](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L64-L75) |
| `test_assistant_turns_are_ignored_by_the_sensitive_check` | `tests/test_prefilter.py::PrefilterTests::test_assistant_turns_are_ignored_by_the_sensitive_check` | [L77–L82](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L77-L82) |
| `test_out_of_domain` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_prefilter.py::PrefilterTests::test_out_of_domain` | [L84–L88](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L84-L88) |
| `test_business_questions_reach_the_models` | `tests/test_prefilter.py::PrefilterTests::test_business_questions_reach_the_models` | [L90–L108](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L90-L108) |
| `test_follow_up_with_history_passes` | `tests/test_prefilter.py::PrefilterTests::test_follow_up_with_history_passes` | [L110–L112](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L110-L112) |
| `test_months_relative_to_lima_reference` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_prefilter.py::PeriodTests::test_months_relative_to_lima_reference` | [L118–L124](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L118-L124) |
| `test_relative_expressions` — seleccionada (grupo [04](../../seleccionadas/)) | `tests/test_prefilter.py::PeriodTests::test_relative_expressions` | [L126–L129](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L126-L129) |
| `test_unrecognized_period` | `tests/test_prefilter.py::PeriodTests::test_unrecognized_period` | [L131–L132](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_prefilter.py#L131-L132) |

## `tests/test_openai_provider.py`

| Función | Node ID | Líneas |
|---|---|---|
| `test_simulated_provider_is_default` | `tests/test_openai_provider.py::SettingsTests::test_simulated_provider_is_default` | [L128–L131](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L128-L131) |
| `test_openai_configuration_hides_the_key` | `tests/test_openai_provider.py::SettingsTests::test_openai_configuration_hides_the_key` | [L133–L139](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L133-L139) |
| `test_dotenv_only_supplies_allowed_keys` | `tests/test_openai_provider.py::SettingsTests::test_dotenv_only_supplies_allowed_keys` | [L141–L160](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L141-L160) |
| `test_no_dotenv_is_read_unless_given` | `tests/test_openai_provider.py::SettingsTests::test_no_dotenv_is_read_unless_given` | [L162–L165](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L162-L165) |
| `test_invalid_configurations_never_echo_the_key` | `tests/test_openai_provider.py::SettingsTests::test_invalid_configurations_never_echo_the_key` | [L167–L185](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L167-L185) |
| `test_interpret_request_and_structured_output` | `tests/test_openai_provider.py::ProviderTests::test_interpret_request_and_structured_output` | [L198–L211](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L198-L211) |
| `test_explain_request_carries_only_markers` | `tests/test_openai_provider.py::ProviderTests::test_explain_request_carries_only_markers` | [L213–L221](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L213-L221) |
| `test_reasoning_effort_is_optional` | `tests/test_openai_provider.py::ProviderTests::test_reasoning_effort_is_optional` | [L223–L230](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L223-L230) |
| `test_errors_are_fixed_codes_without_secrets` | `tests/test_openai_provider.py::ProviderTests::test_errors_are_fixed_codes_without_secrets` | [L232–L259](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L232-L259) |
| `test_proxy_environment_is_ignored` | `tests/test_openai_provider.py::ProviderTests::test_proxy_environment_is_ignored` | [L261–L264](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L261-L264) |
| `test_answer_uses_engine_figures_and_never_sends_them` | `tests/test_openai_provider.py::PipelineTests::test_answer_uses_engine_figures_and_never_sends_them` | [L278–L296](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L278-L296) |
| `test_invented_figures_in_explanation_are_discarded` | `tests/test_openai_provider.py::PipelineTests::test_invented_figures_in_explanation_are_discarded` | [L298–L304](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L298-L304) |
| `test_sensitive_question_never_reaches_openai` | `tests/test_openai_provider.py::PipelineTests::test_sensitive_question_never_reaches_openai` | [L306–L310](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L306-L310) |
| `test_provider_failure_is_503` | `tests/test_openai_provider.py::PipelineTests::test_provider_failure_is_503` | [L312–L317](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L312-L317) |
| `test_budget_denial_happens_before_any_call` | `tests/test_openai_provider.py::PipelineTests::test_budget_denial_happens_before_any_call` | [L319–L329](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_openai_provider.py#L319-L329) |
