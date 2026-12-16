# Asistente de IA del ERP (Modelo R): cómo funciona y cómo se pone en marcha

Guía de entrada para quien documente o mantenga la parte de IA del ERP. Resume la arquitectura, el recorrido de una
pregunta, cómo se enciende todo en el PC donde se desarrolló y cómo se comprueba que funciona. Los detalles de cada
pieza están en los documentos enlazados al final.

## 1. Piezas y puertos

```
Navegador ──► ERP Next.js :3000 ──/api/assistant──► FastAPI ai-service :8002 ──► XiYanSQL + QLoRA v1.7 :8011 (WSL, GPU)
                    │                                      │
                    │                                      ├──► OpenAI (interpretar y explicar; nunca ve filas)
                    │                                      ├──► Zilliz Cloud (RAG v2.1.3: conocimiento y ejemplos SQL)
                    │                                      └──► Neon PostgreSQL (rol de SOLO LECTURA)
                    └──► Neon PostgreSQL (Prisma, rol del ERP)

Cliente MCP (Claude Desktop, Inspector) ──► MCP "ERP Modelo R" :8100 o stdio ──► FastAPI :8002
Claude Desktop ──stdio──► MCP "ERP Claude" (Claude escribe el SQL; el servidor valida y ejecuta en solo lectura)
```

| Pieza | Dónde está | Puerto | Qué hace |
|---|---|---|---|
| ERP web | raíz del repo (`app/`, `lib/`) | 3000 | Next.js. El chatbot llama a `app/api/assistant/route.ts`, que firma la identidad del usuario y reenvía a FastAPI (`lib/ai-assistant/proxy.ts`). |
| ai-service (FastAPI) | `ai-service/src/ai_service/` | 8002 | Orquesta la respuesta (`orchestrator/pipeline.py`). Endpoints `GET /v1/health` y `POST /v1/queries`. Solo acepta `127.0.0.1`. |
| XiYanSQL + QLoRA v1.7 | `ai-service/inference_server/` (código) + modelo y adaptador en WSL | 8011 | Genera el SQL candidato. Corre en WSL con GPU. |
| MCP "ERP Modelo R" | `ai-service/src/ai_service/mcp_server/` | 8100 (HTTP) o stdio | Expone `consultar_erp`, `estado_erp` y `estado_mcp`. Solo llama a FastAPI. Doc: [mcp/README.md](mcp/README.md). |
| MCP "ERP Claude" | `ai-service/src/ai_service/mcp_claude/` | stdio (8101 solo para Claude.ai) | El propio Claude redacta el SQL. Doc: [mcp_claude/README.md](mcp_claude/README.md). |
| agents-service | `agents-service/` (despliegue aparte, Render) | — | Agentes de solo lectura Gemini y GPT OSS (Groq), que el chatbot ofrece junto a Modelo R. No depende de `ai-service`. Doc: [agents-service/README.md](../../agents-service/README.md). |

## 2. Recorrido de una pregunta (`POST /v1/queries`)

Implementado en `ai-service/src/ai_service/orchestrator/pipeline.py`:

1. **Contrato e identidad.** Se valida la petición y la firma del ERP (`AI_ASSISTANT_IDENTITY_KEY`) y se revalida el rol del usuario.
2. **Prefiltro** sin modelos (`orchestrator/prefilter.py`): rechaza lo que no es una consulta del negocio o es sensible.
3. **Interpretación** (OpenAI, tarea `interpretar`): intención, período y cuenta. El período y la cuenta se resuelven en el backend (`orchestrator/periods.py`).
4. **Recuperación (RAG)** híbrida, Zilliz y léxica (`retrieval/hybrid.py`), sobre el corpus de `ai-service/knowledge/`.
5. **SQL candidato** con XiYanSQL + QLoRA (`sqlgen/`), con reglas de negocio y reparación semántica según el perfil.
6. **Validación** (`validation/validator.py`): solo `SELECT`, solo las tablas y columnas de la allowlist y control de *fan-out*. Si rechaza, **no se ejecuta nada**.
7. **Ejecución** (`execution/postgres_readonly.py`): transacción `READ ONLY`, límite de tiempo y de filas, con un rol de solo lectura.
8. **Motor financiero y explicación** (`finance/`, `explanation/markers.py`): las cifras salen solo de la base. OpenAI (tarea `explicar`) redacta el texto con marcadores verificados y no puede inventar cifras.
9. **Auditoría minimizada** (`audit/`): etapas, tiempos y códigos; nunca el prompt, las filas ni la salida del modelo.

Las definiciones de negocio (ventas, facturación, cobros, saldos) y las banderas de cada perfil están en
[modelo_r/DEFINICIONES_Y_CONFIGURACION_FINAL.md](modelo_r/DEFINICIONES_Y_CONFIGURACION_FINAL.md).

