# Modelo R: evolución por ingeniería del sistema y evaluación consolidada de 350 casos

**Fecha:** 2026-11-26.
**Evidencias:** `eval/sql/results/modelo_r_350_consolidado/` (carpeta nueva; no se sobrescribió ninguna evidencia anterior).

**Modelo entrenado intacto:**

- XiYanSQL-QwenCoder-7B-2504 + QLoRA v1.7 (`xiyansql_v17_json_v10_balanced_full`): mismos pesos en todas las corridas.
- **Ninguna mejora de este informe se atribuye al entrenamiento.**

## 1. Resultado principal

| Corrida (benchmark congelado de 350, mismos criterios) | EX | VES | R-VES | TS |
|---|---|---|---|---|
| 16-11, v1.7 inicial | 45,71 % | — | — | — |
| 17-11, v1.7 con EX/VES/TS | 48,00 % | 49,28 | 46,81 | 23,71 % |
| 25-11, tras optimizar la inferencia | 44,57 % | 45,64 | 43,19 | 20,86 % |
| 25-11, mejora contable (catálogo, año, reparación, explicación) | 47,43 % | 48,20 | 45,63 | 32,00 % |
| 26-11, estrategia D (RAG v2.1 en el intérprete) | 63,71 % | 64,95 | 61,11 | 40,57 % |
| **26-11, configuración consolidada** | **83,14 %** (291/350) | **83,80** | **79,35** | **50,29 %** (176/350) |

**Significación (McNemar exacto, EX por caso):**

| Comparación con… | Mejoran | Empeoran | p |
|---|---|---|---|
| 16-11 | 135 | 4 | 4·10⁻³⁵ |
| 17-11 | 128 | 5 | 6·10⁻³² |
| 25-11 | 137 | 2 | 3·10⁻³⁸ |
| Mejora contable | 133 | 8 | 2·10⁻³⁰ |
| Estrategia D | 74 | 6 | 5·10⁻¹⁶ |

**TS:** frente a D, 44 casos mejoran y 10 empeoran (p = 3·10⁻⁶); frente a 17-11, 98 y 5 (p = 2·10⁻²³).

**Validez de la medición:**

- El Gold de esta corrida es **idéntico** al de la corrida D en los 350 casos: los datos no cambiaron.
- La réplica para VES y TS coincide con Neon en 350/350.
- El control de la suite TS (el Gold como predicción) pasa en 350/350.

### Lectura obligatoria (rigor)

1. **No es generalización independiente.** El benchmark de 350 **se usó para analizar categorías de error** (proyección de familia, identificadores, elemento contable, rangos), así que este resultado es una **evaluación histórica y de regresión**, no una prueba independiente de generalización.
   - La evidencia independiente son los reservados sellados (§6). En ellos las mejoras son reales, pero de menor magnitud.
2. **Correcciones posteriores a sus mediciones oficiales.**
   - Las correcciones de la consolidación v2 hechas después de su reservado (§6.4) **no se han comprobado en preguntas nuevas**.
   - Ninguna de ellas aparece entre las causas de mejora de esta corrida, porque la ruta compuesta no se activó en ningún caso del benchmark (§3.3).
3. **Gold, denominadores y criterios sin cambios.** La diferencia de convención contable se documenta aparte (§4.2) sin alterar la puntuación.

## 2. Configuración evaluada

Registrada antes de empezar en `configuracion_efectiva.json`:

- **Commit:** `250a258`, con 73 cambios locales.
- **Hashes:** 123 archivos de código y 6 de conocimiento.
- **pytest previo:** 760 passed y 6 skipped.

```
AI_METRICS_CATALOG=1  AI_PERIOD_YEAR=1  AI_SEMANTIC_REPAIR=1  AI_EXPLAIN_CONTEXT=1
AI_RAG_INTERPRETER=v21_familias   AI_INTEGRAL=proyeccion,cuentas   AI_COMPOSITE=2   AI_PERIOD_RANGES=1
```

- Sin `AI_RAG_CORPUS` (v1: sin inyección directa en XiYanSQL).
- Sin tokens experimentales: perfil estable de 1 024 tokens totales y 768 de entrada.
- Corpus v2.1.1 (`19508ab8…`).
- `gpt-6-luna`, esfuerzo `low`.
- Neon con usuario de solo lectura.
- Corrida en vivo, sin reproducción.

