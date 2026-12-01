# Verificación del archivo histórico de grabaciones (`optimizacion_rag_v2/llm_grabado.jsonl`)

## Qué pasó

La primera corrida del experimento de longitud (2026-11-26) añadió 38 líneas al archivo histórico. La causa fue el campo nuevo `InterpretInput.conocimiento`, que cambió la clave de caché.

Esas 38 líneas se movieron a `rag_actualizacion/longitud/llm_grabado.jsonl` y el archivo histórico se restauró a sus 113 líneas.

## Verificación

No existía un hash previo del archivo, así que se verificó reconstruyendo las claves:

- **Método:** se recalculó la clave de interpretación (SHA-256 del modelo, el esfuerzo, la versión de las instrucciones y la entrada exacta) de las 55 preguntas de `eval/modelo_r_rag_v2` (29 de desarrollo y 26 reservadas). Se usaron dos formatos: el anterior, sin `conocimiento`, y el actual, con `"conocimiento": null`.
- **Archivo histórico restaurado:** 113 registros, de los que 55 son interpretaciones. Las **55** tienen claves del formato anterior y **0** del actual. Los otros 58 son explicaciones.
- **Archivo movido:** 58 registros. Sus 29 interpretaciones tienen todas claves del formato **actual**; las otras 29 líneas son explicaciones.

**Conclusión:** el archivo histórico contiene exactamente las grabaciones de la etapa RAG v2 y ninguna posterior.

**SHA-256 del archivo restaurado** (referencia a partir de ahora):
`3ff79d68bd7f673d1d519411c0aea11da1dc49d5a3f54916255a1faf4731510e`
