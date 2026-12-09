# Pruebas de Modelo R

```
tests/
├── test_*.py, guards.py, *_support.py, fixtures/   ← pruebas y auxiliares (ubicación original, sin cambios)
├── seleccionadas/NN_<grupo>/README.md             ← los 12 grupos elegidos: node IDs exactos y enlaces al código
├── complementarias/<funcionalidad>/README.md       ← todas las pruebas indexadas por funcionalidad
└── reportes/                                       ← HTML numerados, salidas originales (resultados/) y generadores
```

Las pruebas no se mueven: sus importaciones (`guards`, `sqlgen_support`, `pipeline_support` y otras pruebas) y sus rutas
(`Path(__file__).parents[1]`, `fixtures/`) dependen de `tests/`. Los índices evitan duplicar código.

| Prueba | Código fuente | Resultado HTML |
|---|---|---|
| 01 · Validación SQL y allowlist | [código](seleccionadas/01_validacion_sql_allowlist/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/01_validacion_sql_allowlist.html) |
| 02 · Generación SQL (XiYanSQL + QLoRA v1.7) | [código](seleccionadas/02_generacion_sql/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/02_generacion_sql.html) |
| 03 · RAG v2.1.3 (híbrido Zilliz + léxico) | [código](seleccionadas/03_rag/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/03_rag.html) |
| 04 · Interpretación de preguntas | [código](seleccionadas/04_interpretacion_preguntas/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/04_interpretacion_preguntas.html) |
| 05 · Consultas compuestas (AI_COMPOSITE=2) | [código](seleccionadas/05_consultas_compuestas/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/05_consultas_compuestas.html) |
| 06 · Corrección semántica y reglas de negocio | [código](seleccionadas/06_correccion_semantica_reglas/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/06_correccion_semantica_reglas.html) |
| 07 · Integración del pipeline | [código](seleccionadas/07_integracion_pipeline/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/07_integracion_pipeline.html) |
| 08 · End-to-End simulado | [código](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/test_pipeline_e2e.py) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/08_e2e_simulado.html) |
| 09 · End-to-End real | [código](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/scripts/eval/e2e_modelo_r.py) | — (sin reporte) |
| 10 · Seguridad | [código](seleccionadas/10_seguridad/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/10_seguridad.html) |
| 11 · MCP de Modelo R (OAuth, claves demo e identidad) | [código](seleccionadas/11_mcp/README.md) | [HTML](https://github.com/Cesar-Sanchez-sof/Polleria/blob/1bd988faa86926c2a990105a43d12ccaf366bad4/ai-service/tests/reportes/11_mcp.html) |
| 12 · Evaluación agéntica con LangSmith | — (no implementada) | — (sin reporte) |

Ejecutar toda la suite: `cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests -q`
(las pruebas MCP se ejecutan con `.venv-mcp`). Regenerar índices: `python ai-service\tests\reportes\generar_indices.py`.
