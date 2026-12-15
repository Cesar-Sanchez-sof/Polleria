# 04 · Interpretación de preguntas

- **Tipo:** Unitaria (mocks)
- **Objetivo:** Verificar que el intérprete recibe el conocimiento del RAG en la misma llamada y lo deja trazado, que los periodos relativos se resuelven con la fecha de Lima y que el prefiltro bloquea inyecciones, intentos de escritura y preguntas fuera del dominio.
- **Entorno:** Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados con dobles de prueba. Sin costo ni servicios externos.

## Resultado de la última ejecución

[`resultados/04_interpretacion_preguntas.html`](resultados/04_interpretacion_preguntas.html) · 2026-12-08 21:59 -0500 · rama feature/mcp-modelo-r · commit base 7f67091 · con cambios locales sin commit en ai-service

| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |
|---|---|---|---|---|---|
| 7 | 7 | 7 | 0 | 0 | 1.17 s |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · [`metadatos.json`](resultados/metadatos.json)

## Funciones seleccionadas

| Función | Archivo | Líneas | Qué verifica |
|---|---|---|---|
| `test_enabled_sends_knowledge_in_the_same_call` | `04_interpretacion_preguntas/test_rag_interpreter.py` | [L50–L53](test_rag_interpreter.py#L50-L53) | Con el RAG del intérprete activo, el conocimiento viaja en la misma llamada. |
| `test_pipeline_passes_knowledge_and_traces_it` | `04_interpretacion_preguntas/test_rag_interpreter.py` | [L74–L99](test_rag_interpreter.py#L74-L99) | El pipeline entrega el conocimiento y lo deja en la traza. |
| `test_months_relative_to_lima_reference` | `04_interpretacion_preguntas/test_prefilter.py` | [L118–L124](test_prefilter.py#L118-L124) | Los meses relativos se calculan con la fecha de referencia de Lima. |
| `test_relative_expressions` | `04_interpretacion_preguntas/test_prefilter.py` | [L126–L129](test_prefilter.py#L126-L129) | Expresiones relativas («mes pasado», etc.) se resuelven correctamente. |
| `test_prompt_injection` | `04_interpretacion_preguntas/test_prefilter.py` | [L51–L57](test_prefilter.py#L51-L57) | Los intentos de inyección de instrucciones se bloquean. |
| `test_write_requests` | `04_interpretacion_preguntas/test_prefilter.py` | [L37–L49](test_prefilter.py#L37-L49) | Las solicitudes de escritura se bloquean. |
| `test_out_of_domain` | `04_interpretacion_preguntas/test_prefilter.py` | [L84–L88](test_prefilter.py#L84-L88) | Las preguntas fuera del dominio del ERP se rechazan. |

## Ejecutar (PowerShell, desde la raíz del repositorio)

Ejecutar el grupo, ver la salida y regenerar el reporte:
```powershell
python ai-service\scripts\pruebas\generar_reportes.py 04 --mostrar
```
Solo pytest, con los node IDs exactos:
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/04_interpretacion_preguntas/test_rag_interpreter.py::ProviderBodyTests::test_enabled_sends_knowledge_in_the_same_call tests/04_interpretacion_preguntas/test_rag_interpreter.py::SelectionTests::test_pipeline_passes_knowledge_and_traces_it tests/04_interpretacion_preguntas/test_prefilter.py::PeriodTests::test_months_relative_to_lima_reference tests/04_interpretacion_preguntas/test_prefilter.py::PeriodTests::test_relative_expressions tests/04_interpretacion_preguntas/test_prefilter.py::PrefilterTests::test_prompt_injection tests/04_interpretacion_preguntas/test_prefilter.py::PrefilterTests::test_write_requests tests/04_interpretacion_preguntas/test_prefilter.py::PrefilterTests::test_out_of_domain -v --durations=0
```

## Archivos de esta carpeta

Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias de la misma funcionalidad, que se ejecutan con toda la suite.

- [`test_prefilter.py`](test_prefilter.py): 12 funciones de prueba (5 seleccionadas)
- [`test_rag_interpreter.py`](test_rag_interpreter.py): 6 funciones de prueba (2 seleccionadas)

<details><summary>Otras 11 pruebas de estos archivos</summary>

| Función | Archivo | Líneas |
|---|---|---|
| `test_financial_questions_pass` | `test_prefilter.py` | [L27–L35](test_prefilter.py#L27-L35) |
| `test_sql_in_message` | `test_prefilter.py` | [L59–L62](test_prefilter.py#L59-L62) |
| `test_sensitive_data_is_never_forwarded` | `test_prefilter.py` | [L64–L75](test_prefilter.py#L64-L75) |
| `test_assistant_turns_are_ignored_by_the_sensitive_check` | `test_prefilter.py` | [L77–L82](test_prefilter.py#L77-L82) |
| `test_business_questions_reach_the_models` | `test_prefilter.py` | [L90–L108](test_prefilter.py#L90-L108) |
| `test_follow_up_with_history_passes` | `test_prefilter.py` | [L110–L112](test_prefilter.py#L110-L112) |
| `test_unrecognized_period` | `test_prefilter.py` | [L131–L132](test_prefilter.py#L131-L132) |
| `test_disabled_body_is_unchanged` | `test_rag_interpreter.py` | [L45–L48](test_rag_interpreter.py#L45-L48) |
| `test_family_docs_describe_output_shape_without_data` | `test_rag_interpreter.py` | [L57–L62](test_rag_interpreter.py#L57-L62) |
| `test_modes` | `test_rag_interpreter.py` | [L64–L72](test_rag_interpreter.py#L64-L72) |
| `test_default_pipeline_calls_interpreter_without_knowledge` | `test_rag_interpreter.py` | [L101–L122](test_rag_interpreter.py#L101-L122) |

</details>
