# Consolidación de las consultas compuestas (v2)

**Fecha:** 2026-11-26.

**Banderas nuevas** (reversibles y desactivadas por defecto):

- `AI_COMPOSITE=2`: implementación v2. `AI_COMPOSITE=1` sigue siendo la v1, sin cambios, para poder compararlas.
- `AI_PERIOD_RANGES=1`: intervalos continuos de período, también en las consultas simples.

**Sin cambios:**

- No se entrenó nada; XiYanSQL v1.7 y el modelo base siguen igual.
- El SQL Validator no se relajó.
- No se tocó el ERP; PostgreSQL y Zilliz se usaron solo en lectura.
- No hubo commits, push ni despliegues, y no se activó nada en producción.
- No se ejecutaron los 350 casos.

## Resumen

**Reservado v2:** 17 preguntas, sellado `e2eb4a52…`, ejecutado **una sola vez** y en vivo con las tres configuraciones.

| Indicador | Sin compuestas (ACT) | `AI_COMPOSITE=1` (CMP) | **`AI_COMPOSITE=2` (CMP2)** |
|---|---|---|---|
| Preguntas con todas sus cifras correctas | 6/16 | 7/16 | **12/16** |
| Cifras correctas (total) | 27/43 | 18/43 | **37/43** |
| Cálculos correctos | 1/8 | 4/8 | **5/8** |
| Cobertura (respondidas) | 14/17 | 15/17 | **16/17** |
| Entidad sin registros declarada (no como cero) | 0/3 | 0/3 | **2/3** |
| Pregunta simple por la ruta rápida | 1/1 | 1/1 | 1/1 |
| Aclaración ante una pregunta ambigua | 0/1 | 0/1 | 0/1 |
| Fidelidad de la explicación | 13/13 | 14/14 | 15/15 |
| Latencia p50 / p95 | 13,8 / 24,1 s | 16,6 / 22,3 s | **15,1 / 22,3 s** |
| Llamadas a OpenAI (interpretaciones + explicaciones) | 17 + 13 | 32 + 14 | 31 + 13 |

**Regresión.** Los conjuntos anteriores se usaron solo como evidencia y como pruebas de regresión. Las cifras de esta tabla corresponden a la versión final, tras las correcciones de §2.8.

| Conjunto | Referencia | Resultado |
|---|---|---|
| Reservado compuesto v1 (21, ya consumido) | CMP: cifras 16/20, cálculos 12/18 | **CMP2 final: cifras 16/20, cálculos 14/18** |
| Desarrollo de etapas anteriores (52, EX) | DPK 42 · DPKC (v1) 42 | **DPKC2 43** |

En el reservado compuesto v1, **el margen bruto (CMP-031), la regresión contable prioritaria, queda corregido**: da −54,52 %, con ingresos operativos de 3 652,35 y costo de ventas de 5 643,79.

## 1. Proceso de evaluación (decisiones previas)

1. **Construcción y sellado antes de implementar.** El conjunto `eval/modelo_r_compuestas_v2/` se construyó y selló **antes** de escribir código de v2:
   - 37 preguntas redactadas, de las que se descartaron 6 por contaminación; quedan 31.
   - Desarrollo: 14, sello `121dc2a4…`. Reservado: 17, sello `e2eb4a52…`.
   - Cubre identidad contable, filtros, agrupadas, rangos, cruces entre módulos, una pregunta simple y aclaraciones.
2. **Criterios congelados.** Antes de medir se congelaron los criterios del evaluador (`evaluar_compuestas.py`, sha `41991b1f…`, comprobado antes del reservado).
3. **Línea base.** `ACT` y `CMP` se midieron en desarrollo con el código anterior.
4. **Correcciones solo con desarrollo o regresión.** Las correcciones posteriores al reservado (§2.8) se validaron únicamente en desarrollo y en los conjuntos de regresión. El **resultado oficial del reservado v2 es la medición única** de la tabla del resumen.
5. **Incidente.** Un parámetro mal escrito (`-Conjunto`, todavía inexistente) hizo que el script corriera sobre el conjunto v1 de desarrollo.
   - No repitió casos: los archivos de resultados y trazas conservan su hora original.
   - Solo regeneró `eval_ACT.json` y `eval_CMP.json`, con cifras idénticas, y `configuracion_ejecucion.json`, que ahora tiene marcas de las 13:02.
   - El script ahora declara `[CmdletBinding()]` y rechaza los parámetros desconocidos.