## 3. Requisitos del PC

Lo que **no** está en GitHub y hay que tener en local:

- **WSL** con el entorno del modelo y los pesos de XiYanSQL y el adaptador QLoRA v1.7. Las rutas exactas están en `ai-service/scripts/perf/iniciar_xiyan.ps1`. Necesita una GPU NVIDIA con VRAM libre.
- **Entornos de Python** dentro de `ai-service/`:
  - `.venv` para FastAPI y las pruebas. Se instala desde `pyproject.toml`, con `pip install -e .[dev]`.
  - `.venv-mcp` para el MCP ERP Modelo R. Se instala desde `requirements/mcp-lock.txt`; ver [mcp/README.md](mcp/README.md).
  - `.venv-mcp-claude` para el MCP ERP Claude, con las mismas dependencias que `.venv-mcp` más `sqlglot`, que usan los módulos de auditoría y de consultas compuestas.
- **Node.js 20+** y `npm install` en la raíz.
- **Archivos de configuración** (todos ignorados por Git; pide los valores al responsable, nunca los subas):

| Archivo | Variables (solo nombres) |
|---|---|
| `.env.local` (raíz) | `DATABASE_URL`, `SESSION_SECRET`, `AI_SERVICE_URL`, `AI_SERVICE_INTERNAL_TOKEN`, `AI_ASSISTANT_IDENTITY_KEY`, `AI_ASSISTANT_DEMO` |
| `ai-service/.env` | `OPENAI_API_KEY`, `OPENAI_MODEL`, `DATABASE_URL_READONLY`, `ZILLIZ_CLOUD_URI`, `ZILLIZ_CLOUD_TOKEN`, `AI_RAG_*`, `AI_SERVICE_INTERNAL_TOKEN`, `AI_ASSISTANT_IDENTITY_KEY`, `AI_ASSISTANT_AUDIT_HMAC_KEY`, `AI_MCP_*`, `MCP_IDENTITY_DSN` |
| `ai-service/.env.mcp` | `MCP_DEV_USER_ID`, `MCP_OAUTH_ISSUER`, `MCP_OAUTH_RESOURCE`, `MCP_IDENTITY_MAP`, `MCP_DEMO_KEYS_ENABLED` |
| `ai-service/.env.mcp-claude` | `MCP_CLAUDE_DSN`, `MCP_CLAUDE_DSN_REMOTO`, `MCP_CLAUDE_HTTP_PORT`, `MCP_CLAUDE_OAUTH_RESOURCE`, `MCP_CLAUDE_DEMO_KEYS_ENABLED` |

Plantillas: `.env.example.front` en la raíz y `ai-service/.env.example`.

## 4. Encender todo (PowerShell)

### 4.1 Modelo R: XiYanSQL + FastAPI
```powershell
cd ai-service
.\scripts\presentacion\presentacion.ps1 estado                 # solo lectura: qué está en marcha
.\scripts\presentacion\presentacion.ps1 servicios -Perfil final
```
- Abre **dos ventanas visibles**: XiYanSQL (WSL, carga del modelo de 30 a 60 s) y FastAPI.
- El script espera a que `http://127.0.0.1:8002/v1/health` responda `200`. Nunca arranca un servicio cuyo puerto ya está ocupado.
- `-Perfil estable` reproduce el comportamiento anterior, sin las mejoras de Modelo R.
- Con `-ConNgrok` además publica FastAPI para el ERP desplegado en Vercel. Ver [mcp/PRESENTACION.md](mcp/PRESENTACION.md).

### 4.2 ERP web
```powershell
cd ..                       # raíz del repositorio
npm install
npx prisma generate         # si npm bloqueó los scripts de instalación ("allow-scripts")
npx next dev -p 3000        # arranque SIN sembrar la base
```
> **Cuidado:** `npm run dev` y `npm start` ejecutan antes `tsx prisma/seed.ts --auto`. Si la base no está "completamente
> sembrada" (por ejemplo, porque se añadieron permisos nuevos al catálogo), **escribe** en la base configurada en
> `DATABASE_URL`. Si esa URL es la Neon compartida, usa `npx next dev` o apunta antes a una base propia.

Abre `http://localhost:3000`: redirige a `/login`. El chatbot del asistente aparece después de iniciar sesión con un
usuario habilitado.

### 4.3 MCP
- **ERP Modelo R:** `scripts\mcp\iniciar_mcp.ps1` (HTTP en `127.0.0.1:8100`) o en stdio desde Claude Desktop. Ver [mcp/README.md](mcp/README.md).
- **ERP Claude:** lo lanza Claude Desktop por stdio. Ver [mcp_claude/README.md](mcp_claude/README.md).

