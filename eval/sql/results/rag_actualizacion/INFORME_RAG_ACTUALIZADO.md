# RAG actualizado de Modelo R: informe final de la etapa

**Fecha:** 2026-11-26.

**Restricciones cumplidas:**

- XiYanSQL y QLoRA v1.7 sin cambios.
- Sin entrenamiento.
- PostgreSQL solo en lectura.
- Ninguna colección de Zilliz modificada.
- Sin commits ni despliegues.
- No se repitió el benchmark de 350.

## Resumen

1. **Conocimiento actualizado.** El corpus **v2.1** tiene 69 documentos verificados contra Prisma, el catálogo real de PostgreSQL y los servicios del ERP:
   - Cubre las 25 tablas autorizadas.
   - No tiene columnas no autorizadas.
   - Conserva los 55 documentos de v2 y corrige 2.

   Hay además un mecanismo de **sincronización** con manifiestos y huellas. El corpus v1 queda auditado: está desactualizado y describe 11 columnas no autorizadas.
2. **Mejor estrategia de integración: D.** Consiste en entregar el conocimiento al **intérprete OpenAI** en la misma llamada, junto con fichas de forma de las consultas entrenadas.
   - **Desarrollo (52 casos):** EX 29 → **38**, McNemar p = 0,035; columnas 34 → 43.
   - **Reservado (45 casos, una sola ejecución):** EX 25 → **27**, p = 0,75, no significativo; columnas 27 → **33**.
3. **Inyección directa en XiYanSQL: sin beneficio.** No mejora con ningún presupuesto (768 a 2 048 tokens), ni sola ni combinada con D.
4. **Ventana de contexto.** El límite de 768 tokens es una condición del entrenamiento QLoRA (`max_length` 1024 menos 256 de salida), no del modelo base (32 768) ni de la VRAM.
   - Ampliarla es estable: +70 MB de VRAM y unos +220 ms de generación.
   - No mejora EX.
   - Se mantiene el perfil estable.

## 1. Comparación A–E (desarrollo: RAG v2 29 + conjunto nuevo 23 = 52)

**Base común:** banderas estables (catálogo, año, reparación, contexto de explicación).

**Interpretaciones:**

- A las grabó.
- B, DR, DL y DB las reproducen.
- C, D y E cambian la entrada del intérprete, así que corren en vivo; se grabaron para los controles.
- A2 repite A en vivo para medir la variabilidad del intérprete.

**Configuraciones:**

| Config. | Qué hace |
|---|---|
| A | RAG v1 (estable) |
| A2 | A repetida en vivo |
| B | Inyección v2.1 en XiYanSQL, k = 2 |
| C | v2.1 en el intérprete |
| **D** | C + fichas de las familias |
| E | D selectivo |

**Resultados** (EX = EX estricto; coincide con el EX admitiendo permutación de columnas):

| Config. | EX | Cifras compuestas | Columnas | Filtros | Tablas | Agregación | Rechazos | Reintentos | Rutas (libre / familia) | Frente a A (mejoran / empeoran, p) |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 29 | 13/17 | 34 | 40 | 47 | 49 | 2 | 4 | 37 / 14 | — |
| A2 | 28 | 13/17 | 35 | 42 | 48 | 49 | 1 | 5 | 36 / 15 | 2 / 3 (ruido) |
| B | 29 | 14/17 | 33 | 39 | 45 | 45 | 3 | 5 | 37 / 14 | 1 / 1, p = 1 |
| C | 34 | 15/17 | 38 | 43 | 50 | 48 | 1 | 7 | 37 / 14 | 7 / 2, p = 0,18 |
| **D** | **38** | **16/17** | **43** | **45** | 48 | 48 | 1 | 4 | **47 / 4** | **12 / 3, p = 0,035** |
| E | 35 | 13/17 | 42 | 45 | 49 | 49 | 2 | 5 | 46 / 5 | 9 / 3, p = 0,15 |

