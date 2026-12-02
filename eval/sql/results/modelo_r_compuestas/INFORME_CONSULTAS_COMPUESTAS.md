# Consultas compuestas: planificación, ejecución por pasos y cálculo verificable

**Fecha:** 2026-11-26.
**Bandera experimental:** `AI_COMPOSITE=1`, desactivada por defecto y no activada en producción.
**Base:** configuración estable + estrategia D + `AI_INTEGRAL=proyeccion,cuentas` + corpus v2.1.1.

**Sin cambios en esta etapa:**

- XiYanSQL v1.7 y modelo base.
- Seguridad.
- ERP: módulos y datos.
- Base de datos: solo lectura.
- Repositorio: sin commits.

## Resumen

| Reservado compuesto (21 preguntas, sellado `d3d20667…`, una sola ejecución) | Actual | **Con `AI_COMPOSITE`** |
|---|---|---|
| Cifras clave de los componentes (todas correctas en el caso) | 5/20 | **16/20** |
| Componentes correctos (sobre el total de cifras) | 14/42 | **37/42** |
| Cálculos correctos (diferencia, variación, porcentaje, margen…) | 3/18 | **12/18** |
| Preguntas cubiertas (respondidas) | 11/21 | **20/21** |
| Aclaración cuando el período es ambiguo | 0/1 | **1/1** |
| No sumar unidades con soles | 1/1 | 1/1 |
| «No calculable» respetado (base cero) | 0/1 | **1/1** |
| Fidelidad de la explicación | 10/10 | 19/20 |
| Latencia p50 / p95 | 16,8 / 26,5 s | 20,1 / 24,2 s |

En el **reservado anterior** `modelo_r_integral` había 2 de 7 compuestas bien resueltas. Ese conjunto ya está consumido y no se volvió a ejecutar.

**Regresión** (52 casos de desarrollo de las etapas anteriores, con la bandera activa e interpretación en vivo): EX de 42 frente a 42.

- Mejoran 2 y empeoran 2, en ambos casos por variación del intérprete en la ruta libre.
- El plan compuesto solo se activó en las 3 preguntas que sí eran compuestas.

## 1. Diagnóstico de las consultas compuestas

Antes de esta etapa:

- La **ruta libre** resolvía un solo período y una sola medida. En «¿cuánto más se cobró en noviembre que en octubre?» devolvía solo noviembre.
- Las **comparaciones entre períodos** existían únicamente para los indicadores del catálogo contable (`_compare_metric`, dos meses) y para familias escalares (dos planes).
- Las **combinaciones** de medidas distintas (con frente a sin comprobante, cobrado frente a facturado) no tenían un mecanismo propio. XiYanSQL intentaba una sola consulta y solía fallar o recibir el rechazo del validador.
- No se pedía aclaración ante una comparación sin períodos («¿cuánto crecieron las compras?»).

## 2. Arquitectura de planificación y ejecución

**Plan secuencial tipado.** Se descartó un grafo libre para que la validación sea trivial y no haya ciclos.

1. **Plan** (`composite/plan.py`). El intérprete lo describe en **la misma llamada** de interpretación, en el campo `compuesta` del esquema estricto:
   - **Pasos:** de 1 a 4 preguntas simples, cada una con una sola cifra.
   - **Operaciones:** de 0 a 4, de una **lista cerrada**, que solo referencian pasos u operaciones **anteriores**.
   - El backend valida ids, referencias, aridad y forma (`PlanError`). Un plan inválido no cae en error: la pregunta sigue como consulta simple.
   - No hay expresiones, código ni SQL del intérprete.
2. **Pasos** (`composite/executor.py`). Cada paso recorre **el pipeline completo** como una subpetición con su propio id de traza:
   - prefiltro;
   - intérprete con la estrategia D;
   - la ruta adecuada: catálogo de métricas, familia, XiYanSQL o saldo;
   - SQL Validator;
   - permisos por módulo;
   - Executor de solo lectura;
   - cálculo.

   El paso **no se explica**. El BudgetGuard le aplica sus límites por petición (una interpretación) y el ejecutor acota el total.
