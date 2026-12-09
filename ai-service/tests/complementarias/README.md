# Pruebas complementarias por funcionalidad

Todas las pruebas de `ai-service/tests/` agrupadas por funcionalidad (índices; los archivos no se mueven). Las funciones que forman parte de los 12 grupos seleccionados se marcan con su grupo.

| Funcionalidad | Archivos | Funciones de prueba | De ellas, seleccionadas |
|---|---|---|---|
| [validacion sql](validacion_sql/README.md) | 5 | 38 | 8 |
| [generacion sql](generacion_sql/README.md) | 9 | 177 | 7 |
| [rag conocimiento](rag_conocimiento/README.md) | 4 | 48 | 7 |
| [interpretacion](interpretacion/README.md) | 3 | 33 | 7 |
| [consultas compuestas](consultas_compuestas/README.md) | 2 | 42 | 7 |
| [reglas semanticas](reglas_semanticas/README.md) | 4 | 62 | 8 |
| [metricas finanzas](metricas_finanzas/README.md) | 6 | 58 | 0 |
| [pipeline api](pipeline_api/README.md) | 13 | 144 | 9 |
| [e2e](e2e/README.md) | 1 | 21 | 7 |
| [seguridad auditoria](seguridad_auditoria/README.md) | 5 | 62 | 5 |
| [mcp](mcp/README.md) | 7 | 125 | 8 |
| [rendimiento](rendimiento/README.md) | 2 | 37 | 0 |
| **Total** | **61** | **847** | **73** |

Funciones de prueba (definiciones). Al ejecutarse, las parametrizadas generan más casos (ver `pytest --collect-only`).
