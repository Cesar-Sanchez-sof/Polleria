# Modelo R: comparación controlada de `AI_ROBUST` y cierre de la etapa de optimización sin entrenamiento

**Fecha:** 2026-11-29.
**Alcance:** comparación A′ (configuración consolidada) frente a B (A′ + `AI_ROBUST`) sobre el mismo estado congelado de PostgreSQL, y cierre de toda la etapa de optimización de Modelo R sin entrenamiento.
**Qué no se hizo:**
- no se entrenó ni se tocó QLoRA v1.7 ni el modelo base;
- no hubo commits, push ni despliegues;
- no se modificaron Zilliz, Neon ni los datos productivos;
- las mejoras siguen **desactivadas en producción**.

---

## 1. Resultado principal

| Métrica (350 casos, estado congelado, mismos criterios) | A′ consolidada | **B = A′ + `AI_ROBUST`** | Cambio por caso (McNemar exacto) |
|---|---|---|---|
| **TS** (suite congelada `415d3147…`) | 179 (51,14 %) | **234 (66,86 %)** | **+55 / −0**, p ≈ 6·10⁻¹⁷ |
| **EX en la réplica** (`EX_r`, instancia `replica_benchmark`) | 287 (82,00 %) | **295 (84,29 %)** | **+8 / −0**, p = 0,0078 |
| **EX del pipeline** (Gold ejecutado en `erp_congelada`, criterio oficial) | 287 (82,00 %) | 288 (82,29 %) | +1 / −0 (p = 1). Los otros 7 aciertos son `NO_COMPARABLE` (§3.5) |
| VES | 83,41 | 81,74 | −1,67 (§3.4) |
| R-VES | 78,90 | 77,12 | −1,78 (§3.4) |
| Proyección (columnas = referencia) | 312 | **323** | +11 |
| Filtros (= referencia) | 295 | **324** | +29 |
| Tablas | 337 | 338 | +1 |
| Agregación | 326 | 327 | +1 |
| Rechazos del validador | 17 | 14 | −3 |
| Reintentos | 20 | 18 | −2 |
| Respuestas HTTP ≠ 200 | 1 (TEST-106, 503 de infraestructura) | 0 | — |

**Ruido de referencia** (A′ frente a la corrida consolidada original A0, mismo código, intérprete en vivo, medido en la misma suite): TS +13/−10 (p = 0,68) y EX_r +6/−10 (p = 0,45).

**B frente a A′ no tiene ese ruido.** B reprodujo en modo estricto las 350 interpretaciones de A′ y XiYanSQL usa decodificación determinista, así que la única diferencia entre ambas es `AI_ROBUST`. El salto de TS (+55, sin ningún empeoramiento) es unas cuatro veces mayor que la variación máxima observada entre corridas en vivo.

### Recomendación

**Se cumple la regla aprobada** (beneficio claro más allá del ruido y sin regresiones), así que la configuración recomendada para consolidar Modelo R es **B**:

```
AI_METRICS_CATALOG=1  AI_PERIOD_YEAR=1  AI_SEMANTIC_REPAIR=1  AI_EXPLAIN_CONTEXT=1
AI_RAG_INTERPRETER=v21_familias  AI_INTEGRAL=proyeccion,cuentas  AI_COMPOSITE=2  AI_PERIOD_RANGES=1
AI_ROBUST=claves,estados,sin_movimientos,metricas,empates
```

**Condiciones de esta recomendación:**

1. **El benchmark de 350 es una evaluación histórica y de regresión, no evidencia independiente.** Las categorías que corrige `AI_ROBUST` (clave de entidad, estado del ERP) salieron del diagnóstico de este mismo benchmark.
2. **En el reservado semántico independiente el efecto fue nulo:** TS 11/19 antes y 11/19 después, EX 12/19 en ambos. Las preguntas nuevas bien especificadas ya nombran el estado y XiYanSQL lo aplica. `AI_ROBUST` ayuda cuando la definición del indicador es **implícita** y no empeora nada.
3. **`empates` y `sin_movimientos` no se activaron en ninguno de los 350 casos** (ninguna pregunta del benchmark las dispara). Su única evidencia son las pruebas de desarrollo. Se mantienen porque la configuración evaluada es la completa, y retirarlas daría una configuración no medida.
4. **La VES baja 1,7 puntos** por un criterio sin cambios y por tiempos del orden de microsegundos (§3.4). No es una regresión funcional.