**Convención fijada.** En CV2-002 la referencia calcula la variación con base negativa sin valor absoluto (552,20 %) y Modelo R usa (b − a) / |a| (−552,20 %). El criterio no se cambió después de observar los resultados, así que ese cálculo cuenta como fallo en las tres configuraciones.

## 2. Qué cambió en v2 (`composite/executor_v2.py`)

### 2.1 Identidad contable (regresión del margen bruto)

- Si la pregunta pide solo indicadores del catálogo contable (margen, utilidad, ingresos operativos, costo de ventas) y el plan es una combinación, **no se descompone**. Va a la ruta de métricas, con sus definiciones verificadas.
- Si combina un indicador contable con otra medida, se compara el concepto de cada paso con el de la pregunta:
  - Un paso que introduce otra medida (facturación, cobros…) mientras falta el indicador contable pedido **se reescribe** con la plantilla del indicador, en el mismo período.
  - El cambio se informa en la respuesta.
- Las instrucciones v2 del intérprete distinguen ingresos operativos, facturación y cobros. El texto de v1 no cambió, así que su huella de caché se conserva.

### 2.2 Filtros por paso

- **Qué se detecta.** Los valores pedidos en cada paso:
  - medio de pago, tipo de comprobante y tipo de pedido (con `ErpModules.mentioned_values`);
  - estados (cerrado, cancelado);
  - categorías y tipos de compra sin comprobante;
  - códigos de cuenta.
- **Antes de generar.** En la ruta libre se añaden a la solicitud, solo si la consulta lee la tabla de ese valor. Así actúa el mecanismo existente: `filter_problem` y un reintento con el valor exacto.
- **Después de ejecutar.** Si el SQL lee esa tabla y no conserva el valor, **la cifra no se presenta**: el paso queda sin valor y la respuesta se declara parcial.
- **Familias con foco** («cobrado en Efectivo»): se toma la cifra del grupo, no el total del período. Este era el error de CV2-006 en v1.

### 2.3 Comparaciones por dimensión

- Si el paso devuelve filas agrupadas, incluso envueltas por la proyección de familia, los períodos se emparejan por las **claves** del `GROUP BY` y nunca por la posición.
- Con dos períodos se usa **una sola sentencia** `FULL OUTER JOIN`, con la misma instantánea de PostgreSQL.
- Si el validador la rechaza (límite de 4 `JOIN`; no admite `IS NOT DISTINCT FROM` ni `UNION`), se ejecuta un período por sentencia y se empareja por clave en Python.
- Una entidad que solo existe en un período se declara «sin registros», no como cero.
- Una clave repetida cancela el emparejamiento, para no duplicar importes.
- Se detallan como máximo 5 entidades; los totales usan todas.

### 2.4 Rangos temporales (`orchestrator/periods.py`, `AI_PERIOD_RANGES`)

- **Expresiones que se resuelven como un intervalo continuo** (zona Lima, fecha de referencia del proxy):
  - de agosto a noviembre;
  - entre enero y junio;
  - últimos N meses (del día 1 del mes inicial a hoy);
  - trimestre anterior, trimestre actual y n-ésimo trimestre;
  - semestres;
  - desde principios de año.
- **Comparación, no intervalo:** «compara … entre octubre y noviembre» o «¿cuánto aumentó de octubre a noviembre?», cuando hay una palabra de comparación.
- **Desglose mensual:** «mes a mes», «evolución» o «por mes» generan todos los meses intermedios, hasta 12.
- **Rutas de familia y de métricas:** dejan de tratar un intervalo como dos meses comparados (`compared_months`).

### 2.5 Detección sin forzar la ruta compuesta

- Una comparación entre dos o más períodos explícitos, con una palabra de comparación y **sin plan** del intérprete, se resuelve **reutilizando la misma interpretación** con el período impuesto en cada ruta (`run.period_override`). No hace falta otra llamada a OpenAI.
- Las preguntas simples siguen su ruta: la pregunta simple del reservado usó la ruta rápida, y en la regresión de 52 casos el plan compuesto solo se activó en las 3 preguntas compuestas.

### 2.6 Latencia

- **Paralelismo:** los pasos de una combinación corren en paralelo, con un máximo de 2. XiYanSQL usa una sola GPU con cola de 10 s, y más generaciones simultáneas la desbordaban. Cada hilo tiene su traza, y las etapas se unen en la traza de la solicitud.
- **Reintento:** un paso con fallo transitorio se reintenta una vez en serie.
- **Sin repeticiones:** los pasos repetidos se ejecutan una vez.
- **Reutilización:** se reaprovechan el SQL validado (reescritura de fechas) y la interpretación (§2.5).
- **Resultado:** la mediana bajó de 16,6 s (v1) a 15,1 s en el reservado v2. Sigue por encima de los 13,8 s sin compuestas.

