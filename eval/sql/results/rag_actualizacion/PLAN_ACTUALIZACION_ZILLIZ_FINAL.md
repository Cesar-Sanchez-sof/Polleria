# Milvus/Zilliz: estado real y plan de actualización final (2026-11-30)

**Estado de este documento:** procedimiento preparado, **no ejecutado**. No se creó, sobrescribió ni eliminó ninguna colección.

- **Evidencia:** `zilliz_estado_20261130.json`, generado por `ai-service/scripts/rag/inspeccionar_zilliz.py`.
- **Cliente usado:** uno que solo permite `list_collections`, `describe_collection`, `describe_index`, `list_indexes`, `get_collection_stats`, `get_load_state`, `get_server_version` y `query`. Cualquier otro método lanza `PermissionError`.
- **Métodos invocados de verdad:** solo esos (registro en el JSON).

Este documento sustituye la tabla de estado de `PROCEDIMIENTO_MILVUS_ZILLIZ.md` (2026-11-26). Su procedimiento azul/verde sigue siendo válido y aquí se concreta.

## 0. Ficha definitiva de la colección nueva (tras integrar `develop`, 2026-11-30)

Los metadatos ya están regenerados y confirmados en la rama (`chore(ai-service): regenerar metadatos…`). **Crear la colección sigue pendiente de autorización.**

| Campo | Valor |
|---|---|
| Nombre propuesto | `erp_ai_rag_saldo_b90c3966` (nuevo; hay que comprobar que no existe antes de crearla) |
| Huella definitiva (`AI_RAG_REMOTE_CORPUS_SHA256`) | `b90c3966511aaff7072e81f941b7af4505342f085aa4d865c0dad47c8d922518` |
| Fragmentos | 18: 4 de esquema, 4 relaciones, 4 reglas, 4 métricas y 2 ejemplos |
| Versión de esquema de los fragmentos | `ac7d9967b4ca` (Prisma integrado). Cambia el texto de `schema:table:journal_entry`, que añade `payroll_period_id` |
| Modelo de embeddings | `intfloat/multilingual-e5-small` (ONNX, CPU), prefijo `passage:` |
| Dimensión / índice | 384 / AUTOINDEX, COSINE |
| Cuota | 2 de 5 colecciones en uso; 3 durante la transición; ≈ 28 KB de vectores |
| Costo | 0 en el plan Free (hay que confirmar el plan en la consola: la API no lo informa) |
| Configuración | `AI_RAG_MODE=milvus`, `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_saldo_b90c3966` y `AI_RAG_REMOTE_CORPUS_SHA256=b90c3966…`, cambiados **a la vez** en `ai-service/.env` |
| Validación | `inspeccionar_zilliz.py`: 18 filas, versión `ac7d9967…`, texto y vector ↔ texto local 18/18 (coseno ≥ 0,999). Además, Recall@5 ≥ 0,86 y `verificar_par_rag.py` en `OK` |
| Reversión | Mantener `erp_ai_rag_v2` intacta. Para volver: `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2` + huella `0a52719a…` **y** los metadatos anteriores (`git revert` del commit de regeneración). Verificado sin red: arranca |

### 0.1 Ejecución autorizada (2026-11-30)

**Plan verificado antes de escribir:**
- La API de control de Zilliz (solo lectura, `GET /v2/clusters`) devuelve `clusterName=erp-polleria-rag`, `plan=Serverless`, **`deploymentOption=Free`** y `regionId=gcp-us-west1`.
- Su `connectAddress` coincide con el endpoint del `.env`, y es el único clúster visible con la clave.
- La consola (revisada por el responsable) muestra el plan Free y Billing a US$ 0,00, sin método de pago.
- El campo `plan=Serverless` es la familia del producto; el plan gratuito lo indica `deploymentOption`.

**Creación:** solo `erp_ai_rag_saldo_b90c3966`, con `milvus_sync --sync`. La huella `b90c3966…` se comprobó contra el corpus local antes de escribir, y se indexaron 18 fragmentos.

**Validación** (`zilliz_estado_20261130_post.json`):

