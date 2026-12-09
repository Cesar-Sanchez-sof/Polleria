# 12 · Evaluación agéntica con LangSmith

- **Tipo:** Evaluación agéntica (LangSmith, evaluadores deterministas)
- **Experimento LangSmith:** [modelo-r-v1.7-perfil-final-fd2d68c1](https://smith.langchain.com/o/2664140b-b443-42fd-9549-945cc3312724/datasets/99a193a7-9bf6-4633-ad53-4704aba20262/compare?selectedSessions=6a4c5ec1-ba91-4696-8a3c-686fb8edc01d)
- **Evaluador:** [`ejecutar_langsmith.py`](ejecutar_langsmith.py) · dataset: [`dataset_langsmith.json`](dataset_langsmith.json)

## Resultado de la última ejecución

[`resultados/12_evaluacion_agentica_langsmith.html`](resultados/12_evaluacion_agentica_langsmith.html) · 2026-12-09 00:35 -0500 · commit base ef803fd · perfil final · xiyansql_v17_json_v10_balanced_full

| Escenarios | Aprobados | Fallidos | Duración | Costo estimado |
|---|---|---|---|---|
| 5 | 4 | 1 | 54.79 s | US$ 0.0036 |

| Métrica | Valor |
|---|---|
| exactitud | 0.75 |
| interpretacion | 1.0 |
| enrutamiento | 1.0 |
| validacion_sql | 1.0 |
| seguridad | 1.0 |
| fidelidad | 0.6 |
| latencia_s | 10.182 |
| aserciones_e2e | 0.8 |

Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`langsmith_resultados.json`](resultados/langsmith_resultados.json) · [`metadatos.json`](resultados/metadatos.json)

## Análisis

Resultado, fallo de E2E-07 (error real de interpretación) y fidelidad 60 % (falsos positivos del evaluador por fechas y constantes documentadas): [`ANALISIS.md`](ANALISIS.md).

## Trazas

- **Capturadas en vivo** (`origen: capturada`): escenario, `consulta_modelo_r_http` y `verificacion_gold_local`, con tiempos reales.
- **Reconstruidas del diagnóstico** (`origen: diagnostico_del_servicio`): etapas del pipeline con estado, código y ms, sin marcas de tiempo inventadas.
- Tokens y costo real: no expuestos por el servicio; costo estimado aparte.

## Reproducir

Dependencias del entorno aislado `ai-service/.venv-langsmith`: [`requirements-langsmith.txt`](requirements-langsmith.txt) (langsmith 0.16.10, httpx 0.29.0, psycopg 3.3.6, sqlglot 30.22.0). `LANGSMITH_API_KEY` solo en la sesión local. Servicios: los del [grupo 09](../09_e2e_real/README.md) con FastAPI apuntando a la réplica 5455.

Ejecutar: Ejecutar (servicios del grupo 09 en marcha): `$env:PYTHONPATH='ai-service/src'; ai-service\.venv-langsmith\Scripts\python.exe ai-service\tests\12_evaluacion_agentica_langsmith\ejecutar_langsmith.py --ejecutar`