---

## 2. Diseño de la comparación

### 2.1 Estado congelado (precisión 1: el pipeline también corre en la réplica)

- **Instancia dedicada:** PostgreSQL embebido en WSL (`preparar_replica_congelada.py`), en `127.0.0.1:5455`, separada de la que usa `ts_erp.py`.
- **Base `erp_congelada`:** cargada con `replica_pg.create_db` desde la réplica de la suite TS (`ts/replica_neon.json`, sha `0ab3f2b2…`).
- **Rol `xiyansql_readonly`:** solo `CONNECT`, `USAGE` y `SELECT`, con `default_transaction_read_only = on`. Se comprobó que el ejecutor ve `transaction_read_only=on` y que una escritura de prueba es **rechazada**.
- **Gold:** las 350 SQL Gold, sin cambios, se ejecutaron con ese rol (`A/gold_350.json` = `B/gold_350.json`). Coinciden con el Gold consolidado de Neon (26-11) en 346/350. TEST-344, 345, 346 y 349 difieren porque la réplica de la suite es del 25-11, y se documentan en `gold_congelada_vs_consolidada.json`.
- **Conexión:** `DATABASE_URL_READONLY` apuntó a la réplica solo en el proceso de cada corrida; `.env` no se modificó.
- **Neon no se usó.** La réplica fue viable, así que no hizo falta la alternativa.
- **Al terminar:** la instancia se detuvo y el puerto 5455 quedó libre.

### 2.2 Reproducción estricta y protección de las grabaciones

| Control | Resultado |
|---|---|
| Grabación de A′ (`A/llm_grabado.jsonl`) | 681 salidas (350 interpretaciones y 331 explicaciones). Sha `48db3b2e…`, marcada de solo lectura |
| Sha de la grabación de A′ después de B | **Sin cambios** (`48db3b2e…`) |
| Interpretaciones de B | 350/350 reproducidas (`CACHE_HIT`). **0 interpretaciones nuevas** y 0 `REPLAY_MISSING` |
| Explicaciones de B | 327 reproducidas y 5 nuevas en vivo (cifras distintas), guardadas aparte en `B/llm_grabado_nuevas.jsonl`. 4 explicaciones con el código `UNUSED_FIGURE` del verificador de marcadores |
| Sustituciones silenciosas | Imposibles en modo estricto: una interpretación no grabada produce un 503 visible con `REPLAY_MISSING`, sin llamar al proveedor |

**Cambios en el mecanismo de reproducción (solo en `eval_mode`):**
- `perf/replay.py` añade un archivo de escritura separado y el modo estricto;
- `orchestrator/model_calls.py` lanza `REPLAY_MISSING` en modo estricto;
- `config/settings.py` añade `AI_EVAL_LLM_REPLAY_WRITE` y `AI_EVAL_LLM_REPLAY_STRICT`. Ambas exigen `AI_EVAL_LLM_REPLAY`, que a su vez exige `eval_mode`;
- `assembly.py` conecta las opciones.

Las 3 pruebas nuevas de `tests/test_replay_controlled.py` comprueban:
- que el archivo original no cambia;
- que el modo estricto falla sin llamar al proveedor;
- que sin estas opciones la configuración es idéntica.

### 2.3 Variabilidad controlada y registrada

