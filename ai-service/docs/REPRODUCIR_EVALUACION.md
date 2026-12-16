# Cómo repetir la evaluación

Esta guía explica cómo repetir las evaluaciones del asistente de IA del ERP. Indica, para cada una, qué entorno hace falta, con qué semilla y temperatura se corrió y dónde están los resultados por pregunta.

Hay tres niveles, de menor a mayor costo:

| Nivel | Qué se repite | Necesita | Tiempo |
|---|---|---|---|
| 1. Verificar lo publicado | Las cifras de los informes, a partir de los resultados por caso ya publicados | Python 3.11 (o Docker) | Segundos |
| 2. RQ1 sin GPU | El efecto del ajuste QLoRA frente al modelo base, desde las predicciones guardadas | El repositorio de entrenamiento | Segundos |
| 3. Corrida completa | Las 7 corridas de Modelo R o la evaluación de los agentes | GPU NVIDIA de 8 GB, claves de OpenAI o de Groq/Gemini, réplica de la base | 1 h por corrida de 350 |

## Repositorios y versiones evaluadas

| Repositorio | Qué contiene | Versión evaluada |
|---|---|---|
| [Cesar-Sanchez-sof/Polleria](https://github.com/Cesar-Sanchez-sof/Polleria) | ERP, `ai-service` (Modelo R), `agents-service` (Groq y Gemini), benchmark de 350 y resultados | tag `v1.0.1-evaluacion`. Esta guía, los locks y los resultados por caso se añadieron después y deben ir en el siguiente release |
| [ronaldordz7/modeloQLoRA-erp](https://github.com/ronaldordz7/modeloQLoRA-erp) | Entrenamiento QLoRA, conjuntos DEV20 y EVAL30, predicciones y script de RQ1 | release [`v1.0.1-evaluacion`](https://github.com/ronaldordz7/modeloQLoRA-erp/releases/tag/v1.0.1-evaluacion) (incluye los enlaces a los adaptadores de Hugging Face; `v1.0.0-evaluacion` es la versión anterior) |
| [ronaldordz7/xiyansql-qlora-adapters](https://huggingface.co/ronaldordz7/xiyansql-qlora-adapters) | Pesos de los adaptadores (v1.7 en el ERP, v2.1 offline) | — |

- Modelo base: `XGenerationLab/XiYanSQL-QwenCoder-7B-2504`, revisión `681ba8b35480da7fd297b40fd3bb1e709148df2b`.
- Benchmark de 350: `test/agents/text-to-sql/benchmark_cases_350.json`. Su SHA-256 está en `resumen.json` (`benchmark_sha256`). Lo comprueba `exportar_modelo_r_por_caso.py`.

## Entornos con versiones fijas

| Entorno | Dónde corre | Versiones exactas |
|---|---|---|
| `ai-service/.venv`: FastAPI, pipeline de Modelo R, RAG en CPU, evaluadores y pruebas | Windows o Linux, Python 3.11.9 | [`requirements/ai-service-lock.txt`](../requirements/ai-service-lock.txt) |
| Servidor de inferencia XiYanSQL + QLoRA (`inference_server/`) | WSL2/Linux, Python 3.12.3, CUDA 13.2, GPU de 8 GB | [`requirements/inference-lock.txt`](../requirements/inference-lock.txt) |
| MCP ERP Modelo R y MCP ERP Claude | Python 3.11.9 | [`requirements/mcp-lock.txt`](../requirements/mcp-lock.txt) |
| `agents-service`: Groq y Gemini | Python 3.11 | `agents-service/requirements.txt` (versiones fijas) |

Instalación de `ai-service` con versiones fijas:

```bash
cd ai-service
python -m venv .venv
.venv/bin/python -m pip install -r requirements/ai-service-lock.txt   # Windows: .venv\Scripts\python.exe
.venv/bin/python -m pip install --no-deps -e .
```

### Docker (parte CPU)

[`ai-service/Dockerfile`](../Dockerfile) fija Python 3.11.9 y las dependencias del lock, con `PYTHONHASHSEED=0` y `TZ=America/Lima`. No incluye el modelo de 7B, que necesita GPU. Se construye desde la raíz del repositorio:

```bash
docker build -f ai-service/Dockerfile -t polleria-ai-service:v1 .
docker run --rm polleria-ai-service:v1                       # pruebas de ai-service (las que necesitan servicios se omiten)
docker run --rm polleria-ai-service:v1 \
  python scripts/eval/exportar_modelo_r_por_caso.py --recalcular   # nivel 1
```

> Probada el 15-12-2026 en WSL Ubuntu 24.04 con Docker Engine 29.10.2:
> - El build tardó 269 s, con un contexto de 9,15 MB. La imagen ocupa 1,12 GB.
> - Sin red (`--network none`), las pruebas dieron 815 pasadas, 7 omitidas, 4 fallos y 1 error. Tres de los fallos y el error ya ocurren fuera de Docker: metadatos del esquema desactualizados y dos pruebas de `LazyDriverTests` que dependen del orden.
> - El cuarto fallo se debía a que el `.dockerignore` no incluía `modelo_r_compuestas_v2/reservado/referencias.json`; ya se corrigió.
> - Los dos recálculos del nivel 1 terminan en «Coincide con resumen.json».

## Semillas, temperatura y decodificación

| Componente | Decodificación | Semilla |
|---|---|---|
| XiYanSQL + QLoRA en el ERP (Modelo R) | Voraz: `do_sample=False`, `num_beams=1`, `max_new_tokens=256`, parada en `<\|im_end\|>`. No hay muestreo, así que la temperatura no se aplica. | No aplica (sin muestreo) |
| XiYanSQL base y QLoRA offline (DEV20, EVAL30, RQ1) | Voraz: `do_sample=False`, `num_beams=1`, `max_new_tokens=384`, `repetition_penalty=1.0` | `0`. Cada `.meta.json` de `predictions/` guarda los parámetros y hashes |
| Entrenamiento QLoRA | — | `42` (`configs/*.yaml` del repositorio de entrenamiento) |
| Intérprete de Modelo R (OpenAI `gpt-6-luna`, Responses API) | Salida JSON estricta, `reasoning effort = low`. No se envía temperatura ni semilla: el servicio usa sus valores por defecto y el resultado no es determinista. | Por eso se hicieron **7 corridas** y un **control** que reproduce las interpretaciones grabadas de la corrida 1 (`AI_EVAL_LLM_REPLAY`) |
| Explicación generativa de Modelo R | Sustituida por un texto determinista durante la evaluación | — |
| Agente Groq (`openai/gpt-oss-120b`) | `temperature=0`, `reasoning_effort=low`, `response_format=json_object` | No se envía |
| Agente Gemini (`gemini-3.5-flash-lite`) | `thinkingLevel=MINIMAL`. En Gemini 3 no se fija la temperatura; en modelos anteriores, `temperature=0` y `thinkingBudget=0`. | No se envía |
| TS (test-suite) | 60 bases aleatorias por caso, hasta 10 sintéticas | `ts_erp_v17` (por caso: `ts_erp_v17:<id>:<n>`) |
| VES y R-VES | 100 iteraciones por consulta, 3 de calentamiento, orden alternado, descarte de atípicos (±3σ) | — |
| IC95 bootstrap (RQ1) | 10 000 remuestreos | `0` |

## Nivel 1: verificar los resultados publicados

### Asistente híbrido (Modelo R), resultados por caso

Corresponden al perfil `final`: consolidada + reglas semánticas del 29-11 (`AI_ROBUST`) + «definiciones» del 30-11. No es la configuración B del 29-11. Están en [`eval/sql/results/publicado/modelo_r_350_estabilidad/`](../../eval/sql/results/publicado/modelo_r_350_estabilidad/README.md): 7 corridas independientes y el control sobre los 350 casos, con EX oficial, EX sobre la réplica, TS, VES y R-VES por caso, y el SQL generado y el validado. Para recalcular las cifras desde esos CSV:

```bash
python ai-service/scripts/eval/exportar_modelo_r_por_caso.py --recalcular
```

Resultado esperado (media ± DE de las 7 corridas): EX oficial 81,88 ± 0,99 · EX réplica 83,88 ± 0,99 · VES 81,52 ± 1,02 · R-VES 77,31 ± 1,19 · TS 66,78 ± 0,79.

Quien tenga los archivos crudos locales puede regenerar la publicación (sin argumentos) o comprobar que coincide byte a byte (`--verificar`). Esos archivos no se publican porque contienen filas de la base, trazas y grabaciones del intérprete.

### Asistente híbrido sin el adaptador QLoRA (ablación)

Está en [`eval/sql/results/publicado/modelo_r_350_sin_adaptador/`](../../eval/sql/results/publicado/modelo_r_350_sin_adaptador/README.md), con su reporte PDF. Es la corrida `control` frente a la misma corrida con XiYanSQL sin el adaptador v1.7, sobre los mismos 350 casos, con las mismas interpretaciones y la misma réplica. Para recalcular las cifras:

```bash
python ai-service/scripts/eval/exportar_modelo_r_sin_adaptador.py --recalcular
```

Resultado esperado (QLoRA v1.7 frente a sin adaptador): EX oficial 82,00 frente a 70,57 % (McNemar p = 1,1·10⁻¹⁰) · EX réplica 84,00 frente a 76,00 % · VES 81,80 frente a 71,27 · R-VES 77,33 frente a 68,24 · TS 66,29 frente a 48,86 %.

### Asistente híbrido en las 100 preguntas nuevas

Está en [`eval/sql/results/publicado/modelo_r_100_nuevas/`](../../eval/sql/results/publicado/modelo_r_100_nuevas/README.md), con su reporte PDF. Son 5 corridas con QLoRA v1.7 y 1 sin adaptador sobre la **primera versión sellada** de `eval/modelo_r_100_nuevas/` (commit `7c4bc0a`), todas sobre una réplica congelada que reproduce las referencias selladas en 100/100 casos. Para recalcular las cifras:

```bash
python ai-service/scripts/eval/exportar_modelo_r_100_nuevas.py --recalcular
```

Resultado esperado:
- Con QLoRA v1.7, media ± DE de 5 corridas: EX 64,2 ± 1,6 %, VES 60,45 ± 2,56, R-VES 56,15 ± 1,68 y TS 40,6 ± 1,3 %.
- Corrida 1 frente a sin adaptador: EX 63 frente a 62 (McNemar p = 1) y TS 39 frente a 35 (p = 0,125).

El commit `3cde833` sustituyó después ese conjunto por otras 100 preguntas diversificadas por módulo. Esa versión no tiene todavía corridas del asistente híbrido.

### Agentes Groq y Gemini

Los informes por caso, con EX y VES de cada pregunta, están en `test/agents/text-to-sql/reports/`. Se generan con `test/agents/text-to-sql/evaluate_agents.py`.

## Nivel 2: RQ1, efecto del ajuste QLoRA frente al modelo base

En el repositorio de entrenamiento, sin GPU:

```bash
./venvQLoRA/bin/python src/evaluation/rq1_por_pregunta.py
```

Lee las predicciones y los informes ya versionados (DEV20 y EVAL30; modelos base, v1.7, v2.0x y v2.1) y escribe:

- `outputs/exploratory_v20/rq1/rq1_por_pregunta.csv`: una fila por pregunta y modelo, con la entrada, el SQL Gold, el SQL del modelo, EX, EX de contrato y EM.
- `outputs/exploratory_v20/rq1/rq1_resumen.json`: EX por modelo con IC95 de Wilson, y la comparación pareada con el base: ΔEX, IC95 bootstrap y McNemar exacto.

Resultado esperado: v2.1 frente al base, ΔEX = +20,0 pp en EVAL30 (IC95 [3,3; 36,7], p = 0,070) y +35,0 pp en DEV20 (IC95 [10,0; 60,0], p = 0,039).

## Nivel 3: corridas completas

### Modelo R, 7 corridas de estabilidad

Scripts en `eval/sql/results/modelo_r_estabilidad/`:

| Script | Función |
|---|---|
| `orquestar.py` | Orden completo: réplica congelada y XiYanSQL, prueba de humo, corridas (la 1 graba las interpretaciones), control, métricas, análisis y apagado |
| `ejecutar_corrida.ps1` + `ejecutar_corrida.py` | Una corrida con el perfil `final` (`scripts/perf/perfiles_modelo_r.json`), sobre la réplica congelada en solo lectura. Opciones: `-Grabar` y `-Reproducir` |
| `metricas_wsl.sh` | EX sobre la réplica, VES, R-VES y TS de una corrida (`replica_pg.py`, `ves_erp.py`, `ts_erp.py`) |
| `analizar_estabilidad.py` | Estadísticos entre corridas y estabilidad por pregunta |

Requisitos:

- El servidor de inferencia en WSL, que se arranca con `scripts/perf/iniciar_xiyan.ps1`.
- `OPENAI_API_KEY` en `ai-service/.env`.
- La réplica congelada de PostgreSQL 16, preparada con `eval/sql/results/modelo_r_comparacion_robust/preparar_replica_congelada.py`.

El costo aproximado es de US$ 0,25 de OpenAI por corrida. Las rutas de WSL de los scripts son las de la máquina del proyecto; hay que ajustarlas si se usa otra.

### Modelo R sin el adaptador QLoRA

`experimento_sin_adaptador.py` (en la misma carpeta) arranca XiYanSQL con `iniciar_xiyan.ps1 -Adaptador sin_adaptador` (`xiyansql_base_sin_adaptador`). En ese modo se carga el modelo base con el tokenizador y la plantilla de v1.7, pero sin sus pesos QLoRA, y solo se acepta con `AI_SERVICE_EVAL_MODE=1`. Luego ejecuta los 350 casos reproduciendo en modo estricto las interpretaciones de `corrida_1`, así que no tiene costo de OpenAI. Al final calcula las métricas igual que `metricas_wsl.sh` y la comparación frente al `control`. El modo `-Adaptador base` (`xiyansql_base_sin_lora`, añadido para `eval/modelo_r_100_nuevas/ejecutar_model_r_100.ps1`) también sirve el modelo sin QLoRA, pero toma el tokenizador de la caché del modelo base; los dos son solo de evaluación.

- `ejecutar`: hace la corrida completa.
- `rehacer`: repite solo los casos sin HTTP 200.
- `comparar`: solo compara.

Después, `scripts/eval/exportar_modelo_r_sin_adaptador.py` genera el CSV, el `resumen.json` y el PDF publicados.

### Agentes Groq y Gemini

En local:

```bash
python -m test.agents.text-to-sql.evaluate_agents --report-number <n> --provider groq --start-at 1 --limit 20
```

En GitHub Actions: workflow **Evaluar agentes Text-to-SQL** (`.github/workflows/evaluate-text-to-sql.yml`), en tandas de 20 casos. Necesita los secretos `GROQ_API_KEY`, `GEMINI_API_KEY`, `DATABASE_URL_READONLY`, `AGENTS_SERVICE_INTERNAL_TOKEN` y `AI_ASSISTANT_IDENTITY_KEY`.