### 2.7 Presupuesto global de la solicitud compuesta

- **Límites** (además de los límites por subpetición del BudgetGuard, que no se relajaron):
  - 60 s;
  - 6 interpretaciones (incluida la original);
  - 6 generaciones SQL;
  - 10 consultas a PostgreSQL;
  - 40 000 tokens, sumados del registro de uso del guardián para la solicitud y sus subpeticiones.
- **Al alcanzar un límite:** los pasos restantes no se ejecutan y la respuesta se declara parcial.
- **Seguridad:** todo SQL reescrito o combinado vuelve a pasar por el SQL Validator y por los permisos por módulo.

### 2.8 Verificación y correcciones de regresión

- **Verificación de la respuesta:**
  - Las operaciones que pide la pregunta (porcentaje, diferencia, promedio) deben aparecer calculadas; si no, la respuesta es parcial.
  - Toda respuesta parcial se declara **al inicio**.
  - Los significados que van al explicador se sanean: sin dígitos y hasta 90 caracteres. Este era el error de CV2-005 en v1.
  - Una explicación inválida pasa a la redacción determinista.
- **Corrección 1, regresión v1 (CMP-028/029):** un filtro solo se exige si la consulta lee la tabla de ese valor. «Ventas en efectivo de las sesiones de caja» usa `cash_session.sales_cash`.
- **Corrección 2, regresión v1 (CMP-033) y reservado v2 (CV2-016):** «de X a Y» con una palabra de comparación compara los dos meses.
- **Corrección 3, reservado v2 (CV2-013):** en un resultado de saldo sin cifra principal se toma la cifra que nombra la pregunta (haber, debe, saldo).
- **Corrección 4, verificación de homogeneidad:** si los períodos se midieron con SQL distinto, más allá de las fechas, se declara. CMP-028 mostró octubre con `closed_at` y noviembre con `opened_at`; con la corrección los dos períodos usan la misma consulta reescrita en una sola sentencia.

## 3. Resultados por categoría y módulo (reservado v2: preguntas con todas sus cifras correctas)

| Categoría | ACT | CMP | CMP2 |
|---|---|---|---|
| Identidad contable (2) | 1 | 2 | **2** |
| Filtros (4) | 0 | 2 | 2 |
| Agrupadas (4) | 3 | 1 | **3** |
| Rangos (4) | 1 | 0 | **3** |
| Entre módulos (1) | 0 | 1 | 1 |
| Simple (1) | 1 | 1 | 1 |

| Módulo | ACT | CMP | CMP2 |
|---|---|---|---|
| Ventas (5) | 3 | 1 | **4** |
| Pedidos (4) | 2 | 1 | **3** |
| Contabilidad (3) | 1 | 2 | 2 |
| Compras (2) | 0 | 1 | 1 |
| Caja (1) | 0 | 1 | 1 |
| Inventario (1) | 0 | 1 | 1 |

**Fallos de CMP2 en el reservado v2:**

| Caso | Causa |
|---|---|
| CV2-010 | El intérprete no planificó el porcentaje de servicios para eventos. |
| CV2-013 | Haber de la cuenta 701; corregido después (§2.8), pero no cuenta en el reservado. |
| CV2-016 | «Cambió … de octubre a noviembre» se leyó como rango; corregido después, tampoco cuenta. |
| CV2-025 | 104 frente a 106 pedidos: definición de los cancelados. |
| CV2-036 | «Compara los cobros por medio de pago» sin período se respondió con todo el historial en lugar de pedir aclaración. Es ambiguo y no se forzó. |

## 4. Regresión y compatibilidad

- **pytest:** 760 passed y 6 skipped. Incluye 33 casos nuevos en `tests/test_composite_v2.py`: rangos, comparación frente a intervalo, identidad contable, filtros, foco, agrupadas con el validador real, proyección envuelta, operaciones, significados, homogeneidad y saldo.
- **Banderas apagadas:** con `AI_COMPOSITE=0` y sin `AI_PERIOD_RANGES` el comportamiento es el anterior. La v1 se conserva intacta (`executor.py`).
- **Conjunto de 52:** EX 43 con DPKC2B; mejoran RAG-004, RAG-017 y RAG-032 y empeoran RAG-045 y SE-050, por variación del intérprete en la ruta libre.
- **Contrato HTTP, ERP y MCP:** sin cambios.