- **Constante en A′ y B:**
  - XiYanSQL-QwenCoder-7B-2504 con QLoRA v1.7 (`adapter_model.safetensors` sha `5c0c8ad5…`);
  - perfil estable: decodificación determinista, 1 024 tokens totales y 768 de entrada, `-QueueWait 10`;
  - las mismas 350 entradas (`cb16d732…`) y el mismo benchmark (`17187987…`).
- **Fuentes de variación registradas:**
  - 5 explicaciones en vivo en B (no afectan a EX ni a TS);
  - un 503 de infraestructura en A′ (TEST-106);
  - tiempos de cola de la GPU, que solo afectan a la latencia;
  - tiempos de ejecución de PostgreSQL en microsegundos (VES).
- **Sin cambios en criterios ni referencias:** EX, VES, R-VES, TS, SQL Gold y suites congeladas.

| Elemento | Hash antes y después |
|---|---|
| Suite TS `ts_suite.json` (A y B) | `415d3147…` |
| Réplica `replica_neon.json` (A y B) | `0ab3f2b2…` |
| Benchmark | `17187987…` |
| Entradas | `cb16d732…` |
| Grabación de A′ | `48db3b2e…` |

**Pruebas:** pytest dio 785 passed y 6 skipped antes (`pytest_previo.txt`) y 785 passed y 6 skipped después (`pytest_posterior.txt`).

**Reglas:** ninguna regla, umbral ni criterio se modificó después de ver los resultados.

---

## 3. Análisis detallado

### 3.1 Por módulo (70 casos cada uno)

| Módulo | EX_r A′ | EX_r B | TS A′ | TS B |
|---|---|---|---|---|
| Caja | 64 | 64 | 44 | 48 |
| Compras | 46 | 46 | 32 | **46** |
| Contabilidad | 50 | **57** | 40 | 47 |
| Inventario | 59 | 59 | 37 | 46 |
| Ventas | 68 | 69 | 26 | **47** |

### 3.2 Por ruta (asignada por el intérprete; la misma en A′ y B)

| Ruta | n | EX_r A′ → B | TS A′ → B |
|---|---|---|---|
| Familia entrenada | 41 | 41 → 41 | 18 → **41** |
| Ampliada (libre) | 298 | 246 → 247 | 161 → 186 |
| Métrica | 10 | 0 → **7** | 0 → **7** |
| Saldo | 1 | 0 → 0 | 0 → 0 |
| Compuesta | 0 | — | — |

### 3.3 Atribución de las mejoras (`atribucion_reglas_AB.json`)

- **El SQL cambió en 121 casos.** Ninguno empeora en EX_r ni en TS.

| Regla | Casos en que cambió el SQL | Mejoran en TS |
|---|---|---|
| `claves` (clave de la entidad en el GROUP BY) | 82 | 19 |
| `estados` (filtro canónico del ERP) | 26 | 26 |
| `claves` y `estados` a la vez | 2 | 2 |
| `metricas` (detalle por cuenta y verificación) | 10 | 7 (también +7 en EX_r) |
| Sin regla: TEST-106, que en A′ fue un 503 de infraestructura | 1 | 1 (no se atribuye a `AI_ROBUST`) |

- **Mejoras atribuibles a `AI_ROBUST`:** 54 de TS y 7 de EX_r.
- **`claves`:** cambió 82 SQL y no empeoró ninguno. Los otros 63 cambios añaden la clave sin alterar el resultado en ninguna instancia de la suite.

### 3.4 VES y R-VES

- **El número de aciertos que puntúan casi no cambia.** La VES se calcula sobre la comparación oficial (`comparacion_350.json`): 287 casos en A′ frente a 288 en B. Los 7 aciertos nuevos de la ruta de métricas quedan como `NO_COMPARABLE` (§3.5) y **no puntúan**: el criterio no se cambió.
- **La eficiencia por caso correcto baja un poco:**
  - VES solo de equivalentes: de 101,71 a 99,34;
  - mediana de t_gold/t_pred: de 1,034 a 1,001;
  - las medianas absolutas son de 0,06–0,07 ms. Los filtros y las claves añadidos cuestan microsegundos, y estas mediciones se hicieron en réplicas `erp_replica` reconstruidas por separado.
