# Plan de commits e integración de Modelo R (preparado; **no ejecutado**)

**Versión 2 (2026-11-30, tras las definiciones de negocio).** Sustituye a `PLAN_COMMITS_v1.md`. La secuencia completa de integración, con sus puntos de control, está en `INFORME_INTEGRACION_MODELO_R.md` §9.

**Situación:**
- **Rama:** `feature/mcp-modelo-r`, sobre `250a258`.
- **Commits:** ninguno local nuevo.
- **Cambios sin confirmar:** 1 650 rutas. Están inventariados y clasificados en `INVENTARIO_CAMBIOS.md` y `inventario_cambios.json`.
- **`origin/develop`** (`ddcd06b`, 2026-11-29): 221 commits por delante. Se integra por avance rápido; solo los cambios sin confirmar pueden entrar en conflicto.

**Reglas fijas:**
- sin coautor de IA en los mensajes;
- sin `rebase`, `merge` ni `reset` sobre la rama actual hasta que lo autorices;
- nada de esto se ha ejecutado.

## 1. Qué entra y qué no

| Grupo | Archivos | Decisión |
|---|---|---|
| Código funcional del ai-service | 58 (`src/**`, `inference_server/app.py`, `pyproject.toml`) | **Commit** |
| Frontend | `lib/ai-assistant/contract.ts`, `components/ai-assistant/AssistantWidget.tsx` | **Commit** (contrato obligatorio; etiqueta opcional) |
| Pruebas | 21 de pytest y `lib/ai-assistant/contract-final.test.ts` | **Commit** |
| Scripts | 40 (`scripts/eval`, `mcp`, `perf`, `presentacion`, `rag`) | **Commit** |
| Conocimiento | `business_rules_v2.json`, `rag_v21_knowledge.json`, `rag_v2_sql_knowledge.json`, `manifiestos/` | **Commit**. `rag_v2_sql_knowledge.json` lo usa el experimento `AI_RAG_CORPUS` (desactivado), pero se conserva porque las pruebas lo cargan |
| Documentación, despliegue y dependencias | `docs/mcp`, `docs/modelo_r`, `deploy/mcp`, `requirements/mcp-*`, `ai-service/.gitignore` | **Commit** (sin credenciales: §3) |
| Temporales | `sqlgen/evidence.py.v184_backup`, `evidence.py.v184_compact_backup`, `tests/test_sqlgen_prompt.py.v184_compact_backup`, `__pycache__/` | **Excluir.** Se conservan en el disco |
| Evidencias `eval/` | 1 629 archivos (141 MB) | **Solo un subconjunto** (§2). El resto se queda en local y en los respaldos |
| Ajeno a Modelo R | `data/restaurant-config.json` | **No tocar.** Lo modificó una prueba de un compañero durante la verificación y se restauró a `HEAD` |

## 2. Evidencias: subconjunto que se versiona

**Se versionan** (texto, sin datos del ERP):
- los informes `INFORME_*.md` de cada etapa;
- `PROCEDIMIENTO_MILVUS_ZILLIZ.md` y `PLAN_ACTUALIZACION_ZILLIZ_FINAL.md`;
- las métricas agregadas (`metricas_ts.json`, `metricas_ves.json`, `estructura.json`, `transiciones_AB.json`, `atribucion_reglas_AB.json`, `categorias_error_AB.json`, `auditoria_filtros_implicitos.json`, `configuracion_efectiva.json`);
- los scripts de evaluación de cada carpeta (`*.py`, `*.ps1`).

**Se quedan solo en local** y se proponen como reglas del `.gitignore` raíz:

```
# Evidencias de Modelo R: datos del ERP, grabaciones de OpenAI y copias pesadas (se conservan en local)
eval/**/llm_grabado*.jsonl
eval/**/trazas*.jsonl
eval/**/resultados*.jsonl
eval/**/replica_neon.json
eval/**/ts_suite.json
eval/**/gold_*.json
eval/**/comparacion_*.json
eval/**/respuestas.json
eval/**/validacion_respuestas*.json
eval/**/erp_schema_metadata_develop_*.json
eval/**/metricas_no_comparables_*.json
eval/**/adaptador_qlora_*/
eval/**/codigo/
eval/**/evidencias_350/
eval/**/__pycache__/
*.v184_backup
*.v184_compact_backup
```

**Motivos:**
- **Datos del ERP.** Las réplicas, el Gold ejecutado, los resultados y las trazas contienen filas reales. Por ejemplo, la réplica incluye proveedores que son personas naturales.
- **Grabaciones de OpenAI.** Las salidas completas grabadas (`llm_grabado*`) no deben publicarse.
- **Tamaño.** Las copias del adaptador (9 MB) y del tokenizador (10 MB) ya existen en los respaldos locales.

**Alternativa:** si el equipo quiere versionar las corridas completas, Git LFS en un repositorio **privado** aparte, nunca en el del ERP.