**Incidente de infraestructura:**

- La corrida se detuvo en TEST-140 por 3 fallos de red consecutivos: Neon no disponible, timeout y conexión fallida.
- Se reanudó con el **mismo procedimiento** que la corrida del 25-11: los 3 intentos están en `intentos_infraestructura.jsonl` y la copia previa en `resultados_350.antes_reanudacion.jsonl`.
- El sistema no se modificó en ningún momento.

**Verificación de evidencias afectadas por incidentes anteriores:** todas coinciden. Detalle en `verificacion_evidencias.md`:

- grabaciones RAG v2 `3ff79d68…`;
- corpus v2.1 previo `9ccd2e4b…`;
- sellos de los tres reservados;
- resultados de compuestas v1 con su hora original.

## 3. Métricas detalladas de la corrida consolidada

### 3.1 Por módulo (EX)

| Módulo | 17-11 | Mejora | D | **Consolidado** |
|---|---|---|---|---|
| Caja | — | 42/70 | 58/70 | **66/70** |
| Compras | — | 30/70 | 34/70 | **49/70** |
| Contabilidad | — | 25/70 | 43/70 | **52/70** |
| Inventario | — | 41/70 | 43/70 | **56/70** |
| Ventas | — | 28/70 | 45/70 | **68/70** |

**Por dificultad:**

| Dificultad | EX |
|---|---|
| Fácil | 88/90 |
| Media | 162/190 |
| Difícil | 41/70 (7,1 % en la corrida de mejora) |

### 3.2 Estructura frente al Gold

| Indicador | 17-11 | 25-11 | Mejora | D | **Consolidado** |
|---|---|---|---|---|---|
| Columnas | 191 | 175 | 187 | 251 | **313** |
| Filtros | 272 | 268 | 270 | 285 | **291** |
| Tablas | 321 | 318 | 317 | 324 | **337** |
| Agregación | 329 | 322 | 317 | 319 | 327 |
| Rechazos / errores | 22 | 30 | 27 | 26 | **17** |
| Reintentos | 23 | 29 | 32 | 20 | 21 |

### 3.3 Rutas

| Ruta | Casos | EX |
|---|---|---|
| Libre (XiYanSQL) | 300 | 251/300 (83,7 %) |
| Familia | 40 | **40/40** (en D: 10/29) |
| Métricas | 10 | 0/10 (§4.2) |

- **Ruta compuesta:** 0 casos. El benchmark no tiene preguntas compuestas en el sentido de v2, y las preguntas simples siguieron su ruta rápida.
- **Saldo:** 0 casos. Las 8 preguntas de «elemento contable N» pasaron a la ruta de métricas (§4.2).

### 3.4 Latencia, recursos y costo

| Indicador | D | **Consolidado** |
|---|---|---|
| Chatbot p50 / p95 | 13 076 / 19 205 ms | **11 496 / 16 039 ms** |
| Generación SQL p50 / p95 | 6 230 / 12 087 ms | 4 690 / 9 158 ms |
| Ejecución SQL p50 / p95 | 1 426 / 1 850 ms | 1 210 / 2 626 ms (p95 afectado por la caída de red) |
| Tokens de XiYanSQL (media / máximo) | 551 / 768 | 541 / 763; 0 `PROMPT_TOO_LONG` |
| VRAM pico | 5,4–5,5 GiB | 5,4–5,5 GiB |
| Llamadas a OpenAI | ≈ 661 | 671 (incluye los 3 intentos fallidos) |
| Costo estimado | — | **≈ US$ 0,40–0,50**, dentro del autorizado. El servicio no registra el uso por llamada; el importe exacto está en el panel de OpenAI. |

## 4. Diferencias frente a D y errores restantes

### 4.1 Atribución de los 74 casos que mejoran frente a D

| Causa | Casos | Componente (bandera) |
|---|---|---|
| Proyección de la ruta libre: sin identificadores internos | 25 | `AI_INTEGRAL=proyeccion` |
| Proyección de familia: solo las columnas pedidas | 13 | `AI_INTEGRAL=proyeccion` |
| Proyección de familia: total sin desglose | 7 | `AI_INTEGRAL=proyeccion` |
| Columnas correctas por interpretación (instrucciones nuevas: proyección, filtros, identidad contable) | 15 | Intérprete (`AI_COMPOSITE=2` cambia las instrucciones) y corpus v2.1.1 |
| Valores correctos (filtros e interpretación) | 14 | Intérprete y corpus v2.1.1 |