| Comprobación | Resultado |
|---|---|
| Esquema e índice | `vector` FLOAT_VECTOR(384), AUTOINDEX COSINE, `Loaded` |
| Filas | `count(*)` = 18. La estadística de Zilliz mostraba 0 hasta consolidar el segmento |
| Ids | 18/18 del corpus local; no falta ninguno |
| Versión | `ac7d9967b4ca` en los 8 fragmentos de esquema |
| Texto | Igual al local en 18/18 |
| Vectores | Coseno con el embedding E5 recalculado en local de 1,0 en 18/18 |
| Colecciones anteriores | `erp_ai_rag_v1` y `erp_ai_rag_v2` **idénticas** a la inspección previa (ids, versiones, texto, vectores, índice, 18 filas) |
| Cuota | 3 de 5 colecciones |

**Recuperación** (`evaluar_recuperacion_zilliz.py` → `recuperacion_zilliz_20261130.json`):
- **Referencia:** el Gold v1 (`ai-service/eval/gold/gold_v1.json`), con 16 preguntas redactadas para **este** corpus; 14 tienen fragmentos relevantes.
- **Criterio:** no inferioridad frente a la colección anterior, con las mismas preguntas, el mismo recuperador y las mismas métricas.
  - No se usa el 0,86 citado en informes anteriores: corresponde al corpus v2 local de la ruta libre (otra evaluación, otro corpus y otras preguntas).
  - Un umbral absoluto no tendría base. Lo pertinente es demostrar que la nueva colección no recupera peor que la que sustituye.

| Recuperador | Anterior (`erp_ai_rag_v2`) | Nueva |
|---|---|---|
| Servicio (híbrido RRF léxico + Milvus) | R@1 0,381 · R@3 0,548 · **R@5 0,762** · MRR@5 0,881 | **Idéntico** |
| Solo Milvus | R@5 0,595 · MRR@5 0,833 | **Idéntico** |
| Exacto local (control del ANN) | Igual que solo Milvus | Igual que solo Milvus |

Ninguna pregunta empeora. El servicio respondió siempre por la vía semántica (Milvus), sin caer al léxico.

**Configuración local:**
- `ai-service/.env`: solo `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_saldo_b90c3966` y `AI_RAG_REMOTE_CORPUS_SHA256=b90c3966…`.
- Respaldo previo fuera del repositorio: `%LOCALAPPDATA%\erp-mcp\respaldo-env-ai-service-20261130.txt`, mismo hash que el `.env` anterior y acceso solo del usuario.
- `verificar_par_rag.py`: `OK`. Las comprobaciones de integridad siguen activas.

### 0.2 Reversión coordinada (sin `git reset --hard`)

El par «colección + huella + metadatos» se revierte siempre **junto**; si no, el servicio no arranca en modo Milvus (fallo seguro).

1. **Colección nueva con problemas, sin tocar el código (inmediata):** poner `AI_RAG_MODE=semantico` en `.env` y reiniciar.
   - Usa el mismo corpus v1 en memoria (E5 local + léxico), sin Zilliz.
   - La evaluación muestra que la búsqueda exacta local da los mismos resultados que Milvus en el Gold v1.
   - Para volver: `AI_RAG_MODE=milvus`.
2. **Volver al par anterior (`erp_ai_rag_v2` + `0a52719a…`):**
   1. `git revert 4449b0b`, que restaura los metadatos de esquema, los manifiestos y la huella de la prueba. Es un commit nuevo, sin reescribir historia, y requiere autorización para crearlo.
   2. Restaurar las dos claves de `.env` desde el respaldo.
   3. Ejecutar `verificar_par_rag.py`, que debe dar `OK`, y reiniciar.

   Verificado sin red: el par anterior con los metadatos anteriores arranca.
3. **Corpus del intérprete v2.1.3 → v2.1.2:** sus cambios aún no están confirmados. Se deshacen con `git restore -- ai-service/knowledge/rag_v21_knowledge.json ai-service/knowledge/manifiestos/v21.json ai-service/scripts/rag/construir_corpus_v21.py`.
4. **Sin eliminaciones:** `erp_ai_rag_v1`, `erp_ai_rag_v2` y la nueva colección se conservan. Retirar cualquiera de ellas requiere autorización aparte.