- **Lectura:** −1,7 puntos de VES no es una pérdida funcional ni de latencia perceptible (§4).

### 3.5 Ruta de métricas: los 10 `NO_COMPARABLE` (`metricas_no_comparables_B.json`)

- **Por qué no puntúan:** con `AI_ROBUST=metricas`, la ruta ejecuta **dos** consultas, el detalle por cuenta y la verificación agregada. El criterio del EX oficial (`comparar_modelo_r_60.compare`) declara `NO_COMPARABLE` cualquier respuesta con varias ejecuciones. No se modificó.
- **La TS y EX_r comparan la consulta final**, que es la que da la cifra:
  - **7/10 coinciden con el Gold.**
  - **3/10 difieren solo por la convención de signo del ERP.** Son TEST-138 (elemento 4), TEST-173 (elemento 5) y TEST-243 (elemento 7). Para esos elementos de naturaleza acreedora el catálogo del ERP calcula haber − debe (−100,00 y −200,00), mientras que la SQL Gold aplica debe − haber a todos (100,00 y 200,00).
- **La convención contable del ERP no se cambió** para coincidir con la referencia: es la misma diferencia documentada en el informe consolidado (§4.2).

### 3.6 Categorías de error y superposición (`categorias_error_AB.json`)

Se usan los rasgos de `diagnosticar_brecha_ex_ts.py`, sin cambios, sobre los casos que fallan en TS.

| | A′ | B |
|---|---|---|
| Casos que fallan en TS | 171 | 116 |
| …de ellos, correctos en EX_r (brecha EX–TS) | 108 | 61 |
| Agrupación por nombre no único | 53 | **4** |
| Filtros de estado o valor (ausente o añadido) | 62 | 49 |
| Relaciones (tablas, JOIN externo, COALESCE) | 15 | 15 |
| Orden, límite y empates | 24 | 4 |
| Otras: valores en estados no cubiertos, sin SQL | 53 | 54 |
| Casos con más de una familia | 36 | 10 |

**Matriz de superposición en A′** (casos que comparten las dos familias):

| | Nombre | Estado | Relaciones | Orden |
|---|---|---|---|---|
| Nombre | 53 | 16 | 0 | 2 |
| Estado | 16 | 62 | 9 | 8 |
| Relaciones | 0 | 9 | 15 | 1 |
| Orden | 2 | 8 | 1 | 24 |

En B solo quedan dos superposiciones: estado con relaciones (9) y relaciones con orden (1).

**Lectura:**

- **`claves` elimina casi toda la agrupación por nombre.** Al hacerlo también desaparecen muchos fallos de orden y empates, que eran efecto del agrupamiento por nombre y no un problema de empates.
- **Lo que queda** son filtros de estado que ninguna regla canónica cubre (49), relaciones (15, sin cambio) y fallos de exactitud («otras»).

### 3.7 Auditoría de filtros implícitos (`auditoria_filtros_implicitos.json`)

**Método:** se revisaron todas las aplicaciones de la regla `estados` en B, que quedan en la traza (`prompt_sql.robusto`).
- **Clasificación automática:** compara la pregunta con la definición del indicador en el ERP.
- **Revisión manual:** de las 28 aplicaciones, no solo de las dudosas.

| Regla (definición del ERP) | Aplicaciones | Preguntas | Veredicto |
|---|---|---|---|
| `ventas_facturacion`: `sales_invoice.status = 'Issued'` | 18 | «importe total de los comprobantes **emitidos**», «cuánto se **facturó** por tipo de comprobante» | **Justificadas**: piden facturación emitida |
| `compras_facturadas`: `purchase.active = TRUE` | 10 | «cuánto se **compró** a cada proveedor» | **Justificadas**: el ERP define el importe comprado sobre compras vigentes (no anuladas) |
| `gastos_operativos` (sin comprobante, `annulled`) | 0 | — | No se activó |
| `pedidos_importes` (sin `Cancelled`) | 0 | — | No se activó |
| **Injustificadas o dudosas** | **0** | Ninguna pregunta con una regla aplicada menciona otro estado («anulado», «cancelado», «inactivo»…) | — |