**Por tipo de pregunta, A → D:**

| Tipo | A | D |
|---|---|---|
| Familia | 1/11 | 6/11 |
| Ruta libre | 28/36 | 30/36 |
| Conversacional | 0/2 | 2/2 |
| Compuestas (cifras) | 1/3 | 3/3 |

**Por módulo, A → D:**

| Módulo | A | D |
|---|---|---|
| Caja | 3/4 | 4/4 |
| Compras | 6/11 | 8/11 |
| Contabilidad | 6/10 | 9/10 |
| Inventario | 6/7 | 6/7 |
| Pedidos | 4/10 | 6/10 |
| Ventas | 4/10 | 5/10 |

**Por qué funciona D:**

- Las fichas describen la forma de salida de cada consulta entrenada: qué agrupa, qué métricas devuelve y que no filtra.
- Con ellas el intérprete deja de elegir una familia cuya salida no es la pedida, por ejemplo un total desglosado por tipo de comprobante o una tabla con `supplier_id`.
- Las preguntas de seguimiento pasan a la ruta libre con la forma correcta.
- La ruta de familia baja de 14 a 4 casos.
- Es justo el problema detectado en el benchmark: 63 de los 117 fallos por columnas estaban en la ruta de familia.

**Empeoramientos de D (3):** RAG-004, RAG-017 y SE-037, causados por la variación en la interpretación de la ruta libre.

**Costo de D:**

- Unos 219 tokens de entrada más por interpretación (≈ 766 caracteres, sobre unas 2 900 de instrucciones), aproximadamente US$ 0,00002 por consulta.
- Selección local de 90 ms (p50).
- XiYanSQL no cambia: 519 tokens de media frente a 495.

### Validación en los reservados (45 casos: RAG v2 26 + conjunto nuevo 19; sellos verificados; una sola ejecución)

| Config. | EX | Cifras | Columnas | Filtros | Tablas | Agregación | Fidelidad | Rechazos | Rutas (libre / familia) | p50 |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 25 | 9/12 | 27 | 37 | 39 | 38 | 39/41 | 4 | 31 / 13 | 10 745 ms |
| **D** | **27** | 9/12 | **33** | **39** | **41** | **39** | 38/40 | 5 | 37 / 7 | 9 440 ms |

**McNemar:** EX 6 / 4, p = 0,75.

**Lectura honesta:**

- La mejora de la **proyección de columnas** se confirma: +9 en desarrollo y +6 en el reservado.
- La mejora de EX es positiva pero menor, y **no es significativa** en el reservado.
- La variabilidad del intérprete entre corridas sin cambios es de ±2–3 casos (A frente a A2).
- El reservado RAG v2 ya se había usado una vez para validar (no para ajustar) en la etapa anterior; el reservado del conjunto nuevo se usó aquí por primera vez.
- La optimización integral necesitará otro conjunto reservado.

## 2. Presupuesto de contexto de XiYanSQL

**Condiciones:**

- 29 casos de desarrollo, con las mismas interpretaciones en todas las variantes.
- Servidor reiniciado con cada límite mediante `iniciar_xiyan.ps1 -MaxTotalTokens`.
- Registros del servidor en `longitud/servidor_*.log`.

| Entrada (total) | v1: EX | v1: rechazos | v2.1: EX | v2.1: tokens medios / máx. | VRAM pico | Generación p50 | Truncamientos | `PROMPT_TOO_LONG` |
|---|---|---|---|---|---|---|---|---|
| **768 (1 024, estable)** | 24 | 2 | 24 | 579 / 735 | 5,46 GiB | 3 402 ms | 0 | 0 |
| 1 024 (1 280) | 24 | 1 | 23 | 655 / 923 | 5,49 GiB | 3 479 ms | 0 | 0 |
| 1 536 (1 792) | 24 | 1 | 24 | 711 / 1 075 | 5,52 GiB | 3 495 ms | 0 | 0 |
| 2 048 (2 304) | 24 | 1 | 24 | 766 / 1 125 | 5,53 GiB | 3 626 ms | 0 | 0 |

