# Verificación de la imagen Docker de ai-service (15-12-2026)

Esta verificación responde a la observación «un Dockerfile o archivo de versiones fijas para ai-service». Comprueba que el Dockerfile y los archivos de versiones fijas no solo existen, sino que funcionan: la imagen se construye, las pruebas corren dentro del contenedor y las cifras publicadas se recalculan con el mismo resultado.

Evidencia completa (registros, salidas y `SHA256SUMS`): [`eval/sql/results/publicado/verificacion_docker_ai_service_20261215/`](../../eval/sql/results/publicado/verificacion_docker_ai_service_20261215/).

## Qué se verificó

| Elemento | Ubicación | Estado |
|---|---|---|
| Dockerfile | `ai-service/Dockerfile` | `python:3.11.9-slim-bookworm`, `PYTHONHASHSEED=0`, `TZ=America/Lima`, usuario sin privilegios |
| Contexto del build | `ai-service/Dockerfile.dockerignore` | Se aplica: contexto de 9,15 MB frente a 1,3 GB del repositorio |
| Versiones fijas, parte CPU | `ai-service/requirements/ai-service-lock.txt` | 67 de 67 paquetes con `==` |
| Versiones fijas, parte GPU | `ai-service/requirements/inference-lock.txt` | 113 de 113 paquetes con `==` (`torch==2.13.0+cu132`, `transformers==5.17.0`, `peft==0.21.0`, `bitsandbytes==0.50.2`) |
| Versiones fijas, MCP | `ai-service/requirements/mcp-lock.txt` | 32 de 32 paquetes con `==` |
| Guía | `ai-service/docs/REPRODUCIR_EVALUACION.md` | Semillas, temperatura y decodificación de cada componente |

## Entorno

- Commit evaluado: `aee50b9`, rama `feature/ablacion-sin-adaptador`. El build se hizo sobre una copia del repositorio, que no se modificó.
- Ubuntu 24.04.5 en WSL 2 (amd64).
- Docker Engine 29.10.2 y buildx 0.39.1, instalados desde el repositorio oficial de Docker.

## Resultados

| Paso | Comando | Resultado |
|---|---|---|
| Build | `docker build -f ai-service/Dockerfile -t polleria-ai-service:v1 .` | Correcto en **269 s**. Imagen `255a5e24cdb9`: 1,12 GB en disco, 253 MB de contenido. El lock, generado en Windows, se instala sin errores en Linux |
| Pruebas sin red ni base de datos | `docker run --rm --network none polleria-ai-service:v1` | **815 pasan**, 7 omitidas, 4 fallos y 1 error, 1 051 subpruebas correctas (10,8 s) |
| Nivel 1: 7 corridas | `… python scripts/eval/exportar_modelo_r_por_caso.py --recalcular` | **Coincide con resumen.json**: EX oficial 81,877 ± 0,986; EX réplica 83,877 ± 0,986; VES 81,524 ± 1,022; TS 66,776 ± 0,786 |
| Nivel 1: sin adaptador | `… python scripts/eval/exportar_modelo_r_sin_adaptador.py --recalcular` | **Coincide con resumen.json**: EX oficial 82,00 (QLoRA v1.7) frente a 70,57 (sin adaptador); TS 66,29 frente a 48,86; McNemar exacto p = 1,13·10⁻¹⁰ (EX oficial) |

El Nivel 1 no repite el experimento: recalcula las métricas a partir de los resultados por pregunta ya publicados y comprueba que coinciden con los resúmenes. No necesita GPU, base de datos ni OpenAI.

## Fallos de las pruebas

| Prueba | Causa | ¿Conocido? |
|---|---|---|
| `test_schema_metadata::test_committed_metadata_matches_current_schema` | Metadatos del esquema desactualizados | Sí, también falla fuera de Docker |
| `test_postgres_executor::LazyDriverTests::test_importing_never_loads_psycopg` | Depende del orden de las pruebas | Sí |
| `test_postgres_executor::LazyDriverTests::test_missing_driver_is_controlled`, que además da el error | Depende del orden de las pruebas | Sí |
| `test_gold_semantics::test_sold_units_reference_counts_only_closed_orders` | El `.dockerignore` excluye `eval/sql/results/` salvo `publicado/`, y la prueba lee `eval/sql/results/modelo_r_compuestas_v2/reservado/referencias.json`, que sí está versionado | **No: solo falla en Docker**. Se corrige añadiendo esa ruta como excepción en el `.dockerignore` |

## Cómo repetirlo

```bash
docker build -f ai-service/Dockerfile -t polleria-ai-service:v1 .
docker run --rm --network none polleria-ai-service:v1
docker run --rm --network none polleria-ai-service:v1 python scripts/eval/exportar_modelo_r_por_caso.py --recalcular
docker run --rm --network none polleria-ai-service:v1 python scripts/eval/exportar_modelo_r_sin_adaptador.py --recalcular
```