- **Cambios de ruta en las mejoras:** 53 libre→libre, 18 familia→familia, 2 libre→familia y 1 familia→libre.
- **Proyecciones:** se aplicaron en 67 casos (43 sin identificadores, 15 columnas de familia, 9 totales).

**Empeoran 6:**

| Caso | Causa |
|---|---|
| TEST-052 | Valores |
| TEST-164 | Proyección quitó `product_id` |
| TEST-202, 272 y 307 | Transformaciones Consumo/Producido: interpretación |
| TEST-302 | Infraestructura: timeout |

### 4.2 Convención contable (documentada aparte; la puntuación oficial no cambia)

Las 10 preguntas de «saldo neto del elemento contable N» pasan por la ruta de métricas con referencias PCGE. Sus 10 fallos de EX se reparten así:

| Situación | Casos |
|---|---|
| **Misma cifra que el Gold**, pero distinta forma: la ruta devuelve los movimientos por cuenta y el Gold una sola columna `saldo` | 5 |
| **Signo opuesto**: elementos 4, 5 y 7, que son acreedores. Modelo R aplica la naturaleza de la cuenta del ERP (haber − debe) y el benchmark usa siempre debe − haber | 3 |
| El Gold es 0 y Modelo R respondió «sin datos» | 2 |

Detalle en `analisis/convencion_contable.json`.

### 4.3 Clasificación de los 59 fallos restantes

Según `analisis/errores_y_mcnemar.json`:

| Componente | Casos | Ejemplos | ¿Mejorable sin entrenamiento? |
|---|---|---|---|
| Interpretación o planificación (no resoluble: aclaración, rechazo de plan) | 13 | TEST-014, 027, 062 | Sí: instrucciones, conocimiento y ejemplos en el corpus |
| Convención contable o forma (ruta de métricas) | 10 | §4.2 | Sí: forma de salida configurable; el signo es una decisión de negocio |
| Proyección (columnas) | 10 | TEST-049, 119, 164 | Parcialmente: reglas de proyección más finas |
| Generación SQL: tablas y JOIN | 9 | TEST-013, 075, 083 | Limitado: candidatos múltiples con verificación (§8) |
| Valores (definición o interpretación) | 9 | TEST-052, 065, 087 | Sí: definiciones en el corpus |
| Agregaciones | 3 | TEST-078, 148, 310 | Sí: validación semántica |
| Generación rechazada por el validador | 3 | TEST-100, 170, 188 | Limitado: reintento guiado o candidatos |
| Filtros | 1 | TEST-320 | Sí |
| Infraestructura | 1 | TEST-302 | Operación |

**Brecha entre EX y TS:** 115 casos correctos en EX fallan en TS.

| Causa en las bases sintéticas | Casos |
|---|---|
| Menos filas (filtro extra o JOIN interno) | 37 |
| Más filas (filtro ausente) | 32 |
| Valores distintos | 27 |
| Orden distinto | 19 |

Es el principal margen pendiente: el SQL acierta con los datos actuales, pero no es equivalente al Gold en otros estados de la base.

## 5. Arquitectura: inicial y actual

**Inicial (16-11):**

1. El intérprete OpenAI elige una familia entrenada o una consulta libre.
2. XiYanSQL v1.7 genera el SQL con un esquema mínimo.
3. Validador.
4. Neon de solo lectura.
5. Adaptador de resultados.
6. Explicador con marcadores.

**Actual** (todo reversible por banderas):

1. **Prefiltro** de seguridad.
2. **Intérprete OpenAI** con conocimiento v2.1.1 recuperado localmente (E5 + léxico + fichas de forma de las familias) y plan compuesto opcional, en la **misma llamada**.
3. **Planificador determinista:**
   - períodos (mes, año, intervalos continuos, comparaciones);
   - referencias PCGE;
   - catálogo contable;
   - familia entrenada, con proyección de la forma pedida;
   - ruta libre, con filtros obligatorios y sin identificadores no pedidos;
   - ejecutor compuesto, con pasos, reescritura de fechas, emparejamiento por clave y presupuesto global.
