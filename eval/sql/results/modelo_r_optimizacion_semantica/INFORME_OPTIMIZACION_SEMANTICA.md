# Optimización semántica de Modelo R (sin entrenamiento)

**Fecha:** 2026-11-26.
**Punto de partida:** versión consolidada (EX 83,14 %, VES 83,80, R-VES 79,35, TS 50,29 % en el benchmark de 350).
**Bandera nueva:** `AI_ROBUST=claves,estados,sin_movimientos,metricas,empates`; reversible y vacía por defecto.

## Resumen

| Conjunto | Configuración base | **`AI_ROBUST`** |
|---|---|---|
| Semántico de desarrollo (13): TS propia | 6/13 (46 %) | **10/13 (77 %)** |
| Semántico de desarrollo (13): EX | 9/13 | **10/13** |
| Semántico de desarrollo (13): filtros | 9/13 | **13/13** |
| **Semántico reservado** (19, una ejecución): TS propia | 11/19 (58 %) | 11/19 (58 %) |
| Semántico reservado: EX | 12/19 | 12/19 |
| Ruta de métricas, desarrollo propio (4): EX | 0/4 | **4/4** |

| Regresión | Antes | `AI_ROBUST` |
|---|---|---|
| 52 de desarrollo de etapas previas (EX) | 43 | **44** (1 mejora, 0 empeoran) |
| Compuestas v2, desarrollo | 9/13 cifras · 3/7 cálculos | Sin cambios |
| Reservado compuesto v1 (consumido) | 16/20 cifras · 14/18 cálculos | Sin cambios |

**Lectura honesta:**

- En desarrollo y en las preguntas con definiciones implícitas (el patrón del benchmark), las reglas cierran buena parte de la brecha entre EX y TS.
- **En el reservado independiente no hubo ganancia**, porque esa brecha casi no existía: con la configuración base, 11 de los 12 casos correctos en EX ya pasaban la TS. Las preguntas nuevas nombran el estado («emitidos», «activos», «no cancelados») y XiYanSQL ya lo aplica.
- Los 7 fallos del reservado son de **exactitud** (columnas, rechazos, forma), no de robustez.
- `AI_ROBUST` **no empeora nada** en ningún conjunto.

## 1. Respaldo de la versión consolidada

Carpeta: `respaldo_consolidado_20261126/`. Tiene 272 archivos y 27 MB, con `MANIFEST.json` (SHA-256) y `REVERSION.md`.

- **Código:** código fuente, pruebas, scripts, conocimiento (corpus v2.1.1 y manifiestos), servidor de inferencia, `pyproject.toml` y el contrato TS.
- **Adaptador QLoRA v1.7:** copia completa (21 MB) con los hashes de origen en WSL. `adapter_model.safetensors` = `5c0c8ad5…`; la copia es idéntica.
- **Evidencias de la corrida consolidada:** configuración efectiva, banderas, comparación, VES, TS, diagnóstico, informe y pytest previo (760 passed).

## 2. Diagnóstico de la brecha entre EX y TS (115 casos)

Script: `diagnostico/diagnosticar_brecha_ex_ts.py`, salida en `brecha_ex_ts.json`. Compara la **estructura** del SQL ejecutado con la del SQL de referencia, solo para obtener **categorías**. Ninguna regla se derivó de él.

| Categoría (un caso puede tener varias) | Casos | Como única causa |
|---|---|---|
| **GROUP BY por un nombre no único** (sin la clave de la entidad) | 49 | 25 |
| Filtro de estado o valor ausente | 39 | 10 |
| Filtro añadido | 21 | 6 |
| Valores en estados no cubiertos (sin diferencia estructural detectable) | 20 | 20 |
| Orden, límite o empates | 15 | 3 |
| DISTINCT o cardinalidad | 9 | — |
| Columna temporal distinta (por ejemplo, apertura frente a cierre de sesión) | 8 | 1 |
| Agregación distinta | 7 | — |
| GROUP BY o HAVING | 6 | 5 |
| NULL en una expresión agregada | 1 | — |

- **Filtros ausentes más frecuentes:** `status = 'Issued'` (19), `status = 'Closed'` (10), `active = TRUE` (10), `order_type = 'Mesa'` (10) y `sellable = TRUE` (5).
- **Añadidos:** `status <> 'Cancelled'` (11) y `type = 'RawMaterial'` (9).
- **Distribución:** ruta libre 91 y familia 24.

**Corrección a lo que dije antes en la conversación:** la reparación semántica (`strip_noop_filters`) **no** elimina `status = 'Issued'`; solo quita los `IN` que enumeran todos los valores de una lista cerrada. El filtro falta porque XiYanSQL no lo añade.

## 3. Optimizaciones implementadas (`sqlgen/robust.py`, ruta de métricas)

Todas son reglas generales del esquema y de las reglas verificadas del ERP (`business_rules_v2.json`). El SQL resultante vuelve a pasar **siempre** por el SQL Validator, que no se relajó: se rechazó `LENGTH` y se usó una alternativa permitida.