**Comprobaciones adicionales:**
- las 28 aplicaciones mejoraron la TS y ninguna empeoró EX_r;
- la regla nunca sustituye un estado pedido, solo completa uno implícito;
- con `estados`, el validador sigue rechazando los filtros no pedidos que **no** son canónicos.

### 3.8 Latencia por etapa (p50 / p95, ms)

| Etapa | A′ (en vivo) | B (experimental, con reproducción) |
|---|---|---|
| Interpretación | 3 513 / 4 729 | 0 / 2 (reproducida: **no comparable**) |
| Recuperación | 62 / 299 | 87 / 302 |
| Generación SQL (XiYanSQL) | 4 405 / 6 554 | 4 526 / 6 836 |
| Validación SQL | 4 / 8 | 4 / 11 |
| Ejecución SQL | 7 / 15 | 7 / 17 |
| Explicación | 1 554 / 2 794 | 0 / 0 (reproducida: **no comparable**) |
| Total | 9 525 / 13 523 | 4 635 / 7 899 (**solo experimental**) |

- **Los totales no se comparan:** B no llamó a OpenAI.
- **Latencia esperada de B en producción** (interpretación y explicación en vivo, como en A′): el total sería el de A′ más el coste propio de `AI_ROBUST`, unos +0,15 s en p50 y +0,3 s en p95.
- **Coste propio de `AI_ROBUST`:**
  - las reescrituras de sqlglot cuestan milisegundos;
  - en la ruta de métricas se añade una consulta de verificación de una fila;
  - `sin_movimientos` puede añadir un reintento de unos 4–6 s, pero no se activó en el benchmark.
- **Estimación en producción:** p50 ≈ 9,7 s y p95 ≈ 13,8 s.

### 3.9 Costo

- **Llamadas a OpenAI:** A′ hizo 681 en vivo y B 5 explicaciones, en total **686**.
- **Costo estimado:** US$ 0,40–0,50, por debajo del corte de US$ 1,00 y del máximo autorizado de US$ 1,20.
- **Infraestructura:** GPU local y PostgreSQL local, sin costo.
- El servicio no registra el uso por llamada: **el importe exacto está en el panel de OpenAI**.

---

## 4. Evolución completa de Modelo R

### 4.1 Benchmark de 350 (histórico y de regresión; mismos criterios)

| Corrida | EX | VES | R-VES | TS | Cambio principal |
|---|---|---|---|---|---|
| 16-11, v1.7 inicial | 45,71 % | — | — | — | QLoRA v1.7 |
| 17-11, v1.7 con EX/VES/TS | 48,00 % | 49,28 | 46,81 | 23,71 % | Métricas BIRD/TS adaptadas |
| 25-11, inferencia optimizada | 44,57 % | 45,64 | 43,19 | 20,86 % | Perfil estable de 1 024 tokens |
| 25-11, mejora contable | 47,43 % | 48,20 | 45,63 | 32,00 % | Catálogo de métricas, año, reparación, explicación |
| 26-11, estrategia D | 63,71 % | 64,95 | 61,11 | 40,57 % | RAG v2.1 en el intérprete |
| 26-11, consolidada (Neon) | 83,14 % | 83,80 | 79,35 | 50,29 % | Proyección, cuentas, compuestas v2, rangos |
| 29-11, A′ consolidada (réplica congelada) | 82,00 % | 83,41 | 78,90 | 51,14 % | Mismo código; nuevo estado de datos congelado |
| **29-11, B = A′ + `AI_ROBUST`** | **82,29 %** (EX_r 84,29 %) | 81,74 | 77,12 | **66,86 %** | Claves, estados canónicos, métricas |