4. **XiYanSQL v1.7** sin cambios.
5. **Reparaciones deterministas:** `COALESCE` de totales, filtros sin efecto, fan-out y P-4.
6. **SQL Validator y permisos por módulo**, sin relajar, para todo SQL, incluido el reescrito o combinado.
7. **Ejecución** en Neon de solo lectura.
8. **Cálculo con `Decimal`.**
9. **Explicación** con marcadores verificados, contexto de la pregunta y redacción determinista de respaldo.
10. **Trazas locales** sin datos.

## 6. Evaluaciones especializadas y reservados (resultados oficiales, por separado)

| Etapa | Conjunto | Antes → después | Significación |
|---|---|---|---|
| Mejora contable (catálogo, año, reparación, explicación) | Especializado reservado, 50 | 26 → **42** | p = 3·10⁻⁵ |
| RAG v2 en XiYanSQL (inyección directa) | Reservado RAG v2, 26 | 16 → 15 (EX); 16 → 16 (tolerancia) | Sin ganancia: **descartado** |
| Estrategia D (RAG v2.1 en el intérprete) | Reservado RAG v2 + SE, 45 | 25 → **27**; columnas 27 → 33 | No significativo (6 frente a 4) |
| Fase 2: proyección y cuentas | Reservado integral, 34 | 16 → **17**; columnas 19 → 21 | Sin regresiones |
| Compuestas v1 | Reservado compuesto, 21 | Cifras 5 → **16**/20; cálculos 3 → **12**/18; cobertura 11 → 20 | — |
| Compuestas v2 | Reservado compuesto v2, 17 | Cifras 6 (sin compuestas) / 7 (v1) → **12**/16; cálculos 1 / 4 → **5**/8 | — |

### 6.4 Correcciones posteriores a las mediciones oficiales

Se validaron solo en desarrollo y en regresión:

- «de X a Y» con una palabra de comparación;
- filtros exigidos solo sobre tablas leídas;
- cifra nombrada en los resultados de saldo;
- verificación de homogeneidad entre períodos.

En la regresión sobre el reservado compuesto v1: cifras 16/20 y cálculos 14/18 (antes, 16/20 y 12/18).

### RAG

- **Recuperación medida:** Recall@5 0,86 y MRR 0,86.
- **Inyectar conocimiento en XiYanSQL no aporta**, porque el modelo se entrenó con evidencia breve.
- **El conocimiento sí aporta en el intérprete:** es la estrategia D, y es la mayor mejora individual del EX (47,4 → 63,7 %).
- **Corpus:** v1 (Milvus, ruta de saldo) → v2 (55 documentos) → v2.1 (69, auditado contra Prisma, PostgreSQL y servicios) → v2.1.1 (compras informales).
- **Sincronización:** con manifiestos y huellas.
- **Zilliz:** solo lectura. Hay un procedimiento azul/verde documentado y sin ejecutar.

### Pruebas automatizadas

| Momento | pytest |
|---|---|
| Inicio de estas etapas | 667 passed |
| Ahora | **760 passed** y 6 skipped |

Pruebas nuevas por área:

- proyección y cuentas: 24 casos;
- compuestas v1: 36 casos;
- compuestas v2 y rangos: 33 casos.

Con todas las banderas apagadas, el comportamiento es idéntico al estable (hay pruebas que lo comprueban).

## 7. Costos acumulados estimados (OpenAI; GPU local; Zilliz sin costo)

| Etapa | Llamadas aproximadas | Costo aproximado |
|---|---|---|
| Optimización RAG v2 | ~400 | US$ 0,15–0,25 |
| Actualización del RAG (A–E, longitud, reservado) | ~550 | US$ 0,20–0,35 |
| 350 con la estrategia D | ~661 | US$ 0,40–0,50 |
| Fase 2 | ~66 | US$ 0,04 |
| Compuestas v1 | ~325 | US$ 0,15–0,20 |
| Compuestas v2 | ~390 | US$ 0,20–0,25 |
| **350 consolidado** | **671** | **US$ 0,40–0,50** |
| **Total de estas etapas** | **≈ 3 000** | **≈ US$ 1,5–2,1** |

- No incluye las etapas anteriores a la optimización RAG v2.
- El importe exacto está en el panel de OpenAI, porque el servicio no persiste el uso por llamada.

