# 11. Estado de la integración con el ERP (Vercel) y con MCP

## Estado actual

- **Nada desplegado.**
  - No hubo commits, push ni despliegues.
  - El chatbot en Vercel y el servidor MCP en uso siguen con la versión anterior.
- **Compatibilidad con las banderas apagadas** (el valor por defecto): el servicio se comporta exactamente como antes.
  - El cuerpo enviado a OpenAI es idéntico.
  - El SQL no se modifica.
  - Lo garantizan las pruebas `test_disabled_*`.

## Frontend (Next.js, Vercel)

**Cambios solo aditivos:**

- `lib/ai-assistant/contract.ts` acepta `ruta: "metrica"` en el diagnóstico.
- `components/ai-assistant/AssistantWidget.tsx` muestra la etiqueta «métrica contable (plantilla verificada, cálculo determinista)».

**Verificación:** `npx tsc --noEmit` sin errores en esos archivos.

**«Ver detalles del cálculo»:** reutiliza el campo `detalle`, que ya existía. Muestra el título, el período, la etiqueta de cada cifra con su fórmula o código PCGE y la nota «Fórmula: …». No se añadieron campos obligatorios al contrato.

**«Ver traza técnica»:** reutiliza `diagnostico` con la ruta `metrica` y el SQL de la plantilla.

**Orden de despliegue obligatorio:**

1. Desplegar el frontend.
2. Activar `AI_METRICS_CATALOG` en el servicio.

Si se activa antes, un proxy antiguo rechaza las respuestas **en modo diagnóstico** que traen `ruta: "metrica"`. Las respuestas normales no se ven afectadas.

## MCP (Modelo R)

- El servidor MCP (`ai_service/mcp_server/`) llama al mismo `/v1/queries`, así que **hereda** las mejoras según las banderas del servicio, sin cambios propios.
- Autenticación WorkOS, acceso por `127.0.0.1` y logs con solo `id_traza`: sin cambios.
- Las pruebas `tests/test_mcp_*.py` pasan dentro de la suite (640 passed).
- No se hizo una llamada `consultar_erp` real con las banderas activas. Queda como paso de verificación antes del despliegue.

## Pasos para activar en producción (requieren autorización)

1. Revisar el diff y hacer commit en `feature/mcp-modelo-r`, con PR a `develop`.
2. Desplegar el frontend en Vercel.
3. En el entorno del `ai-service`, activar `AI_METRICS_CATALOG=1`, `AI_PERIOD_YEAR=1`, `AI_SEMANTIC_REPAIR=1` y `AI_EXPLAIN_CONTEXT=1`. `AI_TRACE_FILE` es opcional y solo local, porque escribe preguntas en disco.
4. Prueba de humo con las dos preguntas del docente, desde el widget y desde MCP.
5. Reversión inmediata si hace falta: poner las banderas a 0 (ver `07_reversion.md`).