- **Ganancia acumulada desde el 17-11:** EX +34,3 puntos (EX_r +36,3) y TS +43,2 puntos.
- **Cambios metodológicos:**
  - del 16-11 al 26-11 se ejecutó contra Neon;
  - el 29-11 se ejecutó sobre la réplica congelada, por los datos reales registrados en Neon el 26-11 a las 21:50 UTC.

### 4.2 Evidencia independiente (reservados sellados, oficiales y por separado)

| Etapa | Conjunto | Antes → después |
|---|---|---|
| Mejora contable | Especializado reservado (50) | 26 → **42** (p = 3·10⁻⁵) |
| RAG v2 en XiYanSQL | Reservado RAG v2 (26) | 16 → 15: **descartado** |
| Estrategia D | Reservado RAG v2 + SE (45) | 25 → 27; columnas 27 → 33 (no significativo) |
| Proyección y cuentas | Reservado integral (34) | 16 → 17; columnas 19 → 21 |
| Compuestas v1 | Reservado compuesto (21) | Cifras 5 → **16**/20; cálculos 3 → **12**/18 |
| Compuestas v2 | Reservado compuesto v2 (17) | Cifras 7 → **12**/16; cálculos 4 → **5**/8 |
| **Robustez semántica** | **Reservado semántico (19)** | **TS 11/19 → 11/19; EX 12/19 → 12/19 (sin cambio)** |

Las ganancias independientes son reales, pero menores que las del benchmark. El 84 % de EX y el 67 % de TS del benchmark son **optimistas** como estimación de generalización.

### 4.3 Mejoras demostradas que se conservan

| Componente | Bandera | Evidencia |
|---|---|---|
| Catálogo de métricas, año, reparación semántica, contexto de explicación | `AI_METRICS_CATALOG`, `AI_PERIOD_YEAR`, `AI_SEMANTIC_REPAIR`, `AI_EXPLAIN_CONTEXT` | Reservado especializado 26 → 42 |
| Conocimiento RAG v2.1.1 en el intérprete | `AI_RAG_INTERPRETER=v21_familias` | La mayor mejora individual del EX (47,4 → 63,7 %); reservado +2 |
| Proyección y reconocimiento de cuentas | `AI_INTEGRAL=proyeccion,cuentas` | Reservado integral +1 y columnas +2, sin regresiones |
| Compuestas v2 y rangos de períodos | `AI_COMPOSITE=2`, `AI_PERIOD_RANGES=1` | Reservado compuesto v2: cifras 7 → 12 |
| Robustez semántica | `AI_ROBUST=…` | Benchmark: TS +55/−0. Reservado: neutro, sin regresiones |

### 4.4 Componentes experimentales que se mantienen desactivados

| Componente | Motivo |
|---|---|
| `AI_RAG_CORPUS=v2/v21` (conocimiento inyectado en XiYanSQL) | Sin ganancia en el reservado (16 → 15). El adaptador se entrenó con evidencia breve |
| `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS` | Inestable en la GPU con cola; el perfil estable de 1 024 tokens es el evaluado |
| `AI_COMPOSITE=1` | Superado por la v2 |
| Varios candidatos SQL | 0 activaciones; código y bandera retirados |
| Colección `erp_ai_rag_v2` (Zilliz) | Contiene el corpus v1 con un nombre engañoso; sin uso |
| `AI_EVAL_LLM_REPLAY*`, `AI_TRACE_FILE` | Solo evaluación; deben estar ausentes en producción |

---

## 5. Integración en Vercel y MCP (procedimiento; **no ejecutado**)

### 5.1 ai-service (FastAPI)

1. **Entorno del servicio:**
   - las 9 banderas de §1;
   - `DATABASE_URL_READONLY` hacia Neon con el usuario de solo lectura;
   - perfil estable de XiYanSQL (`iniciar_xiyan.ps1 -Warmup -QueueWait 10`) con QLoRA v1.7;
   - **sin** `AI_EVAL_LLM_REPLAY`, `AI_EVAL_LLM_REPLAY_WRITE`, `AI_EVAL_LLM_REPLAY_STRICT`, `AI_TRACE_FILE`, `AI_RAG_CORPUS` ni `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`.
