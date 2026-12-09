# 09 · End-to-End real

- **Tipo:** End-to-End (servicios reales, sin mocks)
- **Estado:** Diseñado; **pendiente de ejecución**. No hay resultados todavía.

- El código es un script de evaluación, no una prueba de pytest: [`scripts/eval/e2e_modelo_r.py`](../../scripts/eval/e2e_modelo_r.py). Recorre el contrato del proxy del ERP → AI Service :8002 → OpenAI → RAG/Zilliz → XiYanSQL + QLoRA v1.7 :8011 → validador → PostgreSQL (solo lectura).
- Se mantiene fuera de `tests/` para que pytest nunca lance servicios reales con costo.
- Ampliación planificada: 10 preguntas representativas sobre la réplica congelada (127.0.0.1:5455) con referencias Gold verificables, sin modificar el pipeline. Requiere XiYanSQL, FastAPI y la réplica encendidos y consume la API de OpenAI (≈ US$ 0,01).
- Cuando se ejecute, sus evidencias se guardarán en `resultados/` con `origen: script externo con servicios reales`.