## 3. Credenciales y datos sensibles (revisión hecha el 2026-11-30)

- **Patrones buscados** en el código nuevo, los scripts, la documentación, `eval/` y los respaldos:
  - claves `sk-`, `sk_live/test`, `npg_`, `gsk_`, `AIza`;
  - JWT;
  - `Bearer`;
  - cadenas `postgresql://usuario:clave@`;
  - asignaciones `TOKEN/KEY/SECRET/PASSWORD=`.

  **Resultado: 0 credenciales reales.** Las cadenas de conexión que aparecen en las pruebas son ficticias (`db-ficticia.invalid`, `ep-prueba-123…`), y `deploy/mcp/mcp_identity.sql` solo tiene el marcador `<<PEGAR_CONTRASENA…>>`.
- **Comprobación por valor:** los 15 valores secretos de `ai-service/.env` y `.env.local` se buscaron literalmente en los registros, las trazas de la prueba funcional y el respaldo, sin encontrarse. Las únicas coincidencias fueron un nombre de colección y una lista de ids de usuario, que no son secretos.
- **Host real de Neon:** solo aparece en `ai-service/.env`, que está ignorado.
- **Datos que no son secretos pero sí de infraestructura propia:**
  - `scripts/presentacion/presentacion.ps1` y `lib/ai-assistant/config.ts` (de tus compañeros) contienen el dominio fijo de ngrok;
  - el script contiene además `mcp.modelorerp.dev`.

  Son aceptables en un repositorio privado. Si el repositorio es público, conviene pasarlos a variables.
- **Archivos sensibles ignorados que no deben añadirse:** `ai-service/.env`, `ai-service/.env.mcp`, `.env.local`, `.venv*`.

## 4. Commits propuestos, en orden (cada uno compila y pasa sus pruebas)

| # | Mensaje | Contenido |
|---|---|---|
| 1 | `feat(ai-service): catálogo de métricas contables, períodos y reparación semántica` | `metrics/`, `orchestrator/periods.py`, `sqlgen/totals.py`, `validation/fanout.py`, `orchestrator/*`, `sqlgen/*` comunes, `llm/*`, `http/*`, `config/settings.py`, `auth/identity.py`, `audit/masking.py`, `assembly.py`, `perf/console.py`, `inference_server/app.py`, `pyproject.toml` y sus pruebas (`test_metric_route`, `test_metrics_accounting`, `test_semantic_repair`, `test_query_families`) |
| 2 | `feat(ai-service): RAG v2.1.2 local para el intérprete y colección Milvus explícita` | `retrieval/interp_context.py`, `retrieval/sql_context.py`, `retrieval/factory.py`, `knowledge/sync.py`, `knowledge/*.json` (v2.1.2) y `manifiestos/`, `scripts/rag/*` (incluidos `inspeccionar_zilliz.py` y `verificar_par_rag.py`), `test_rag_interpreter`, `test_rag_v2`, `test_knowledge_sync`, `test_eval_mode`/`test_model_evidence`/`test_semantic_rag` (colección explícita) |
| 3 | `feat(ai-service): proyección, cuentas, robustez y definiciones de negocio (AI_INTEGRAL, AI_ROBUST)` | `sqlgen/projection.py`, `sqlgen/robust.py` (con pedidos, inventario, pronósticos y períodos), `metrics/catalog.py` y `metrics/accounting.py` (jerarquía), `orchestrator/ports.py` (`estado_pedidos`), `test_integral_projection`, `test_robust`, `test_definiciones_negocio` |
| 4 | `feat(ai-service): consultas compuestas v2 y rangos de períodos` | `composite/`, `test_composite`, `test_composite_v2` |
| 5 | `feat(ai-service): reproducción controlada y trazas de evaluación (solo eval_mode)` | `perf/replay.py`, `audit/trace_file.py`, `test_replay_controlled`, `test_trace_file` |
| 6 | `feat(mcp): servidor MCP de Modelo R` | `mcp_server/`, `requirements/mcp-*`, `deploy/mcp/`, `docs/mcp/`, `scripts/mcp/`, `ai-service/.gitignore`, `test_mcp_*` |
| 7 | `chore(ai-service): perfiles de arranque estable/final y scripts de evaluación` | `scripts/perf/*` (incluido `perfiles_modelo_r.json`), `scripts/presentacion/`, `scripts/eval/`, `test_perfiles_modelo_r` |
| 8 | `feat(assistant): aceptar la ruta «metrica» en la traza de diagnóstico` | `lib/ai-assistant/contract.ts`, `components/ai-assistant/AssistantWidget.tsx`, `lib/ai-assistant/contract-final.test.ts` |
| 9 | `docs(modelo-r): informes y evidencias resumidas de la optimización sin entrenamiento` | `docs/modelo_r/`, el subconjunto de `eval/` de §2 y las reglas nuevas del `.gitignore` raíz |

