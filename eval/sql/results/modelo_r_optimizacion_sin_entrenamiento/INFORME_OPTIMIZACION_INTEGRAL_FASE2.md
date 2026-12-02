# Optimización integral sin entrenamiento: fase 2 (tras la evaluación de 350 con la estrategia D)

**Fecha:** 2026-11-26.
**Punto de partida:** estrategia D (`AI_RAG_INTERPRETER=v21_familias`), EX de 63,7 % en el benchmark de 350.

**Sin cambios en esta fase:**

- Modelo base y QLoRA v1.7.
- Validaciones de seguridad.
- Producción: no se activó nada.
- Base de datos y Zilliz: solo lectura.
- Repositorio: sin commits.

## 1. Cambios (todos reversibles; desactivados por defecto)

| Cambio | Mecanismo | Motivo (corrida de 350 con D) |
|---|---|---|
| **Proyección en la ruta de familia** (`AI_INTEGRAL=proyeccion`) | `sqlgen/projection.py`. Si se pide un total sin desglose, envuelve el SQL con `SELECT COALESCE(SUM(m),0)`. Si no, quita el identificador cuando hay un nombre legible y conserva solo las métricas de la unidad pedida (importe frente a conteo). Las reglas salen de la pregunta y de `query_families_v1.json`, no del Gold. El SQL envuelto **vuelve a pasar** por el validador y por el ejecutor de solo lectura. | 19 de 29 casos de familia fallaban solo por la forma. |
| **Proyección en la ruta libre** (misma opción) | Quita `id` / `*_id` de la proyección exterior cuando el resultado ya trae un nombre y la pregunta no pide el identificador. No se aplica con `DISTINCT` ni si el `ORDER BY` usa esa columna, y el `GROUP BY` no se toca. | Unas 9 de las 20 regresiones de D. |
| **Referencias PCGE ampliadas** (`AI_INTEGRAL=cuentas`) | `parse_account_ref(..., extended=True)` acepta «elemento contable N», «cuenta contable 70» y «clase N del plan contable». | Las 8 preguntas de «saldo neto del elemento contable N» nunca llegaban a PostgreSQL. |
| **Corpus v2.1.1** (contenido, no bandera) | Se corrigió el documento `compras_informales`: siempre `annulled = FALSE`, y `purchase_type` solo para «gastos operativos» o compras de inventario. La fuente es `purchase-without-voucher.ts` (L34-L98 y L157-L240). El corpus se valida sin errores contra Prisma y PostgreSQL y el manifiesto `v21.json` se regeneró. | 4 regresiones de D (compras informales). |

**Fases descartadas:**

- **Filtros canónicos (fase C).** El ERP solo documenta dos filtros de estado:
  - `journal_entry.status = TRUE` ya se impone siempre (P-4).
  - `sales_invoice.status = 'Issued'` es el único estado presente en los datos, así que el filtro no tiene efecto, y la reparación semántica los elimina a propósito.
  - Para ir más allá habría que deducir filtros de los fallos de TS, que se calculan con el Gold. Eso no está permitido.
- **Compuestas y conversacionales (fase E).** En desarrollo no había fallos que corregir: 3/3 cifras clave en las compuestas y 2/2 en las conversacionales. El reservado reveló la brecha (§3).

## 2. Desarrollo (52 casos; las interpretaciones de D se reproducen)

| Configuración | EX | Columnas | Filtros | Mejoran frente a DR | Empeoran |
|---|---|---|---|---|---|
| DR (línea base D) | 38 | 43 | 45 | — | — |
| D211 (corpus v2.1.1) | 39 | 43 | 45 | SE-037 | 0 |
| DPK, solo familia (primera medición) | 40 | 45 | 45 | SE-001, SE-005 | 0 |
| **DPK** (D211 + proyección en ambas rutas + cuentas) | **42** | **46** | 45 | RAG-045, SE-001, SE-005, SE-037 | **0** |

- Significación: 4 mejoras y 0 regresiones, McNemar exacto p = 0,125. No es significativo con 52 casos, pero no hay ninguna regresión.
- Solo 3 llamadas nuevas a OpenAI: las preguntas que recuperan el documento corregido.
- Latencia sin cambios (p50 de 4,9–5,0 s con reproducción).

## 3. Reservado independiente `eval/modelo_r_integral/` (34 casos; ejecutado una sola vez)

- El sello `898f263c…` se verificó antes de ejecutar.
- D corrió **en vivo**. DPK reprodujo **las mismas** interpretaciones, así que la comparación está emparejada.