**Origen del límite:**

- `configs/qlora_v17_json_v10_balanced.yaml` fija `max_length: 1024`, y el perfil reserva 256 tokens de salida.
- XiYanSQL-QwenCoder-7B admite 32 768 posiciones.
- La caché KV ocupa unos 56 KB por token (28 capas, 4 cabezas KV, dimensión 128), y el modelo NF4 ocupa 5,19 GiB de 7,96.

**Resultado:**

- Con hasta 2 304 tokens, el sistema es estable y sin truncamientos, pero no mejora EX.
- El único efecto en v1 es 1 rechazo menos: cabe una tabla más en el esquema.
- El contexto v2.1 inyectado crece hasta 1 125 tokens sin aprovecharse.

## 3. Combinaciones (reproduciendo las interpretaciones de D)

| Config. | EX | Cifras | Columnas | Filtros | Rechazos | Frente a D |
|---|---|---|---|---|---|---|
| DR (D repetida) | 38 | 16 | 43 | 45 | 1 | 0 SQL distintos: reproducción determinista |
| DL (D con 1 024 de entrada) | 38 | 16 | 44 | 46 | 0 | 0 / 0 |
| DB (D + inyección v2.1) | 38 | 14 | 43 | 46 | 2 | 0 / 0; peores cifras y más rechazos |

**Atribución:**

| Factor | Efecto |
|---|---|
| Actualización del conocimiento | v2.1 frente a v2 en inyección directa: neutro (B frente a A; estudio anterior). |
| Estrategia de integración | En el intérprete con fichas (D): **+9 en desarrollo y +2 en el reservado**; columnas +9 y +6. |
| Ampliación del contexto | Neutro (como mucho, −1 rechazo). |
| Combinaciones | Sin ganancia adicional; con inyección directa (DB), peor en cifras. |

## 4. Consolidación del conocimiento

**Se conservan:**

- `knowledge/rag_v21_knowledge.json` (69 documentos con `destinos`).
- `knowledge/sync.py` y `scripts/rag/sincronizar_conocimiento.py`.
- Manifiestos `knowledge/manifiestos/v1.json` y `v21.json`.
- `business_rules_v2.json` con la regla de stock bajo corregida.
- `scripts/rag/construir_corpus_v21.py`, con el registro de cambios.

**Separación entre conocimiento y estrategia:**

- El corpus v2.1 está disponible para el intérprete (D) y, opcionalmente, para XiYanSQL (B).
- Los ejemplos SQL **nunca** van a XiYanSQL.

**Sin regresiones por defecto:** con todas las banderas apagadas, el cuerpo enviado a OpenAI y el prompt de XiYanSQL son idénticos a los de la versión estable. Lo comprueban las pruebas.

**Mantenimiento:**

1. `sincronizar_conocimiento.py --corpus v21 --pg` señala los documentos afectados por un cambio de esquema, enum, allowlist, regla o archivo del ERP.
2. Se revisan solo esos documentos.
3. Se vuelve a ejecutar con `--generar`.

**Corpus v1:** se mantiene como corpus aprobado de Milvus, sin cambios. Sus 11 columnas no autorizadas y sus 3 reglas obsoletas quedan documentadas. Retirarlo o actualizarlo cambia la huella aprobada y requiere sincronizar Zilliz, lo que necesita autorización.

## 5. Infraestructura: estrategia recomendada