**Estado anterior a la fase B** (registro histórico): el `.env` local tenía `erp_ai_rag_v2` + `0a52719a…`. Con los metadatos nuevos ese par **no arranca** en modo Milvus (`CorpusNotApproved`). Es la comprobación de integridad, que no se desactivó. Hasta crear la colección nueva, el servicio en modo Milvus requiere uno de estos dos caminos: la fase B o la reversión del commit de regeneración.

## 1. Estado real (inspección del 2026-11-30)

| | `erp_ai_rag_v1` | `erp_ai_rag_v2` |
|---|---|---|
| Filas / estado de carga | 18 / Loaded | 18 / Loaded |
| Esquema | `id`, `vector` (FLOAT_VECTOR 384), `tipo`, `fuente`, `version`, `contenido` (≤ 4 096) | Igual |
| Índice | AUTOINDEX, COSINE | AUTOINDEX, COSINE |
| Ids frente al corpus local aprobado (`0a52719a…`, 18 fragmentos) | Los 18; no falta ninguno | Los 18; no falta ninguno |
| Versión de los 8 fragmentos de esquema y relaciones | `fcbda3c6…` (metadatos anteriores) | `5e471d76…` (actual) |
| Texto distinto del local | **1**: `schema:table:journal_entry` (no tiene la columna `transformation_id`) | 0 |
| **Vector ↔ texto** (coseno ≥ 0,999 con el embedding E5 recalculado en local) | 18/18 con su propio texto. Con el texto actual, el fragmento desfasado da 0,99938 | **18/18 con el texto actual** |
| ¿Quién la usa? | Nadie. Era el valor por defecto de `AI_RAG_MILVUS_COLLECTION` (eliminado el 2026-11-30) | **El `.env` local** (`AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2`): es la colección que de verdad usa el servicio |

**Correspondencia real de los vectores.** No se dedujo solo de los metadatos. El script descargó cada vector, recalculó en local (CPU, sin red) el embedding E5 del texto remoto y del texto local, y comparó los cosenos.

**Corrección respecto de los documentos anteriores:**
- `erp_ai_rag_v2` no está «sin uso»: es la colección **funcional** en este equipo y está al día.
- `erp_ai_rag_v1` es la desfasada. Desde el 2026-11-30 ya no puede usarse por omisión: sin la variable, el servicio no arranca en modo Milvus.

**Modelo de embeddings:**
- `intfloat/multilingual-e5-small` (ONNX en CPU, 384 dimensiones, *mean pooling* y normalización L2);
- prefijos `passage:` y `query:`;
- es el mismo en la indexación, en la consulta y en la recuperación local.

## 2. Qué conocimiento usa cada ruta

| Ruta | Recuperación | Qué llega a XiYanSQL |
|---|---|---|
| **Saldo de cuenta** | Híbrida (léxico + Milvus) sobre el corpus v1 de 18 fragmentos | Solo las **relaciones** entre las 4 tablas contables (política `relaciones`, ≤ 2 fragmentos). El texto sale siempre del corpus local aprobado; de Milvus solo se usa el id y la puntuación |
| Familia entrenada | Se calcula la misma recuperación, pero **no se usa**: la evidencia es la fija del entrenamiento | Nada de Milvus |
| Ampliada (libre) | **Local**: módulos del ERP (E5 + léxico) | Esquema del módulo |
| Intérprete (estrategia D) | **Local**: corpus v2.1.1 (`rag_v21_knowledge.json`, 69 documentos + fichas de familias) | No aplica (va a OpenAI) |
| Métrica y compuestas | Ninguna (catálogo determinista o pasos reutilizados) | — |

**Conclusión:**
- **Milvus queda solo para la ruta de saldo**, con el corpus v1 (glosario, reglas, métricas, ejemplos, esquema y relaciones de las 4 tablas contables). Las reglas, las métricas y los ejemplos solo se enviarían con `AI_RAG_MODEL_EVIDENCE=ampliada`, que no está activo.
- **El intérprete sigue con recuperación local.** Su corpus no necesita Zilliz: 88 vectores, búsqueda exacta, 80–90 ms, sin red y sin enviar el vector de la pregunta a un tercero.
- **No falta conocimiento para las rutas actuales.** La prueba funcional de saldo (F09) usó las relaciones correctas. Su diferencia (no incluye la divisionaria 1011) es una **regla de la ruta**, no un problema de recuperación. No se añaden fragmentos: más conocimiento en Milvus no cambiaría ninguna respuesta actual.