| Opción | Regla | Ruta |
|---|---|---|
| `claves` | `GROUP BY` por una columna descriptiva de una tabla dimensión unida por `dim.id` → se añade `dim.id`, sin cambiar la salida. Identifica la entidad de forma inequívoca. | Libre y familia |
| `estados` | Facturación = comprobantes emitidos (`status = 'Issued'`); compras = activas; gastos sin comprobante = no anulados; importes de pedidos = sin los cancelados. Solo si la consulta no filtra ya esa columna y la pregunta no trata de otro estado. Con `LEFT JOIN`, la condición va en el `ON`. Estos filtros quedan exentos del control de filtros no pedidos. | Libre y familia |
| `sin_movimientos` | Si la pregunta pide incluir las entidades sin registros, el SQL debe tener un JOIN externo o `NOT EXISTS`; si no, reintento guiado (`MISSING_OUTER_JOIN`). | Libre |
| `empates` | Solo si la pregunta pide los empatados de forma explícita: `ORDER BY … LIMIT 1` → todos los que alcanzan el máximo (CTE no recursivo, aceptado por el validador). | Libre |
| `metricas` | Saldo de un elemento o cuenta sin desglose: una cifra con la **convención del ERP** (naturaleza de la cuenta, sin cambiar el signo para coincidir con el benchmark), verificada contra el cálculo en Python. Sin movimientos, el saldo es **0** y se dice «sin movimientos», no «sin datos». | Métricas |

### Ruta de métricas: distinciones documentadas

| Situación | Antes | `metricas` |
|---|---|---|
| Cifra correcta con estructura incorrecta (movimientos por cuenta frente a una cifra) | Fallo de forma | Una cifra, verificada |
| Convención contable distinta (elementos acreedores 4, 5, 7) | Signo del ERP | Se mantiene el signo del ERP y se documenta (en el benchmark seguirá contando como diferencia) |
| Saldo cero frente a ausencia de movimientos | «Sin datos» | 0, con la nota «sin movimientos» |
| Columnas de más o de menos | Columnas de la cuenta | Una columna `saldo` |

## 4. Evaluación bajo distintos estados de datos

- **Conjunto independiente** `eval/modelo_r_semantica/`, construido y sellado **antes** de implementar:
  - 32 preguntas nuevas: 6 descartadas (3 por contaminación con el benchmark y 3 sin datos); 13 de desarrollo y 19 reservadas.
  - Sellos `610ebc3a…` y `e8df2c67…`.
- **Referencias:** escritas desde las reglas del ERP, con semántica robusta.
- **TS propia** con `ts_erp.py build` y esas referencias (no las del benchmark):
  - bases sintéticas generadas desde el esquema, con NULL, duplicados, tablas vacías, fechas en el borde y otros estados;
  - suites congeladas **antes** de evaluar: desarrollo `ad94069c…` y reservado `973c9ff6…`;
  - la suite del reservado no se inspeccionó.

## 5. Resultados independientes (reservado semántico, una sola ejecución por configuración)

| Configuración | EX | TS propia | Rechazos |
|---|---|---|---|
| Base consolidada | 12/19 | 11/19 | 2 |
| `AI_ROBUST` | 12/19 | 11/19 | 2 |
| `AI_ROBUST` + candidatos (prototipo) | 12/19 | 11/19 | 2 |

**Fallos (diagnóstico posterior, sin ajustar nada):**

| Caso | Causa |
|---|---|
| SEM-002 | Devuelve `product_id` sin el nombre del plato |
| SEM-006 | Columnas de más (`id`, `type`) en una familia |
| SEM-008 y SEM-026 | Rechazados (no resoluble) |
| SEM-031 y SEM-032 | Empates con forma distinta |
| SEM-037 | Cuenta 701 por la ruta de saldo, con debe y haber por separado |
| SEM-019 | Brecha EX–TS: `LEFT JOIN` correcto, pero difiere en otro estado |

**Ablación en desarrollo (TS propia):**

| Configuración | TS propia |
|---|---|
| Base | 6/13 |
| Solo `claves` | 7/13 |
| Solo `estados` | 10/13 |
| Todas | 10/13 |

## 6. Prototipo de varios candidatos SQL (evaluado y **retirado**)

- **Diseño:** activación solo cuando la ruta libre sigue fallando **después** de la reparación guiada. Hasta 2 candidatos más del mismo XiYanSQL v1.7, con variantes del prompt, porque el servidor de inferencia es determinista y no se modificó. Selección por validador, permisos y coherencia con el plan; nunca con referencias.
- **Resultado:** **0 activaciones** en desarrollo semántico, reservado semántico y las 52 de desarrollo. Los rechazos restantes ocurren antes del punto de activación o ya los resuelve el reintento guiado.
- **Decisión:** sin evidencia de beneficio, **el código y su bandera se retiraron**. Quedan las mediciones (`SEMC`, `DPKC2RC`).
- **Recomendación:** si se retoma, debería actuar también ante «no resoluble» del intérprete y ante resultados vacíos sospechosos, y medirse en un conjunto con más fallos de generación.