| Opción | Evaluación |
|---|---|
| **Local en memoria** (E5 ONNX en CPU + léxico, RRF) | 88 documentos (69 + 19 fichas). Selección en 80–90 ms, sin costo ni dependencia externa; el texto nunca sale del equipo. **Recomendada para v2.1.** |
| Milvus/Zilliz (`erp_ai_rag_v1`) | Se mantiene para la ruta de saldo con el corpus v1 aprobado. Sus vectores de esquema son de una versión anterior (`fcbda3c6`); conviene sincronizar, pero es una escritura que requiere autorización. |
| `erp_ai_rag_v2` (existente) | No es v2: duplica v1 con vectores actuales. No se tocó; conviene renombrarla o documentarla. |
| `erp_ai_rag_v21_exp` en Zilliz | Viable en el plan Free (5 colecciones, 5 GB; unos 88 × 384 vectores ≈ 135 KB). No aporta frente a la recuperación local con este tamaño. **No creada:** la API no confirma si el clúster es Free; requiere autorización. |
| Híbrida | Local para el intérprete; Zilliz solo si el corpus crece a miles de documentos o se comparte entre servicios. |

## 6. Latencia, VRAM y costos

| Recurso | Valor |
|---|---|
| Latencia | D frente a A en el reservado: p50 9 440 frente a 10 745 ms (ambas en vivo); más rutas libres y menos reintentos. Selección de conocimiento: 90 ms. |
| VRAM | 5,19 GiB asignados al cargar; pico de 5,46–5,53 GiB entre 1 024 y 2 304 tokens totales. |
| OpenAI en esta etapa | Unas 451 llamadas grabadas + unas 97 de A2 en vivo ≈ 550 llamadas, **≈ US$ 0,2–0,35** (estimado; el importe exacto está en el panel de OpenAI). |
| Zilliz | US$ 0: solo lectura. |
| GPU | Local. |

## 7. Configuración recomendada

1. **Producción:** mantener la configuración estable. D (`AI_RAG_INTERPRETER=v21_familias`) es la mejor estrategia encontrada y mejora claramente la proyección, pero su ganancia de EX no fue significativa en el reservado. Se propone validarla en el benchmark de 350 antes de activarla.
   - **Costo estimado:** 350 consultas × unas 2 llamadas ≈ 700 llamadas, **≈ US$ 0,4–0,6**, 60–70 minutos.
   - **Requiere autorización.**
2. **Mantener desactivados:** `AI_RAG_CORPUS=v1` (sin inyección directa) y el perfil de inferencia estable, sin `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`.
3. **Conservar:** el corpus v2.1 y la sincronización como base de conocimiento vigente.

## 8. Reversión

- **Banderas:** quitar `AI_RAG_INTERPRETER`, `AI_RAG_CORPUS`, `AI_RAG_SQL_K` y `XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`. Con eso todo queda en la versión estable.
- **Servidor de inferencia:** se reinició con el perfil estable (`iniciar_xiyan.ps1 -Warmup -QueueWait 10`).
- **Código y respaldo:** los archivos nuevos se pueden borrar sin efecto con las banderas apagadas. Respaldo previo: `eval/sql/results/modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/`, con su manifiesto SHA-256.
- **Zilliz:** sin cambios.
- **Evidencias históricas:** `optimizacion_rag_v2/llm_grabado.jsonl` se restauró a sus 113 líneas originales. Las líneas que añadió por error la primera corrida de longitud se movieron a `longitud/llm_grabado.jsonl`.

## 9. Limitaciones pendientes

- La mejora de D en el reservado no es significativa. Hace falta una validación mayor (350) o más casos.
- Las grabaciones de reproducción anteriores a esta etapa no se pueden reutilizar: la clave de caché incluye el nuevo campo `conocimiento` (nulo).
- D empeora algunos casos de la ruta libre por la variación de la interpretación.
- Los vectores de `erp_ai_rag_v1` están desfasados.
- El corpus v1 sigue describiendo columnas no autorizadas hasta que se autorice su resincronización.
- Fuera del alcance del RAG: la proyección fija de la ruta de familia cuando se elige (capa de proyección determinista), los cálculos compuestos y las preguntas de seguimiento con más turnos. Se abordarán en la optimización integral, que necesita un nuevo conjunto reservado.