2. **Pruebas previas:**
   - `.venv\Scripts\python.exe -m pytest tests -q`, con el resultado esperado de 785 passed;
   - en el ERP, `npx tsc --noEmit`.
3. **Activación gradual**, observando las trazas `[PERF]` y los códigos de rechazo en cada paso:
   1. las 8 banderas consolidadas;
   2. después `AI_ROBUST`.

   Cada paso se revierte quitando su bandera.

### 5.2 ERP en Vercel

- **El contrato HTTP solo cambia en un punto:** `lib/ai-assistant/contract.ts` acepta `ruta: "metrica"`, y `AssistantWidget.tsx` la muestra. Es un cambio local pendiente de commit. Debe desplegarse **antes o junto con** la activación de `AI_METRICS_CATALOG`; si no, el ERP descarta la traza de esa ruta.
- **Variables** (ver `lib/ai-assistant/config.ts`):
  - `AI_SERVICE_URL`, el túnel HTTPS permitido;
  - `AI_SERVICE_INTERNAL_TOKEN`;
  - `AI_ASSISTANT_IDENTITY_KEY`;
  - `AI_ASSISTANT_EVAL_ENABLED`, efectivo en `preview`. En producción exige además `AI_ASSISTANT_ALLOW_PRODUCTION_EVAL=1`;
  - `AI_ASSISTANT_EVAL_USER_IDS`;
  - `AI_ASSISTANT_REAL_DATA` / `AI_SERVICE_EVAL_REAL_DATA`, solo con usuarios evaluadores.
- **Orden recomendado:**
  1. despliegue en **Preview**;
  2. prueba con cuentas evaluadoras;
  3. despliegue en Production.

### 5.3 MCP

- **El servidor MCP reutiliza FastAPI** (`docs/mcp/README.md`) y no tiene lógica propia de SQL.
- **Herramientas:** `estado_mcp`, `estado_erp` y `consultar_erp`.
- **Pruebas sin red:** `.venv-mcp\Scripts\python.exe -m pytest tests\test_mcp_*.py -q`. Después, una llamada local a `consultar_erp` por stdio y Streamable HTTP para comprobar que el mismo `id_traza` aparece en FastAPI.
- **Identidad:** `mcp_identity_ro` por el endpoint directo de Neon, con `verify-full` (`deploy/mcp/ADMIN_NEON.md`).
- **Perfil público:** sigue desactivado (`MCP_PUBLIC_ENABLED=0`, `deploy/mcp/PUBLICO.md`). Los refresh tokens de WorkOS no caducan: revocarlos requiere eliminar el recurso o usar `authorized_applications`.

## 6. Milvus/Zilliz: estrategia de actualización (no ejecutada)

Procedimiento completo en `rag_actualizacion/PROCEDIMIENTO_MILVUS_ZILLIZ.md`.

- **No usar `milvus_sync --sync` sobre `erp_ai_rag_v1`:** sobrescribe por id, sin copia previa.
- **Azul/verde:**
  1. revisión sin red;
  2. colección nueva con un nombre que no exista (por ejemplo, `erp_ai_rag_v1_r<fecha>`), abortando si ya existe;
  3. indexado;
  4. verificación (18 filas, versión `5e471d76`, Recall@5 ≥ el actual);
  5. cambio de `AI_RAG_MILVUS_COLLECTION`;
  6. reversión volviendo a `erp_ai_rag_v1`.
- **Corpus v2.1.1 del intérprete:** recuperación **local**. No necesita Zilliz.
- **Cualquier cambio en Zilliz requiere autorización expresa** y confirmar el plan en la consola.

## 7. Reversión