| Indicador | D | DPK |
|---|---|---|
| **EX** | 16/34 | **17/34** |
| Columnas correctas | 19 | **21** |
| Filtros | 24 | 24 |
| Cifras clave (casos con claves) | 19/27 | 19/27 |
| Fidelidad de la explicación | 30/30 | 30/30 |
| Rechazos | 3 | 3 |

### Por tipo

| Tipo | D: EX | D: cifras | DPK: EX | DPK: cifras |
|---|---|---|---|---|
| Familia | 6/10 | 6/7 | **7/10** | 6/7 |
| Libre | 9/11 | 6/7 | 9/11 | 6/7 |
| Compuesta | 0/7 | 2/7 | 0/7 | 2/7 |
| Contable | 0/2 | 2/2 | 0/2 | 2/2 |
| Conversacional | 1/4 | 3/4 | 1/4 | 3/4 |

### Lectura de los resultados

- **INT-004** («proveedor al que más le compramos») pasa a ser correcto al quitar el identificador.
- **INT-006** conserva solo el importe pedido («el dinero que generó cada uno») y acierta en columnas, pero no en valores.
- La métrica `agregacion_ok` baja de 26 a 24. Es un artefacto: solo mira el SELECT exterior, y tras el envoltorio las agregaciones quedan dentro de la subconsulta.
- **No hay regresiones.**

### Brecha encontrada en las compuestas (2/7 cifras clave)

- **INT-025** («¿cuánto más se cobró en noviembre que en octubre?») e **INT-026** (variación porcentual de compras entre dos meses): la ruta libre resuelve un solo período. La comparación entre períodos solo existe para los indicadores del catálogo contable (`_compare_metric`).
- **INT-028** («con comprobante y sin comprobante»): el validador rechazó el SQL. Combina dos tablas sin relación.
- **INT-029**: el porcentaje sale de una sola consulta, con una cifra dudosa (100 %).

**Propuesta:** extender la descomposición en períodos (`resolve_months` + `_compare_metric`) a la ruta libre. Se ejecutaría la misma consulta en cada período y se calcularían la diferencia y la variación con `Decimal`.

Como este reservado ya se usó, **la validación de esa propuesta necesita un reservado nuevo**.

## 4. Costo

| Concepto | Llamadas a OpenAI | Costo aproximado |
|---|---|---|
| Desarrollo | 3 | — |
| Reservado | 63 (34 interpretaciones y 29 explicaciones de D; DPK sin llamadas nuevas) | — |
| **Total** | **≈ 66** | **US$ 0,04** |

## 5. Configuración recomendada

- **Para evaluación y para la próxima corrida de 350** (requiere autorización):
  - Banderas estables + `AI_RAG_INTERPRETER=v21_familias` + **`AI_INTEGRAL=proyeccion,cuentas`**.
  - Corpus v2.1.1.
- **Producción:** sin cambios hasta tu autorización.
- **Riesgo de sobreajuste:** la proyección y las cuentas se diseñaron a partir del análisis de errores de los 350. Una nueva corrida de 350 se debe informar como **optimista** en las familias de comprobantes y medios de pago y en las 8 preguntas de elemento.
- **Convención de signo:** en las preguntas de elemento la ruta `metrica` usa el signo del ERP (naturaleza de la cuenta), mientras que el benchmark usa debe − haber. En los elementos acreedores, EX puede seguir fallando aunque la respuesta sea correcta para el ERP.

## 6. Reversión

- **Banderas:** quitar `AI_INTEGRAL` deja el comportamiento idéntico a D.
- **Código:** restaurar desde `respaldo_fase2/`, que tiene manifiesto SHA-256.
- **Corpus:** restaurar desde `respaldo_fase2/ai-service/knowledge/`. Hashes previos en `sha256_corpus_v21_previo.txt`.

## 7. Archivos

- **Código nuevo:** `ai-service/src/ai_service/sqlgen/projection.py`.
- **Código modificado:**
  - `metrics/accounting.py`
  - `sqlgen/generator.py`
  - `sqlgen/family_result.py`
  - `orchestrator/pipeline.py`
  - `orchestrator/ports.py`
  - `config/settings.py`
  - `assembly.py`
- **Pruebas:** `tests/test_integral_projection.py` (24 casos). La suite completa da 691 passed y 6 skipped.
- **Corpus:**
  - `scripts/rag/construir_corpus_v21.py`
  - `knowledge/rag_v21_knowledge.json` (v2.1.1, `19508ab8…`)
  - `knowledge/manifiestos/v21.json`
- **Evaluación:**
  - `rag_actualizacion/comparacion_desarrollo/{D211,DPK_familia,DPK}`
  - `modelo_r_optimizacion_sin_entrenamiento/reservado_integral/`
  - `scripts/eval/evaluar_reservado_integral.ps1`
