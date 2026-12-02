# Restaurar o revertir Modelo R final (respaldo 2026-11-30)

**Configuración respaldada:** la consolidada + `AI_ROBUST` (evaluada en el benchmark de 350) + las **definiciones de negocio** del 2026-11-30 (pedidos, inventario, jerarquía contable, períodos y pronósticos; validadas con pruebas funcionales acotadas, no con el benchmark).

| Referencia | Resultado |
|---|---|
| Benchmark de 350 (sin las definiciones; regresión, no evaluación independiente) | TS 66,86 %, EX_r 84,29 % |
| Reservado semántico independiente | TS 11/19 |

## 1. Verificar el respaldo

```powershell
ai-service\.venv\Scripts\python.exe eval\sql\results\modelo_r_final_20261130\crear_respaldo.py verificar   # debe imprimir OK
```

## 2. Revertir sin tocar el código (preferente)

Todas las mejoras están detrás de banderas. El perfil `estable` vuelve al comportamiento anterior:

```powershell
.\scripts\perf\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador '<ids>' -ExplainEffort low -Perfil estable
```

**Reversión por componente**, en orden inverso al de activación (`scripts\perf\perfiles_modelo_r.json`):

| Quitar | Orden | Efecto |
|---|---|---|
| Definiciones de negocio | `-Perfil final -Componentes contable,interprete,integral,compuestas,robustez` | Vuelve exactamente a la configuración B del 2026-11-29 (consolidada + `AI_ROBUST`) |
| Robustez | Quitar `robustez` | Vuelve a la consolidada A′ |
| Compuestas y rangos | Quitar `compuestas` | — |
| Proyección y cuentas | Quitar `integral` | — |
| Estrategia D | Quitar `interprete` | — |
| Mejoras contables | Quitar `contable` | — |

Dentro de `definiciones` cada opción de `AI_ROBUST` (`pedidos`, `inventario`, `jerarquia`, `periodos`, `pronosticos`) también se puede retirar por separado definiendo `AI_ROBUST` a mano.

## 3. Conocimiento del intérprete (no depende de banderas)

- **Qué cambió:** el corpus local pasó de v2.1.1 a **v2.1.2**:
  - se modificaron 2 documentos: `ventas_importe_pedido` y `ventas_producto_vendido`;
  - se añadieron 4: `dist_venta_pedido_factura_cobro`, `dist_kardex_vendido`, `conta_jerarquia_cuentas` y `alcance_pronosticos`.
- **Archivos tocados:** `knowledge/business_rules_v2.json`, `knowledge/rag_v21_knowledge.json` y `knowledge/manifiestos/v21.json`.
- **Para volver a v2.1.1:** restaurar esos tres archivos y `scripts/rag/construir_corpus_v21.py` desde `modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/codigo/ai-service/` (o desde `codigo/` de este respaldo para la v2.1.2).

## 4. Restaurar el código

- **Código:** copiar `codigo\ai-service\{src,tests,scripts,knowledge,inference_server,docs,deploy,requirements}`, `pyproject.toml` y `.gitignore` sobre `ai-service\`.
- **Frontend:** si hace falta, copiar `codigo\lib\ai-assistant\contract.ts`, `contract-final.test.ts.respaldo` (quitando `.respaldo`; así vitest no recoge la copia) y `codigo\components\ai-assistant\AssistantWidget.tsx`.
- **No se respaldan** los `.env*` ni los entornos virtuales.

**Respaldos anteriores**, intactos y verificados por hash antes y después de crear este:
- `modelo_r_optimizacion_semantica/respaldo_consolidado_20261126/` (consolidada sin `AI_ROBUST`);
- `instantanea_final/` de las compuestas v1 y v2 y de la optimización semántica;
- `modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/` y `respaldo_fase2/`;
- `respaldo_pre_mejora_20261125/`.

## 5. Adaptador

`adaptador_qlora_v17\` es una copia de `/home/ronaldo/proyectos/modeloQLoRA/outputs/adapters/xiyansql_v17_json_v10_balanced_full`. `adapter_model.safetensors` = `5c0c8ad5…`, verificado contra el origen en WSL. El origen no se modificó.

## 6. Zilliz (sin escrituras)

- **En uso:** `AI_RAG_MILVUS_COLLECTION=erp_ai_rag_v2` + `AI_RAG_REMOTE_CORPUS_SHA256=0a52719a…` + los metadatos de esquema actuales. Es un par verificado sin red con `scripts/rag/verificar_par_rag.py`.
- **Desde el 2026-11-30 la colección es obligatoria:** sin ella el servicio no arranca en modo Milvus. Para volver al comportamiento anterior del código (valor por defecto `erp_ai_rag_v1`), restaurar `config/settings.py` y `retrieval/factory.py` del respaldo consolidado. **No se recomienda:** `erp_ai_rag_v1` está desfasada.
- **Reversión de la fase B:** colección, huella y metadatos **juntos** (`rag_actualizacion/PLAN_ACTUALIZACION_ZILLIZ_FINAL.md` §4).