### 4.4 Apagar
- **XiYanSQL y FastAPI:** `Ctrl+C` en sus ventanas.
- **ERP web:** `Ctrl+C` en su terminal.
- **MCP por HTTP:** `scripts\mcp\detener_mcp.ps1` o `scripts\mcp_claude\detener_mcp_claude.ps1`. Solo detienen procesos con PID, línea de órdenes y hora de inicio verificados.

## 5. Comprobar que funciona

| Comprobación | Resultado esperado |
|---|---|
| `presentacion.ps1 estado` | XiYanSQL `:8011` y FastAPI `:8002` en marcha |
| `curl http://127.0.0.1:8002/v1/health` | `200` |
| `curl -I http://127.0.0.1:3000/login` | `200` (`/` responde `307` hacia el login y `/api/*` sin sesión responde `401`) |
| Pregunta por el MCP o el chatbot: «¿Cuántas mesas tiene el restaurante?» | `estado: respondida` con una cifra y un `id_traza` |
| `python -m ai_service.mcp_claude --verificar` (ver su README) | `"habilitado": true` |

Verificación hecha el 2026-12-15 sobre `feature/mcp-modelo-r` con `develop` integrado: todo lo anterior respondió como se
espera. La pregunta de las mesas devolvió 14, y la de ventas facturadas de noviembre de 2026, S/ 5,918.90.

## 6. Pruebas

```powershell
# ai-service (todas con mocks: guards.py bloquea red, base de datos y variables sensibles)
cd ai-service; $env:PYTHONPATH='src;.'
.\.venv\Scripts\python.exe -m pytest tests -q             # suite completa (las de MCP se omiten en este entorno)
.\.venv-mcp\Scripts\python.exe -m pytest tests\11_mcp -q   # MCP ERP Modelo R
.\.venv-mcp-claude\Scripts\python.exe -m pytest tests\test_mcp_claude.py -q   # MCP ERP Claude

# ERP web (raíz)
npx tsc --noEmit
npx eslint .
npx vitest run
```
Resultados del 2026-12-15:
- **ai-service:** 814 aprobadas y 7 omitidas; MCP 83/83; ERP Claude 24/24.
- **ERP:** `tsc` y `eslint` sin errores en el código del proyecto; vitest 1651 de 1655 aprobadas.

Avisos al correr las pruebas del ERP:
- **vitest escribe archivos reales.** `data/restaurant-config.json` y `public/storage/comprobantes/` pueden quedar modificados. Ejecútalo con `DATABASE_URL` apuntando a un host inexistente y sin credenciales de pago ni de S3, y revisa `git status` al terminar.
- **Hace falta `SESSION_SECRET` de 32 caracteres o más.** Vitest no carga `.env.local`, y sin esa variable fallan las 3 pruebas de `test/unit/utils/series-comprobantes.test.ts`.
- **Prueba de concurrencia S3 sin credenciales reales.** `test/white-box/concurrency/external-resources-concurrency.test.ts` (carga concurrente S3) supera los 5 s de *timeout*.
- **`npx eslint .` analiza los `.venv*`.** Si existen entornos de Python dentro de `ai-service/`, reporta errores en librerías de terceros de `site-packages`. No son del proyecto.

Las evaluaciones con servicios reales (EX, VES, TS, estabilidad, E2E real) están en `ai-service/scripts/eval/` y sus
resultados en `eval/sql/results/`. Los conjuntos de evaluación (entradas, referencias y sellos SHA-256) están en
`eval/modelo_r_*/`.

## 7. Mapa de la documentación existente

| Tema | Documento |
|---|---|
| ERP: módulos, stack, arquitectura por dominio | [README.md](../../README.md) y [AGENTS.md](../../AGENTS.md) en la raíz |
| Definiciones de negocio y perfiles de Modelo R | [modelo_r/DEFINICIONES_Y_CONFIGURACION_FINAL.md](modelo_r/DEFINICIONES_Y_CONFIGURACION_FINAL.md) |
| Mejora de Modelo R (noviembre de 2026): arquitectura, RAG, evaluación, limitaciones | [modelo_r/mejora_2026-11/00_INDICE.md](modelo_r/mejora_2026-11/00_INDICE.md) |
| MCP ERP Modelo R: instalación, OAuth e identidad | [mcp/README.md](mcp/README.md) |
| Presentación con túnel público y ngrok | [mcp/PRESENTACION.md](mcp/PRESENTACION.md) |
| MCP ERP Claude | [mcp_claude/README.md](mcp_claude/README.md) |
| Pruebas de Modelo R por grupos | [../tests/README.md](../tests/README.md) |
| Rendimiento | [evidencias_rendimiento.md](evidencias_rendimiento.md) |
| Repetir la evaluación: versiones fijas, Docker, semillas, temperatura y resultados por caso | [REPRODUCIR_EVALUACION.md](REPRODUCIR_EVALUACION.md) |