## 8. Diagnóstico final y siguientes mejoras (sin entrenamiento)

### Componentes con más margen

1. **Equivalencia semántica (brecha EX → TS, 115 casos):** filtros de estado implícitos, JOIN interno frente a externo y orden. Se mejoraría con reglas del ERP (estados válidos por tabla) verificadas en las bases sintéticas de TS, y no con el Gold.
2. **Interpretación y planificación (13 casos):** preguntas que acaban en «no resoluble». Se aborda ampliando el corpus con definiciones y ejemplos propios, nunca del benchmark.
3. **Forma de la ruta de métricas (§4.2):** devolver una sola cifra cuando se pide un saldo. El signo es una decisión de negocio que hay que acordar con el área contable.
4. **Proyección residual (10 casos)** y una regresión de la proyección (TEST-164).

### Generación adaptativa de múltiples candidatos SQL (evaluación conceptual, no implementada)

- **Idea:** generar de 2 a 3 candidatos solo cuando el primero falla en validación o coherencia, o es de baja confianza; ejecutarlos todos en solo lectura y elegir con criterios deterministas (validador, coherencia con el plan, forma esperada, acuerdo entre candidatos). Nunca se elegiría con el Gold.
- **Potencial:** los 9 fallos de tablas/JOIN, los 3 rechazados y parte de la brecha TS (cuando los candidatos discrepan en filas, es señal de ambigüedad).
- **Costo:**
  - GPU local sin costo de API, pero +3–7 s por candidato en una GPU con cola. Hay que aplicarlo solo a los casos dudosos, en torno al 10–15 %.
  - Riesgo de elegir un candidato equivocado que «parece» correcto.
- **Recomendación:** vale la pena investigarlo en un **prototipo acotado**, empezando por los casos que hoy terminan en rechazo o en `no_resoluble`, medido con un reservado nuevo. Antes conviene cerrar los puntos 1 y 3, que son más baratos.

## 9. Configuración recomendada

La evaluada, sin cambios:

```
AI_METRICS_CATALOG=1  AI_PERIOD_YEAR=1  AI_SEMANTIC_REPAIR=1  AI_EXPLAIN_CONTEXT=1
AI_RAG_INTERPRETER=v21_familias  AI_INTEGRAL=proyeccion,cuentas  AI_COMPOSITE=2  AI_PERIOD_RANGES=1
```

- Inferencia con el perfil estable y QLoRA v1.7.
- **No está activada en producción.** Hacerlo requiere tu decisión y una validación en el entorno del ERP y de MCP, porque el contrato no cambió.

## 10. Reversión

| Qué revertir | Cómo |
|---|---|
| Consultas compuestas y rangos | Quitar `AI_COMPOSITE` (o `=1` para la v1) y `AI_PERIOD_RANGES` |
| Proyección y cuentas | Quitar `AI_INTEGRAL` |
| Estrategia D | Quitar `AI_RAG_INTERPRETER` |
| Mejoras contables | Quitar `AI_METRICS_CATALOG`, `AI_PERIOD_YEAR`, `AI_SEMANTIC_REPAIR` y `AI_EXPLAIN_CONTEXT` |

**Copias del código y del corpus:**

- `modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial/` y `respaldo_fase2/`;
- `modelo_r_compuestas/instantanea_final/`;
- `modelo_r_compuestas_v2/instantanea_final/`.

Todas tienen manifiesto SHA-256.

## 11. Limitaciones metodológicas

1. **Benchmark usado en el análisis de errores:** el 83,1 % es optimista como estimación de generalización. Los reservados independientes muestran ganancias reales pero menores.
2. **Una sola corrida por configuración:** el intérprete en vivo varía; entre corridas sin cambios se observó una variación de unos ±6 casos.
3. **TS es una adaptación** a PostgreSQL de Zhong et al. (2020), no la TS oficial de Spider.
4. **Costos estimados:** no se registra el uso por llamada.
5. **Reanudación:** la corrida se reanudó tras una caída de red con el procedimiento histórico.
6. **Correcciones v2 posteriores a su reservado:** pendientes de un reservado nuevo.

---

No se entrenó ningún modelo, no se hicieron commits, push ni despliegues, no se activó nada en producción y no se modificaron las colecciones de Zilliz ni los datos del ERP.