3. **Comparación entre períodos.**
   - Los períodos los resuelve el **backend** (`composite/periods.py`), nunca el LLM.
   - El paso se ejecuta una vez y su **SQL ya validado se reescribe** con las fechas de cada período (`composite/rewrite.py`), con los mismos filtros, tablas y definiciones.
   - Si devuelve una fila, todos los períodos se leen en **una sola sentencia**, un `CROSS JOIN` de subconsultas, y PostgreSQL usa **la misma instantánea**. El validador rechaza `UNION` y esa regla no se tocó.
   - Las rutas sin SQL reescribible (catálogo contable, saldo) ejecutan el paso por período, con la frase de período sustituida.
4. **Cálculo** (`composite/compute.py`): con `Decimal` y `ROUND_HALF_UP`, comprobando unidades, división por cero y datos ausentes.
5. **Verificación y respuesta** (§7–8).

**Límites:**

- 4 pasos, 4 períodos y 4 operaciones.
- 90 s de tiempo total.
- Los reintentos son los de cada ruta.
- Los pasos no anidan otros planes.

## 3. Operaciones compatibles

| Operación | Fórmula | Unidades |
|---|---|---|
| suma | a + b (+ …) | Misma unidad |
| diferencia | a − b | Misma unidad |
| promedio | (a + b + …) / n | Misma unidad |
| razón | a / b | Misma unidad → número; importe / cantidad → importe (importe medio por comprobante) |
| porcentaje / participación | a / b × 100 | Misma unidad → % |
| variación | (b − a) / \|a\| × 100 | Misma unidad → %; base cero → no calculable |
| margen | (a − b) / a × 100 | Misma unidad → % |
| Comparación de períodos | Valores por período, diferencia y variación entre consecutivos (y del primero al último si hay más de dos) | La de la medida |

- **Rankings, acumulados y participación por categoría:** siguen resolviéndolos las rutas existentes dentro de cada paso, con agrupación, orden y total.
- **Combinación de unidades incompatibles:** no se calcula; se dice el motivo.

## 4. Cobertura por módulo (reservado; según `eval_ACT.json` y `eval_CMP.json`)

| Módulo | Actual: componentes / cálculos | Con `AI_COMPOSITE`: componentes / cálculos |
|---|---|---|
| Ventas (8 preguntas; 7 con cifras, 5 con cálculo) | 1/7 · 1/5 | **6/7 · 4/5** |
| Compras (2) | 0/2 · 0/2 | **2/2 · 2/2** |
| Inventario (3) | 1/3 · 0/3 | **3/3 · 2/3** |
| Caja (4) | 1/4 · 0/4 | **4/4 · 3/4** |
| Contabilidad (2) | 2/2 · 2/2 | 1/2 · 1/2 (regresión CMP-031) |
| Pedidos (1) | 0/1 · 0/1 | 0/1 · 0/1 |
| Cocina (1) | 0/1 · 0/1 | 0/1 · 0/1 |

Las preguntas entre módulos se cuentan en su módulo principal. Las dos del reservado tuvieron los componentes correctos: facturación frente a compras (CMP-035) y caja frente a facturación (CMP-038). Cobros frente a pagos se resolvió en desarrollo (CMP-036).

Las definiciones no se mezclan:

- Cada paso usa su propia definición del ERP: facturación, cobros, ingresos contables, compras, costos o kardex.
- La explicación recibe lo que mide cada paso.

## 5. Resultados antes y después

**Desarrollo (15 preguntas):**

| Configuración | Componentes | Cálculos | Cubiertas | Aclaración |
|---|---|---|---|---|
| Actual | 6/14 | 6/14 | 10/15 | 1/1 |
| `CMP` (primera versión) | 9/14 | 8/14 | 11/15 | 0/1 |
| **`CMP` final** | **11/14** | **12/14** | **13/15** | **1/1** |

