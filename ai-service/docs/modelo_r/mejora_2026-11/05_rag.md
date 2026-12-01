# 5. RAG: diagnóstico y medición v1 frente a v2 (local)

## Estado actual del RAG (v1)

- **Colección Milvus:** `erp_ai_rag_v1` en esta etapa (2026-11). **Corrección 2026-11-30:** el servicio usa `erp_ai_rag_v2` (al día); `erp_ai_rag_v1` está obsoleta y ya no es el valor por defecto (ver `eval/sql/results/rag_actualizacion/PLAN_ACTUALIZACION_ZILLIZ_FINAL.md`). Contiene 18 fragmentos: 4 tablas contables, sus relaciones, 4 reglas, 4 métricas y 2 ejemplos SQL.
- **Uso en la generación:** solo llega a XiYanSQL en la ruta de saldo de cuenta.
  - La ruta de familia descarta los fragmentos (`generator._family_prompt`).
  - La ruta libre usa el RAG local de módulos (25 tablas) solo para elegir tablas, y pasa `fragments=[]`.

## Corpus v2

- **Contenido:** v1 más 20 reglas verificadas (`knowledge/business_rules_v2.json`), elementos y cuentas PCGE (códigos y nombres del seed, sin movimientos) y las 25 tablas de los 7 módulos con sus notas. En total, 95 fragmentos.
- **Exclusiones:** no incluye preguntas ni respuestas del benchmark, ni valores transaccionales.

## Medición

**Procedimiento:**

- **Recuperación:** local, léxica + E5 ONNX en CPU. No se escribió nada en Zilliz.
- **Consultas:** 36, cada una con sus fuentes relevantes.
- **Script:** `scripts/eval/medir_rag_v2.py`.
- **Resultado:** `eval/sql/results/mejora_2026-11/rag/medicion_rag_v1_v2.json`.

| Corpus | Recuperador | Cobertura | Recall@5 | MRR@5 |
|---|---|---|---|---|
| v1 | léxico | 4/36 | 0,056 | 0,019 |
| v1 | híbrido | 4/36 | 0,111 | 0,046 |
| v2 | léxico | 36/36 | 0,741 | 0,781 |
| v2 | híbrido | 36/36 | **0,944** | **0,912** |

Recall y MRR se calculan sobre las 36 consultas. Las consultas no cubiertas por el corpus cuentan como 0.

**Limitación de la medición:** las consultas y sus etiquetas de relevancia las redactó el mismo equipo que escribió los documentos v2, lo que puede favorecer a v2. Lo que sí es objetivo es la diferencia de cobertura: v1 no contiene el conocimiento para 32 de las 36 necesidades.

## Decisión

- **Dónde se usa hoy el conocimiento:** el contenido v2 se aplica de forma **determinista** en la ruta de métricas (fórmulas, jerarquía y naturaleza). Ahí cada cifra es demostrable, a diferencia de un fragmento recuperado que un modelo podría interpretar mal.
- **Pendiente de autorización:** crear la colección experimental `erp_ai_rag_v2_exp` en Zilliz y medir el efecto de inyectar 1 o 2 fragmentos v2 en el prompt de la ruta libre. El prompt tiene un presupuesto de 1 024 tokens y hay riesgo de `PROMPT_TOO_LONG`.
- **Colección funcional:** `erp_ai_rag_v1` no se modificó.