| Qué revertir | Cómo |
|---|---|
| `AI_ROBUST` | Quitar la bandera: vuelve exactamente a A′ (hay pruebas que lo comprueban) |
| Compuestas y rangos | Quitar `AI_COMPOSITE` y `AI_PERIOD_RANGES` |
| Proyección y cuentas | Quitar `AI_INTEGRAL` |
| Estrategia D | Quitar `AI_RAG_INTERPRETER` |
| Mejoras contables | Quitar `AI_METRICS_CATALOG`, `AI_PERIOD_YEAR`, `AI_SEMANTIC_REPAIR` y `AI_EXPLAIN_CONTEXT` |
| Reproducción controlada | Solo actúa con `eval_mode` y `AI_EVAL_LLM_REPLAY`; sin ellas no tiene efecto |

**Copias del código:**
- `modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/` (272 archivos, con `MANIFEST.json` y `REVERSION.md`);
- `instantanea_final/` de las etapas de compuestas;
- `configuracion_efectiva.json` de esta comparación, con los hashes de 124 archivos de código.

## 8. Limitaciones

1. **Benchmark usado en el diagnóstico:** la ganancia de `AI_ROBUST` en los 350 es de **regresión**. En preguntas nuevas su efecto medido es nulo, aunque no negativo.
2. **Reglas sin activaciones:** `empates` y `sin_movimientos` no tienen evidencia en el benchmark.
3. **Brecha EX–TS restante:** 61 casos. Las causas son:
   - filtros de estado sin una regla canónica (que no se añadirán sin una decisión de negocio);
   - relaciones y JOIN externos (15);
   - valores en estados no cubiertos.
4. **Criterio EX con varias ejecuciones:** los aciertos de la ruta de métricas no puntúan en EX y VES oficiales. El criterio se conserva.
5. **Convención de signo:** los elementos acreedores difieren de la SQL Gold (3 casos). Se mantiene la convención del ERP.
6. **Una corrida en vivo por configuración:** el ruido del intérprete es de ±6–13 casos. B se aisló reproduciendo, pero en producción ese ruido existe.
7. **Gold congelado frente a Neon:** coinciden en 346/350. Los 4 casos distintos son de octubre o noviembre, con datos posteriores al 25-11.
8. **Costos estimados:** no se registra el uso por llamada.
9. **TS:** es una adaptación a PostgreSQL de Zhong et al. (2020), no la TS oficial de Spider.

## 9. Archivos de esta comparación

| Archivo | Contenido |
|---|---|
| `configuracion_efectiva.json` | Banderas, estado congelado, invariantes, hashes |
| `pytest_previo.txt`, `pytest_posterior.txt` | 785 passed antes y después |
| `preparar_replica_congelada.py`, `ejecutar_comparacion.ps1` | Estado congelado y corridas (solo evaluación) |
| `A/`, `B/` | Resultados, trazas, Gold congelado, `comparacion_350.json`, `metricas_ves.json`, `metricas_ts.json`, `estructura.json` |
| `A/llm_grabado.jsonl` (+ `.sha256`), `B/llm_grabado_nuevas.jsonl` | Grabaciones |
| `transiciones_AB.json` | Transiciones, McNemar, por módulo y ruta |
| `atribucion_reglas_AB.json` | Regla responsable de cada cambio |
| `categorias_error_AB.py` / `.json` | Categorías y matriz de superposición |
| `auditoria_filtros_implicitos.json` | Las 28 aplicaciones de `estados` |
| `metricas_no_comparables_B.json` | Los 10 casos de la ruta de métricas |
| `gold_congelada_vs_consolidada.json` | Gold congelado frente a Neon (346/350) |

---

**Cierre:** con esta comparación termina la etapa de optimización de Modelo R sin entrenamiento.

- **Configuración recomendada:** la consolidada más `AI_ROBUST`.
- **Pendiente de tu decisión:**
  - activarla en producción siguiendo §5;
  - hacer el commit de los cambios locales, incluido el contrato con `ruta: "metrica"`.