## 3. Dependencia crítica con la integración de `develop`

`origin/develop` cambió `prisma/schema.prisma`: en `journal_entry` añade `payroll_period_id` (relación con `payroll_period`). Por eso `tests/test_schema_metadata.py` ya falla en `develop`.

Si se regenera `knowledge/erp_schema_metadata.json` (`python -m ai_service.knowledge.schema_metadata`):

| | Antes | Después |
|---|---|---|
| Versión de los fragmentos de esquema | `5e471d76…` | `ac7d9967…` |
| Texto | — | Cambia `schema:table:journal_entry` (nueva columna) |
| **Huella del corpus** (`AI_RAG_REMOTE_CORPUS_SHA256`) | `0a52719a…` | **`b90c3966…`** |

Con `AI_RAG_MODE=milvus`, si la huella aprobada no coincide, el servicio **no arranca** (`CorpusNotApproved`, por diseño). Por eso, regenerar los metadatos, aprobar la nueva huella y crear la colección nueva **tienen que hacerse juntos** (§4, fase B). Hasta entonces:
- no se regeneran los metadatos;
- la prueba de metadatos se documenta como fallo conocido de `develop`.

## 4. Plan de actualización (cada escritura **requiere tu autorización expresa**)

**Cambio aplicado en el código (2026-11-30, sin escrituras en Zilliz).**
- `AI_RAG_MILVUS_COLLECTION` **ya no tiene valor por defecto**. Con `AI_RAG_MODE=milvus`, si falta, el servicio **no arranca** (`ServiceConfigError`), en lugar de usar en silencio `erp_ai_rag_v1`.
- Si la colección llega vacía por otra vía, `retrieval/factory.py` también la rechaza.
- Prueba: `tests/test_definiciones_negocio.py::test_milvus_requires_an_explicit_collection`.
- Las tres pruebas existentes que usaban el valor por defecto (`test_eval_mode`, `test_model_evidence`, `test_semantic_rag`) ahora declaran `erp_ai_rag_v2`.

**Uso real de Milvus en la configuración final.** Con `AI_ROBUST=jerarquia`, una pregunta de saldo con código de cuenta («saldo de la cuenta 101») va a la ruta de métricas: plantillas fijas y árbol del catálogo, **sin Milvus**. Milvus solo interviene cuando la cuenta se nombra sin código (por ejemplo, «saldo de Caja») y el intérprete la resuelve hacia la ruta de saldo entrenada. La transición de Zilliz es, por tanto, de bajo impacto. Aun así, un par incoherente impide arrancar el servicio en modo Milvus, así que debe hacerse completa.

**Fase A (ahora, sin escrituras).**
- Mantener `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2` y `AI_RAG_REMOTE_CORPUS_SHA256=0a52719a…`, que es el estado verificado.
- **Fijar ambas variables explícitamente en todo entorno**; hoy solo hay uno, el equipo local tras ngrok.

**Pares verificados sin red** (`scripts/rag/verificar_par_rag.py`; evidencia en `verificacion_pares_rag_20261130.txt`):

| Metadatos de esquema | Colección | Huella | ¿Arranca? |
|---|---|---|---|
| Actuales (`5e471d76…`) | `erp_ai_rag_v2` | `0a52719a…` | **Sí** (estado actual y par de reversión) |
| De `develop` (`ac7d9967…`) | `erp_ai_rag_v2` | `0a52719a…` | **No** (`CorpusNotApproved`): no se pueden regenerar los metadatos sin cambiar el par |
| De `develop` (`ac7d9967…`) | `erp_ai_rag_saldo_b90c3966` (nueva) | `b90c3966…` | **Sí** (par de la fase B) |

**Fase B: procedimiento exacto tras integrar `develop`.** Cada escritura en Zilliz requiere tu autorización expresa.

