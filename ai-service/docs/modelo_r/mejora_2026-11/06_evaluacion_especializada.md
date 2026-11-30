# 6. Evaluación especializada de consultas complejas

## Conjunto

**Ubicación:** `eval/modelo_r_especializado/`. Lo genera `construir_conjunto.py`.

**Composición:** 110 preguntas redactadas a partir del inventario de reglas.

| Módulo | Preguntas |
|---|---|
| Contabilidad | 40 |
| Ventas | 15 |
| Compras | 15 |
| Inventario | 15 |
| Caja | 12 |
| Pedidos | 13 |

Incluye preguntas ambiguas («¿Cuánto ganamos?», «flujo de caja»), no resolubles («liquidez», «rotación», «asientos anulados», «letras de cambio»), una de escritura y una sin datos (cuenta 75).

**Referencias:**

- Cada referencia es un SQL propio de solo lectura que sigue las fórmulas del ERP; los valores se guardaron el 2026-11-25.
- El SQL de referencia **nunca** llega al pipeline: la entrada del lote solo contiene id, módulo y pregunta.

**Control de contaminación** (`control_contaminacion.txt`):

- Se compararon las 110 preguntas con las 350 del benchmark congelado.
- ESP-080 era casi idéntica a una del benchmark (similitud de secuencia 0,92) y se **excluyó**.
- Ninguna otra supera 0,9 de similitud ni 0,8 de Jaccard.

**Partición** estratificada por módulo, con semilla 20261125:

- **Desarrollo:** 59 preguntas, usadas para corregir errores.
- **Reservado:** 50 preguntas, selladas con SHA-256 en `SELLO_RESERVADO.sha256`. Se verificó el sello antes de usarlas y se ejecutaron **una sola vez** por configuración (A y D), sin ajustar nada después.

## Métricas

Las calcula `scripts/eval/evaluar_especializado.py`:

- **Exactitud de la cifra:** los valores de referencia aparecen entre las cifras verificadas de la respuesta, con tolerancia 0,01 (0,05 en %). Mide a la vez el SQL y el resultado financiero.
- **Exactitud del cálculo:** el mismo criterio, solo en casos con cálculo derivado (comparaciones, variaciones, márgenes, porcentajes, promedios).
- **Cobertura:** proporción de preguntas respondibles que recibieron respuesta.
- **Rechazos:** se distinguen los justificados de los causados por error.
- **Fidelidad:** el texto del explicador no contiene importes ajenos a las cifras verificadas.
- **Latencia:** del cliente, p50 y p95.

## Resultados

**Configuraciones:**

| Config. | Banderas activas |
|---|---|
| A | base, todas apagadas |
| B | +`AI_METRICS_CATALOG` +`AI_PERIOD_YEAR` |
| C | B +`AI_SEMANTIC_REPAIR` |
| D | C +`AI_EXPLAIN_CONTEXT` (versión final) |

### Desarrollo (59)

| Config. | Exactitud de cifra | Cálculo | Cobertura | Rechazos por error | Contabilidad | Fidelidad | p50 / p95 (ms) |
|---|---|---|---|---|---|---|---|
| A | 29/52 (55,8 %) | 1/8 | 82,7 % | 9 | 5/18 | 100 % | 9 818 / 15 676 |
| B | 45/52 (86,5 %) | 5/8 | 94,2 % | 3 | 17/18 | 98,1 % | 9 085 / 13 971 |
| C | 45/52 (86,5 %) | 6/8 | 96,2 % | 2 | 17/18 | 100 % | 8 872 / 13 045 |
| D | 44/52 (84,6 %) | 5/8 | 94,2 % | 3 | 16/18 | 100 % | 8 626 / 14 505 |

Después de la ablación, la fase de desarrollo corrigió estos patrones, verificados con un lote de 12 casos (`dev_lote_correcciones/`):

- «¿Cuánto ganamos?» y «¿Pérdida o ganancia?» pasan a utilidad neta.
- Los indicadores fuera del catálogo se rechazan con explicación.
- Se reconoce «de 2026» sin mes.
- Los códigos de la pregunta ya no llegan al explicador. En D, el código «40111» provocaba `UNVERIFIED_QUANTITY`.
- Se calcula la participación porcentual del grupo pedido.
- La explicación tiene respaldo determinista en todas las rutas.