## 7. Incidente: datos nuevos en Neon durante la etapa

- Entre las **21:50:41 y las 21:52:18 UTC** alguien registró operaciones reales en el ERP: 3 compras, 1 cobro, 1 pedido y 12 asientos. Las conexiones de Modelo R son de solo lectura.
- **Afectó solo a `DPKC2RC`** (52 de desarrollo con candidatos, terminada a las 21:55). Su EX de 27/52 refleja totales de noviembre más altos que las referencias guardadas; no es una regresión. Columnas, tablas y filtros no cambiaron, y el prototipo no se activó.
- **No afectó:** el reservado semántico con candidatos terminó a las 21:50:40, y las demás corridas fueron anteriores.
- **La TS no se ve afectada** en ningún caso, porque usa la réplica congelada.
- **Consecuencia para el futuro:** las referencias guardadas de los conjuntos anteriores (52, compuestas, semántico) ya no coinciden con los datos actuales de noviembre. Para medir EX con ellos hay que recalcularlas. La TS y el Gold del benchmark, que se ejecuta después de cada corrida, siguen siendo válidos.

## 8. Pruebas de regresión

- **pytest:** 782 passed y 6 skipped (antes 760). Las 22 pruebas nuevas de `tests/test_robust.py` incluyen el validador real para cada SQL reescrito.
- **Bandera:** sin `AI_ROBUST` el comportamiento es idéntico al de la versión consolidada.

## 9. Latencia y costos

- **Latencia:** las reglas son reescrituras deterministas de sqlglot (milisegundos). `sin_movimientos` puede añadir un reintento (+4–6 s) solo cuando falta el JOIN externo. `metricas` añade una consulta de verificación de una fila (~1 s).
- **Costo:** unas 100 llamadas a OpenAI en esta etapa, ≈ US$ 0,05–0,07. `AI_ROBUST` no cambia la entrada del intérprete, así que las configuraciones compartieron las interpretaciones grabadas. Las suites TS se ejecutan en local.

## 10. Configuración recomendada

```
AI_METRICS_CATALOG=1  AI_PERIOD_YEAR=1  AI_SEMANTIC_REPAIR=1  AI_EXPLAIN_CONTEXT=1
AI_RAG_INTERPRETER=v21_familias  AI_INTEGRAL=proyeccion,cuentas  AI_COMPOSITE=2  AI_PERIOD_RANGES=1
AI_ROBUST=claves,estados,sin_movimientos,metricas,empates
```

**Motivo:** mejora la TS en desarrollo (de 6 a 10 de 13) y la ruta de métricas (de 0 a 4 de 4), no empeora ningún conjunto y no cambia el costo. Su efecto en el reservado independiente fue **nulo**: no hay evidencia de que suba la TS en preguntas nuevas bien especificadas.

**No está activada en producción.**

### Antes de repetir los 350 (requiere tu autorización)

- **Costo estimado:** ≈ 700 llamadas, US$ 0,45–0,55, unos 80 minutos.
- **Expectativa:** la TS del benchmark debería subir en las categorías «clave de entidad» y «estado del ERP», que tienen definiciones implícitas. Será una evaluación **de regresión, no independiente**, porque estas categorías salieron del diagnóstico del propio benchmark.
- **Datos:** Neon cambió hoy. El Gold se recalcula al ejecutar, así que la comparación con la corrida consolidada mezclará el efecto del código con el de los datos nuevos. Conviene comparar caso por caso y repetir también la línea base si se quiere aislar el efecto.

## 11. Limitaciones pendientes

1. **Exactitud en preguntas nuevas** (7 de 19 en el reservado): columnas (nombre faltante o columnas de más), preguntas que terminan en no resoluble y forma de la ruta de saldo para cuentas de 3 o más dígitos.
2. **Empates:** solo se reescriben ante una petición explícita y con `LIMIT 1`.
3. **Definiciones ambiguas:** columna temporal de la sesión de caja, «abiertas» como estado o como período, e insumos frente a todos los productos. No se resuelven sin una decisión de negocio.
4. **Brecha EX–TS del benchmark:** gran parte es de definición implícita. Con 1 caso de brecha en el reservado, su efecto en preguntas nuevas no se pudo demostrar.
5. **Varios candidatos:** sin activaciones; queda como línea futura con otro disparador.
6. **Meta de TS 73 %:** no se alcanza ni se persigue mediante ajuste al benchmark.

## 12. Reversión

- **Banderas:** quitar `AI_ROBUST` vuelve a la versión consolidada.
- **Código:** restaurar desde `respaldo_consolidado_20261126/` (instrucciones en `REVERSION.md`). El estado final de esta etapa está en `instantanea_final/`, con su manifiesto.

---

No se entrenó ningún modelo ni se tocaron los pesos de QLoRA v1.7 o el modelo base. No se modificaron datos del ERP, permisos, validadores, Zilliz, las SQL Gold ni los criterios. No hubo commits, push ni despliegues, y no se activó nada en producción.