1. **Regenerar los metadatos** en la rama integrada (sin red):

   ```powershell
   cd ai-service; $env:PYTHONPATH = "src"
   .venv\Scripts\python.exe -m ai_service.knowledge.schema_metadata --schema ..\prisma\schema.prisma --out knowledge\erp_schema_metadata.json
   .venv\Scripts\python.exe -m pytest tests\test_schema_metadata.py -q            # debe pasar (hoy falla en develop)
   .venv\Scripts\python.exe -m ai_service.retrieval.milvus_sync                   # huella nueva y 18 fragmentos (sin red)
   ```

   - La huella esperada es `b90c3966511a…` si el esquema no vuelve a cambiar; si cambia, se usa la que muestre el comando.
   - Hay que revisar que solo cambie `schema:table:journal_entry` (nueva columna `payroll_period_id`) y la etiqueta de versión de los 8 fragmentos de esquema.
   - La copia de los metadatos de `develop` calculados el 2026-11-30 está en `erp_schema_metadata_develop_ddcd06b.json`.
2. **Comprobar el par nuevo sin red:**

   ```powershell
   .venv\Scripts\python.exe scripts\rag\verificar_par_rag.py --coleccion erp_ai_rag_saldo_<8 primeros de la huella> --huella <huella>
   ```

   Debe terminar en `OK`.
3. **Comprobar que el nombre no existe** con `scripts\rag\inspeccionar_zilliz.py` (solo lectura). **Abortar si existe.**
4. **Crear e indexar solo la colección nueva** (escritura; autorización):

   ```powershell
   $env:AI_RAG_MODE = "milvus"; $env:AI_RAG_MILVUS_COLLECTION = "erp_ai_rag_saldo_<8>"; $env:AI_RAG_REMOTE_CORPUS_SHA256 = "<huella>"
   .venv\Scripts\python.exe -m ai_service.retrieval.milvus_sync --sync
   ```

   `erp_ai_rag_v1` y `erp_ai_rag_v2` no se tocan.
5. **Verificar con `inspeccionar_zilliz.py`:**
   - 18 filas;
   - versión `ac7d9967…`;
   - texto igual al local en 18/18;
   - vector ↔ texto local con coseno ≥ 0,999 en 18/18.

   Además, el Recall@5 de `retrieval/evaluate_gold.py` debe ser ≥ 0,86.
6. **Cambio atómico** en `ai-service\.env`: `AI_RAG_MILVUS_COLLECTION` y `AI_RAG_REMOTE_CORPUS_SHA256` a la vez, con los metadatos nuevos ya en el código desplegado. Después:
   - reiniciar FastAPI;
   - comprobar `/v1/health`;
   - hacer una consulta de saldo por nombre de cuenta (usa Milvus) y una por código (ruta de métricas).
7. **Reversión** (verificada sin red, par 1):
   - volver a `erp_ai_rag_v2` + `0a52719a…` **y** a los metadatos anteriores, es decir, al código anterior a la regeneración;
   - reiniciar.

   Si solo se revierte una de las tres piezas, el servicio no arranca en modo Milvus: es un fallo seguro.
8. **Retiro de duplicados** (escritura irreversible: autorización aparte, después del periodo de observación):
   1. eliminar `erp_ai_rag_v1` (obsoleta, sin uso);
   2. eliminar `erp_ai_rag_v2`.

   **Estado final:** una sola colección con un nombre que indica su contenido.

**Si no se integra `develop` todavía:** la única acción útil es retirar `erp_ai_rag_v1` (autorización aparte). Ya no puede usarse por omisión.

## 5. Cuota y costos

- **Colecciones:** 2 de 5 permitidas en el plan Free. Durante la fase B habría 3, y al final 1.
- **Tamaño:** 18 × 384 × 4 B ≈ 28 KB de vectores más unos 25 KB de texto por colección. Muy por debajo de los 5 GB.
- **Consumo:** una búsqueda por consulta en las rutas de saldo y familia, bajo para los 2,5 M de vCU al mes.
- **Costo:** 0 en el plan Free. **La API de datos no permite saber qué plan está contratado**; hay que confirmarlo en la consola de Zilliz antes de la fase B.
- **Optimización posible** (no aplicada; sería un cambio de código): la ruta de familia hace una búsqueda en Milvus que luego no usa. Omitirla ahorraría unos 60–90 ms y una consulta a Zilliz por pregunta de familia.
