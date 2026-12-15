# Pruebas de Modelo R

Pruebas automatizadas del asistente financiero Modelo R (XiYanSQL + QLoRA v1.7). Están organizadas en 12 grupos
numerados (las pruebas más representativas, cada uno con su documentación y resultados) y en `complementarias/`.
En total: **61 archivos y 847 funciones de prueba** (al ejecutarse, las parametrizadas generan más casos).

```
tests/
├── conftest.py · rutas.py         configuración común (sys.path) y rutas SERVICE_ROOT / TESTS_DIR / FIXTURES
├── guards.py · *_support.py       auxiliares compartidos (barreras de aislamiento y dobles de prueba)
├── fixtures/                      datos de prueba compartidos
├── NN_<grupo>/                    test_*.py + README.md + resultados/ (HTML, salida_terminal.txt, junit.xml, metadatos.json)
└── complementarias/<area>/        demás pruebas, por funcionalidad
```

| N.º | Grupo | Documentación | Resultado | Estado |
|---|---|---|---|---|
| 01 | Validación SQL y allowlist | [README](01_validacion_sql_allowlist/README.md) | [01_validacion_sql_allowlist.html](01_validacion_sql_allowlist/resultados/01_validacion_sql_allowlist.html) | 8/8 aprobados · 2026-12-08 |
| 02 | Generación SQL (XiYanSQL + QLoRA v1.7) | [README](02_generacion_sql/README.md) | [02_generacion_sql.html](02_generacion_sql/resultados/02_generacion_sql.html) | 7/7 aprobados · 2026-12-08 |
| 03 | RAG v2.1.3 (híbrido Zilliz + léxico) | [README](03_rag/README.md) | [03_rag.html](03_rag/resultados/03_rag.html) | 7/7 aprobados · 2026-12-08 |
| 04 | Interpretación de preguntas | [README](04_interpretacion_preguntas/README.md) | [04_interpretacion_preguntas.html](04_interpretacion_preguntas/resultados/04_interpretacion_preguntas.html) | 7/7 aprobados · 2026-12-08 |
| 05 | Consultas compuestas (AI_COMPOSITE=2) | [README](05_consultas_compuestas/README.md) | [05_consultas_compuestas.html](05_consultas_compuestas/resultados/05_consultas_compuestas.html) | 13/13 aprobados · 2026-12-08 |
| 06 | Corrección semántica y reglas de negocio | [README](06_correccion_semantica_reglas/README.md) | [06_correccion_semantica_reglas.html](06_correccion_semantica_reglas/resultados/06_correccion_semantica_reglas.html) | 8/8 aprobados · 2026-12-08 |
| 07 | Integración del pipeline | [README](07_integracion_pipeline/README.md) | [07_integracion_pipeline.html](07_integracion_pipeline/resultados/07_integracion_pipeline.html) | 7/7 aprobados · 2026-12-08 |
| 08 | End-to-End simulado | [README](08_e2e_simulado/README.md) | [08_e2e_simulado.html](08_e2e_simulado/resultados/08_e2e_simulado.html) | 7/7 aprobados · 2026-12-08 |
| 09 | End-to-End real | [README](09_e2e_real/README.md) | [09_e2e_real.html](09_e2e_real/resultados/09_e2e_real.html) | 9/10 aprobados · 2026-12-08 |
| 10 | Seguridad | [README](10_seguridad/README.md) | [10_seguridad.html](10_seguridad/resultados/10_seguridad.html) | 7/7 aprobados · 2026-12-08 |
| 11 | MCP de Modelo R (OAuth, claves demo e identidad) | [README](11_mcp/README.md) | [11_mcp.html](11_mcp/resultados/11_mcp.html) | 8/8 aprobados · 2026-12-08 |
| 12 | Evaluación agéntica con LangSmith | [README](12_evaluacion_agentica_langsmith/README.md) | [12_evaluacion_agentica_langsmith.html](12_evaluacion_agentica_langsmith/resultados/12_evaluacion_agentica_langsmith.html) | 4/5 aprobados · 2026-12-09 |
| — | Pruebas complementarias | [README](complementarias/README.md) | — | 422 funciones |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
python ai-service\scripts\pruebas\generar_reportes.py                # los 10 grupos con mocks + sus HTML
python ai-service\scripts\pruebas\generar_reportes.py 05 --mostrar    # un grupo, mostrando la salida de pytest
python ai-service\scripts\pruebas\generar_indices.py                 # regenerar esta documentación
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests -q   # suite completa (mocks)
```
Las pruebas MCP necesitan el paquete `mcp` y se ejecutan con `.venv-mcp` (con `.venv` se omiten). Todas las pruebas de esta
carpeta usan mocks: `guards.py` bloquea red, base de datos y variables sensibles. Las evaluaciones con servicios reales
(EX, VES, R-VES, TS, estabilidad, E2E) están en `scripts/eval/` y `eval/sql/results/`, fuera de `tests/`.