## 5. Costos

Unas 390 llamadas a OpenAI en esta etapa, **≈ US$ 0,20–0,25**, según las grabaciones nuevas de los tres archivos de reproducción. El importe exacto está en el panel de OpenAI.

## 6. Archivos

- **Nuevos:**
  - `composite/executor_v2.py`
  - `tests/test_composite_v2.py`
  - `eval/modelo_r_compuestas_v2/`, con el constructor, los sellos y el hash del evaluador.
- **Modificados:**
  - `composite/periods.py`: períodos v2.
  - `composite/rewrite.py`: agrupadas y proyección envuelta.
  - `composite/plan.py`: instrucciones v2, sin cambiar las de v1.
  - `orchestrator/periods.py`: rangos con bandera y `compared_months`.
  - `orchestrator/pipeline.py`: `_route`, período impuesto, filtros obligatorios y despacho por nivel.
  - `llm/openai_provider.py`: nivel de las instrucciones.
  - `config/settings.py`: `AI_COMPOSITE` 0/1/2 y `AI_PERIOD_RANGES`.
  - `assembly.py`: banderas y huella por nivel.
  - `scripts/eval/evaluar_compuestas.py`: ausencias y ruta rápida; congelado antes de medir.
  - `scripts/eval/comparar_compuestas.ps1` y `comparar_rag_integral.ps1`.
- **Evidencias** en `eval/sql/results/modelo_r_compuestas_v2/`:
  - `desarrollo/` (ACT, CMP, CMP2_v1, CMP2, CMP2B, CMP2C);
  - `reservado/` (ACT, CMP, CMP2);
  - regresiones en `modelo_r_compuestas/reservado/` (CMP2, CMP2B, CMP2C) y `rag_actualizacion/comparacion_desarrollo/` (DPKC2, DPKC2B);
  - `instantanea_final/`, con su manifiesto.

## 7. Configuración consolidada recomendada para la evaluación final

```
AI_METRICS_CATALOG=1  AI_PERIOD_YEAR=1  AI_SEMANTIC_REPAIR=1  AI_EXPLAIN_CONTEXT=1
AI_RAG_INTERPRETER=v21_familias        # estrategia D, corpus v2.1.1
AI_INTEGRAL=proyeccion,cuentas         # proyección de columnas y referencias PCGE
AI_COMPOSITE=2  AI_PERIOD_RANGES=1     # consultas compuestas v2 y rangos continuos
# AI_RAG_CORPUS=v1 y perfil de inferencia estable (sin XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS)
```

- No está activada en producción.
- Antes de la evaluación final de 350 casos, que requiere tu autorización, conviene saber que esta configuración cambia las instrucciones del intérprete. Todas las interpretaciones serán nuevas: unas 800 llamadas, ≈ US$ 0,5–0,6.

## 8. Reversión

- **Banderas:**
  - `AI_COMPOSITE=1` vuelve a la v1.
  - `AI_COMPOSITE=0` y quitar `AI_PERIOD_RANGES` vuelven a la configuración previa a las consultas compuestas.
- **Código:**
  - estado previo a esta etapa: `modelo_r_compuestas/instantanea_final/`;
  - estado previo a la fase 2: `modelo_r_optimizacion_sin_entrenamiento/respaldo_fase2/`.

## 9. Limitaciones pendientes

1. **Detección de combinaciones:** el intérprete no siempre planifica un porcentaje entre dos medidas (CV2-008, CV2-010). Sin períodos no hay detección determinista posible.
2. **Filtros por nombre de proveedor o producto:** dependen del filtro que extrae el intérprete. Solo se verifican de forma determinista los valores de enums, los medios de pago, los tipos y las cuentas.
3. **Comparaciones agrupadas de 3 o más períodos con `JOIN` internos:** superan el límite de 4 `JOIN` del validador, que no se relajó. Se ejecutan por separado y se emparejan por clave, sin una instantánea común.
4. **Definiciones ambiguas:** fecha de la sesión de caja (apertura o cierre) y pedidos cancelados dentro del total. Modelo R conserva la misma definición entre períodos, pero puede elegir otra distinta de la referencia.
5. **Comparación sin período:** «Compara X por categoría» sin período se responde con todo el historial en lugar de pedir aclaración.
6. **Latencia:** sigue 1,3 s por encima de la configuración sin compuestas en la mediana. La causa principal son las interpretaciones de los pasos.
7. **Correcciones posteriores al reservado (§2.8):** se validaron en desarrollo y en regresión, pero **no** en un reservado independiente.
