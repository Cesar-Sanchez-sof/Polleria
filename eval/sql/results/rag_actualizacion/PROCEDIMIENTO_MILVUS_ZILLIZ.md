# Actualización segura de Milvus / Zilliz (procedimiento; NO ejecutado)

> **Corrección del 2026-11-30.** La tabla del 2026-11-26 era errónea: daba `erp_ai_rag_v1` por funcional y `erp_ai_rag_v2` por «sin uso». La inspección de solo lectura del 2026-11-30 (`zilliz_estado_20261130.json`, con los vectores comprobados) y el `.env` del servicio muestran lo contrario. El plan vigente está en `PLAN_ACTUALIZACION_ZILLIZ_FINAL.md`.

**Estado (solo lectura, corregido el 2026-11-30):**

| Colección | Contenido | Estado |
|---|---|---|
| `erp_ai_rag_v1` | 18 fragmentos del corpus v1, de una versión anterior. | **Obsoleta.** 8 fragmentos llevan la etiqueta `fcbda3c6`. Uno (`journal_entry`) tiene el texto y el vector antiguos (le falta `transformation_id`). Ningún entorno debe usarla; desde el 2026-11-30 ya no es el valor por defecto. |
| `erp_ai_rag_v2` | Los 18 fragmentos del corpus v1 aprobado (huella `0a52719a…`), versión `5e471d76`. No es un corpus v2, pese al nombre. | **Funcional**: es la colección que usa el servicio (`AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2`). Texto y vectores al día en 18/18. |

Estado anterior, solo como registro histórico: `zilliz_estado.json` y `auditoria/AUDITORIA_CONOCIMIENTO.md` (2026-11-26).

## Riesgo del sincronizador actual

`python -m ai_service.retrieval.milvus_sync --sync`:

- Llama a `ensure_collection()`, que no hace nada si la colección existe.
- Después llama a `upsert()`, que **sobrescribe por id** en la colección configurada en `AI_RAG_MILVUS_COLLECTION`.

Ejecutarlo sobre la colección funcional (`erp_ai_rag_v2`) reemplazaría sus vectores en el sitio, sin copia previa ni vuelta atrás. **No se debe usar sobre la colección en uso.**

## Procedimiento azul/verde (requiere autorización expresa)

1. **Revisión sin red.** Ejecutar `python -m ai_service.retrieval.milvus_sync` para mostrar la huella y los fragmentos que se enviarían. Comprobar con `scripts/rag/sincronizar_conocimiento.py --corpus v1 --pg` que no hay diferencias.
2. **Nombre nuevo.** Usar un nombre que no exista, por ejemplo `erp_ai_rag_v1_r20261126`. Verificar `has_collection` antes de continuar y **abortar** si ya existe.
3. **Creación e indexado.** Ejecutar `AI_RAG_MILVUS_COLLECTION=<nombre nuevo>` con `milvus_sync --sync`: crea la colección e indexa los 18 fragmentos con los vectores del texto actual. `erp_ai_rag_v1` y `erp_ai_rag_v2` no se tocan.
4. **Verificación de integridad.**
   - Hay 18 filas y los ids coinciden con el corpus local.
   - La versión de los fragmentos es `5e471d76`.
   - Las 36 consultas de `medir_rag_v2.py` y el conjunto Gold de recuperación (`retrieval/evaluate_gold.py`) dan un Recall@5 igual o mayor que con `erp_ai_rag_v2`.
5. **Cambio reversible.** En el entorno del servicio, apuntar `AI_RAG_MILVUS_COLLECTION` a la colección nueva. La huella aprobada no cambia, porque el texto es el mismo.
6. **Reversión.** Volver a `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2` junto con su huella `0a52719a…` y los metadatos anteriores (ver `PLAN_ACTUALIZACION_ZILLIZ_FINAL.md` §4). La colección anterior se conserva hasta decidir su retiro, también con autorización.
7. **Corpus v2.1 en Zilliz (opcional).**
   - Hoy `milvus_sync` solo construye el corpus v1. Indexar v2.1 requiere ampliarlo para leer `rag_v21_knowledge.json`, aprobar su huella (`corpus_fingerprint`) y usar otra colección nueva (`erp_ai_rag_v21_exp`).
   - Volumen: 69 documentos, más 19 fichas si se incluyen. Con 384 dimensiones ocupan unos 135 KB.
   - Cabe en el plan Free (5 colecciones; hoy hay 2).

**Costo:** el plan Free no publica cargos por colección. La API no confirma si el clúster es Free o Serverless de pago; **confirmarlo en la consola de Zilliz** antes de crear nada.

## Recuperación local frente a Milvus

| Criterio | Local en memoria (E5 ONNX en CPU + léxico, RRF) | Milvus / Zilliz Cloud |
|---|---|---|
| Exactitud | Búsqueda exacta (fuerza bruta) sobre 88 vectores. | ANN con `AUTOINDEX` y coseno. Con este tamaño da el mismo resultado; el texto siempre sale del corpus local aprobado. |
| Disponibilidad | Siempre: proceso local, sin red. | Depende de la red y del servicio. `FallbackRetriever` cae al léxico si Zilliz falla, con calidad menor. |
| Latencia | 80–90 ms (p50), dominados por el embedding de la pregunta. | Mismo embedding local más ida y vuelta a Zilliz: 75 ms en la ruta de saldo del benchmark, incluida la parte léxica. |
| Mantenimiento | Ninguno: se indexa al arrancar desde los archivos versionados con manifiesto. | Sincronizar y aprobar la huella en cada cambio, más el procedimiento azul/verde. |
| Privacidad | Ni el corpus ni la pregunta salen del equipo. | La colección guarda el texto de los fragmentos (conocimiento, sin datos del ERP) y **cada consulta envía el vector de la pregunta** a Zilliz. |
| Costo | 0. | 0 en el plan Free, sujeto a sus límites (5 colecciones, 5 GB, 2,5 M de vCU al mes). |
| Escala | Adecuada hasta miles de documentos. | Necesaria con corpus muy grandes o compartidos entre servicios. |

## Recomendación

- **Corpus v2.1 (intérprete):** recuperación **local**.
- **Ruta de saldo:** mantener `erp_ai_rag_v2` (al día) hasta la fase B azul/verde; retirar `erp_ai_rag_v1` (obsoleta) **cuando se autorice**. Detalle en `PLAN_ACTUALIZACION_ZILLIZ_FINAL.md`.
- **`erp_ai_rag_v2`:** es la colección en uso y está al día; su nombre induce a error (contiene el corpus v1). Se sustituirá por una colección con nombre explícito en la fase B y después se retirará, con autorización.