Correcciones generales derivadas de desarrollo:

- Razón importe / cantidad.
- Instrucciones del plan para porcentajes entre medidas y comparaciones sin período.
- Significados y etiquetas en español a partir de la pregunta de cada paso.

**Reservado:** ver el resumen.

## 6. Evaluación reservada independiente

**Conjunto `eval/modelo_r_compuestas/`:**

- 36 preguntas nuevas, redactadas desde las reglas y el esquema del ERP, sin usar el benchmark de 350.
- Control de contaminación frente a todos los conjuntos anteriores: se descartaron 6.
- División estratificada por operación con semilla `20261126`: 15 de desarrollo y 21 reservadas.
- Sello `d3d20667…`, verificado antes de ejecutar.
- Las referencias son un SQL de solo lectura por caso con las cifras clave: componentes `c_*` y resultados `r_*`.

**Aviso de proceso:** el núcleo del ejecutor se escribió **antes** de construir el conjunto, cuando se pidió separarlo antes de implementar. Para mitigarlo:

- El conjunto se selló antes de cualquier medición.
- Con desarrollo solo se hicieron ajustes generales.
- El reservado se ejecutó una sola vez.

**Fallos del reservado con `AI_COMPOSITE`:**

| Caso | Fallo |
|---|---|
| CMP-031 | **Regresión (margen bruto):** el paso de ingresos usó la facturación (4 303,80) en lugar de los ingresos operativos contables (3 652,35). Sin el plan, la ruta de métricas lo resolvía bien. Es el riesgo principal: un paso redactado con un concepto distinto. |
| CMP-004 | El paso «cobrado con Yape» no aplicó el filtro (XiYanSQL) y dio el total. |
| CMP-024 | El intérprete no planificó; la ruta libre devolvió el promedio sin redondear. |
| CMP-027 | Cuenta platos de pedidos cancelados (119 frente a 117). Diferencia de definición. |
| CMP-018 | Componentes correctos, pero la diferencia se calculó en el orden inverso. |

## 7. Verificación de resultados (antes de responder)

- **Operaciones ejecutadas:** cada operación referencia pasos existentes; si falta un operando, el resultado es «no calculable» con su motivo y **la respuesta se declara parcial**, con la lista de lo que falta.
- **Períodos:** los resuelve el backend y cada cifra lleva su período.
  - En la comparación, todos los períodos usan el mismo SQL reescrito.
  - En la combinación, si los pasos usan períodos distintos se avisa.
- **Período en curso frente a uno completo:** se detecta y se informa («variación no homogénea»).
- **Unidades:** se comprueban en cada operación.
- **Cálculos:** solo con `Decimal`. El LLM recibe marcadores, no cifras (`render_verified`), así que no puede introducir números nuevos.
- **Duplicación:** si dos pasos ejecutan el mismo SQL se avisa (posible medida repetida). Cada paso conserva el control de fan-out de su ruta.
- **Fallo de un paso:** nunca se inventa su valor.

## 8. Explicación final

- **Contenido:** valores comparados con su período, diferencia absoluta, variación porcentual y, en una nota, la **fórmula** y las **limitaciones** (respuesta parcial, período en curso, una sola instantánea o consultas separadas).
- **Redacción:** si el LLM no usa bien los marcadores, se emplea una redacción determinista con las mismas cifras verificadas.
- **Detalle:** «Ver detalles» lista cada cifra con su etiqueta en español.

## 9. Pruebas de regresión

- **pytest:** 727 passed y 6 skipped.
  - 36 casos de prueba nuevos (20 funciones, algunas parametrizadas) en `tests/test_composite.py`: períodos, cálculo, plan, sanitización, reescritura, `CROSS JOIN`, contrato del intérprete y valor de un paso.
- **Bandera apagada:** el esquema, las instrucciones y la petición a OpenAI quedan idénticos (prueba incluida), igual que el comportamiento.
- **Desarrollo anterior (52):** EX 42 → 42.
- **Compatibilidad con ERP y MCP:** el contrato HTTP no cambió. Las respuestas compuestas usan los campos existentes (`cifras`, `detalle` de tipo `consulta`).