Si la separación en 1–5 resulta costosa porque `pipeline.py` y `settings.py` mezclan cambios de varias etapas, se pueden juntar los commits 1–5 en uno («Modelo R: mejoras sin entrenamiento, todas tras banderas desactivadas por defecto»). Sin banderas, el comportamiento es idéntico al anterior; lo comprueban las pruebas.

## 5. Integración con `origin/develop` (ensayada en un worktree temporal, sin tocar la rama)

**Resultado del ensayo** (worktree desacoplado en `ddcd06b`, con los 146 archivos modificados y nuevos copiados):

| Archivo | Conflicto | Resolución propuesta (conserva el trabajo de `develop`) |
|---|---|---|
| `ai-service/src/ai_service/config/settings.py` | `develop` quitó las claves de Gemini y Groq de `DOTENV_KEYS` (los agentes pasaron a `agents-service/`); nosotros añadimos la línea del canal MCP | Quedarse **solo** con la línea `MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR, MCP_USERS_VAR` |
| `ai-service/src/ai_service/http/routes.py` | `develop` eliminó `_register_agent_route` y los parámetros `agent` y `groq_agent` de `build_router` | Tomar la versión de `develop`. Nuestros cambios (canal `proxy`/`mcp`, `TraceFileWriter`) se fusionaron solos |
| `components/ai-assistant/AssistantWidget.tsx` | `develop` extrajo la etiqueta a `diagnosticRouteLabel()` | Tomar la versión de `develop` y añadir en `diagnosticRouteLabel` la línea `if (route === "metrica") return "métrica contable (plantilla verificada, cálculo determinista)";` (cambio aditivo en una función de un compañero: pedir su revisión) |
| `ai-service/tests/test_mcp_channel.py` (nuestro) | Usaba `create_app(..., agent=...)` | `create_app(settings, spy)`; la prueba del agente comprueba 404, porque la ruta ya no existe en ai-service |
| `lib/ai-assistant/contract-final.test.ts` (nuevo) | `develop` movió las pruebas a `test/unit/ai-assistant/` | Colocarla en `test/unit/ai-assistant/contract-final.test.ts` |

**Parches exactos** (versión 2, con las definiciones): `integracion_develop/v2_definiciones/`, que incluye el script `resolver_conflictos_develop.py` que aplica la resolución. Los de la versión 1 se conservan en `integracion_develop/`.

**Pruebas en el worktree integrado:**

| Prueba | Resultado |
|---|---|
| pytest | **813 passed**, 6 skipped. 1 fallo **propio de `develop`**: `test_schema_metadata`. Desaparece al regenerar los metadatos (ensayado: 6/6 y huella `b90c3966…`). Ver `PLAN_ACTUALIZACION_ZILLIZ_FINAL.md` §4 |
| vitest `test/unit/ai-assistant` | **96 passed** (incluida la prueba nueva) |
| `npx tsc --noEmit` | **0 errores** |
| Contrato | Acepta las 16 respuestas de la primera prueba funcional y las 26 de la validación final |

**Cambios de esquema de `develop` que afectan a Modelo R:** solo se añaden columnas. Son `journal_entry.payroll_period_id`, `order_item.billed_quantity` y `purchase_invoice.due_date`. Ninguna está en la allowlist, así que Modelo R no las ve. Nada se rompe.

**Procedimiento propuesto (cuando lo autorices):**

```powershell
git fetch origin
git switch feature/mcp-modelo-r
# 1) commits 1–9 de §4 sobre 250a258 (sin coautor de IA)
git merge origin/develop          # o rebase, según la convención del equipo; resolver con integracion_develop/*.patch
#    mover lib/ai-assistant/contract-final.test.ts a test/unit/ai-assistant/
# 2) verificar: pytest (fallo conocido de test_schema_metadata), npx vitest run test/unit/ai-assistant, npx tsc --noEmit
git push -u origin feature/mcp-modelo-r
# 3) PR a develop; revisión de LogiqueNoire (routes.py/settings.py, agentes) y del autor de AssistantWidget/diagnosticRouteLabel
```

**Precauciones al integrar `develop`:**
- En `develop`, `npm run dev` y `npm start` ejecutan antes `tsx prisma/seed.ts --auto` (`predev`/`prestart`) contra la base configurada. **No ejecutarlos con la URL de Neon de producción.**
- La suite del ERP escribe en archivos reales del proyecto. `test/module-settings.test.ts` modificó `data/restaurant-config.json`; el valor que hay hoy en `HEAD` coincide con el de `test/restaurant-config-persistence.test.ts`. Además, la suite generó 23 PDFs e imágenes simulados en `public/storage/comprobantes/` (ignorado). Hay que restaurarlos después de `npm test`, o pedir a sus autores que usen un directorio temporal.