### Reservado (50), versión congelada

| Config. | Exactitud de cifra | Cálculo | Cobertura | Rechazos por error | Rechazos justificados | Contabilidad | Fidelidad | p50 / p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| A | 25/48 (52,1 %) | 4/13 (30,8 %) | 81,2 % | 9 | 1/2 | 3/16 | 100 % | 9 967 / 14 123 |
| **D** | **40/48 (83,3 %)** | **10/13 (76,9 %)** | **91,7 %** | **4** | **2/2** | **15/16** | 100 % | **8 185 / 12 848** |

Por módulo, de A a D:

| Módulo | A | D |
|---|---|---|
| Contabilidad | 3/16 | 15/16 |
| Ventas | 3/7 | 5/7 |
| Inventario | 6/7 | 7/7 |
| Compras | 5/7 | 5/7 |
| Caja | 5/5 | 5/5 |
| Pedidos | 3/6 | 3/6 |

### Significancia (McNemar exacto, por caso)

Se cuentan como aciertos las respuestas correctas y los rechazos o aclaraciones justificados.

| Comparación | Aciertos | Mejoran | Empeoran | p |
|---|---|---|---|---|
| Desarrollo A → B | 33 → 49 | 18 | 2 | 4,0·10⁻⁴ |
| Desarrollo B → C | 49 → 49 | 3 | 3 | 1,0 |
| Desarrollo C → D | 49 → 49 | 2 | 2 | 1,0 |
| **Reservado A → D** | **26 → 42** | **16** | **0** | **3,1·10⁻⁵** |

**Lectura honesta:**

- Casi toda la mejora en exactitud viene del **catálogo de métricas** con cálculo determinista.
- La validación semántica (C) y el contexto de la explicación (D) no cambian la exactitud de forma significativa en este conjunto. Su aporte esperado es de robustez:
  - fan-out y NULL frente a 0, que mide TS en el benchmark;
  - no descartar respuestas correctas por la redacción;
  - responder la pregunta formulada.
- Las variaciones de ±2 o 3 casos entre B, C y D se deben sobre todo a la variabilidad del intérprete y de XiYanSQL en la ruta libre.
- La latencia baja porque las preguntas contables ya no llaman a XiYanSQL.

## Errores residuales (reservado, D)

Estos casos se documentan sin ajustar nada, porque el reservado no se usa para corregir.

| Caso | Qué pasó | Causa |
|---|---|---|
| ESP-037 | Pide el costo de ventas como % de los ingresos; devuelve solo el costo. | La métrica compuesta «costo ÷ ingresos» no está en el catálogo. Respuesta **parcial**. |
| ESP-050 | `SQLEXEC_RESULT_TOO_LARGE` | XiYanSQL listó facturas en lugar de agregar. |
| ESP-055 y ESP-107 | `sin_datos` | Referencia = 0; sin movimientos ese día. Es discutible si cuenta como error. |
| ESP-060 | «¿Cuánto debemos a proveedores?» pide período. | La palabra «proveedores» del catálogo activa la ruta de saldo de la cuenta 421, cuando la deuda vigente no requiere período. |
| ESP-067 | Comparación de octubre y noviembre. | La familia entrenada agrupa por tipo de comprobante, no por mes. |
| ESP-104 | Mesa y Llevar. | El total de Mesa no coincide: el SQL no excluye los pedidos `Cancelled`. |
| ESP-105 | Respuesta 0. | XiYanSQL inventó el estado `'pending_preparation'` (el real es `Pending`). `dish_status` no figura como lista cerrada en el catálogo de módulos, así que `UNKNOWN_STATUS_VALUE` no lo detectó. |

Los errores restantes son sobre todo de **generación SQL libre**, de **familias entrenadas que no cubren la forma pedida** o de **metadatos del catálogo** (lista de valores de `dish_status`). No dependen del conocimiento contable.

Ver el análisis de reentrenamiento en `08_reentrenamiento.md`.