## 10. Latencia y costos

- **Latencia:** una pregunta compuesta tarda 20,1 s en la mediana, frente a 16,8 s antes. Hace de 2 a 4 interpretaciones y una sola explicación. La comparación entre períodos reutiliza el SQL, así que solo genera una vez con XiYanSQL.
- **Llamadas a OpenAI en esta etapa:** unas 325 (219 grabadas en `modelo_r_compuestas/llm_grabado.jsonl` más unas 105 de la regresión), **≈ US$ 0,15–0,20**. El importe exacto está en el panel.
- **Corridas extensas:** ninguna. No se ejecutó el benchmark de 350.

## 11. Archivos

- **Código nuevo** (`ai-service/src/ai_service/composite/`):
  - `__init__.py`
  - `plan.py`
  - `periods.py`
  - `compute.py`
  - `rewrite.py`
  - `executor.py`
- **Código modificado:**
  - `orchestrator/pipeline.py`: paso compuesto sin explicación, `_capture` y llamada al ejecutor.
  - `orchestrator/ports.py`: `Interpretation.compuesta`.
  - `orchestrator/model_calls.py`.
  - `llm/provider.py`: `Entities.compuesta`.
  - `llm/openai_provider.py`: esquema, instrucciones y validación del plan con la bandera.
  - `config/settings.py`: `AI_COMPOSITE`.
  - `assembly.py`: bandera y huella de las instrucciones en el espacio del caché.
- **Evaluación:**
  - `scripts/eval/evaluar_compuestas.py`
  - `scripts/eval/comparar_compuestas.ps1`
  - `comparar_rag_integral.ps1`, configuración `DPKC`
  - `eval/modelo_r_compuestas/`
- **Resultados** en `eval/sql/results/modelo_r_compuestas/`:
  - `desarrollo/`, con las mediciones intermedias conservadas: `CMP_v1`, `CMP_v2_cache_obsoleto` y `fallido_limite_llamadas`.
  - `reservado/`.
  - `instantanea_final/`, con su manifiesto SHA-256.

## 12. Configuración recomendada, reversión y limitaciones

**Recomendada para la próxima evaluación:**

- Estable + `AI_RAG_INTERPRETER=v21_familias` + `AI_INTEGRAL=proyeccion,cuentas` + **`AI_COMPOSITE=1`**.
- **Producción:** sin cambios hasta tu autorización.

**Reversión:**

- Quitar `AI_COMPOSITE` devuelve exactamente la configuración anterior.
- Los archivos nuevos no se cargan sin la bandera.
- Estado previo a la fase 2: `modelo_r_optimizacion_sin_entrenamiento/respaldo_fase2/`.
- Estado final: `instantanea_final/`.

**Limitaciones pendientes:**

1. **Conceptos en los pasos:** el intérprete puede redactar un paso con otra definición, como facturación por ingresos contables (CMP-031). Mejora propuesta: si un paso nombra un indicador del catálogo contable, forzar la ruta de métricas.
2. **Filtros de un paso:** dependen de XiYanSQL (CMP-004, Yape).
3. **Comparaciones agrupadas:** comparar por categoría entre períodos (por ejemplo, por medio de pago) solo usa el total de cada período, y los resultados agrupados se leen en consultas separadas, sin una instantánea común.
4. **Rangos de meses:** «de agosto a noviembre» toma solo los meses nombrados; hay que enumerarlos.
5. **Planificación no garantizada:** el intérprete no siempre planifica (CMP-024, CMP-037); entonces la pregunta sigue como consulta simple.
6. **Caché de reproducción:** las grabaciones anteriores no incluían las instrucciones en la clave. Se corrigió para el plan compuesto con una huella; el resto de instrucciones sigue con `INSTRUCTIONS_VERSION`.
7. **Período en curso:** se informa, pero la variación no se ajusta a días equivalentes.
