# 8. ¿Hace falta reentrenar? Análisis y propuesta (sin entrenar)

> No se entrenó nada. QLoRA v1.7 sigue intacto, con su SHA-256 verificado. Este documento es solo una propuesta y requiere autorización.

## 8.1 Clasificación de los errores residuales

### Conjunto especializado (reservado, D)

| Causa | Casos | ¿Lo resuelve un reentrenamiento? |
|---|---|---|
| Métrica compuesta fuera del catálogo (ESP-037) | 1 | No. Hay que ampliar el catálogo. |
| Palabra del catálogo que desvía a la ruta de saldo (ESP-060) | 1 | No. Es una regla de enrutamiento. |
| `sin_datos` frente a una referencia 0 (ESP-055, ESP-107) | 2 | No. Es una decisión de presentación. |
| Lista de estados de `dish_status` ausente del catálogo de módulos (ESP-105) | 1 | No. Son metadatos. |
| Generación SQL: listar en lugar de agregar (ESP-050) y no excluir pedidos `Cancelled` (ESP-104) | 2 | **Sí, en parte.** |
| La familia entrenada no admite agrupar por mes (ESP-067) | 1 | **Sí**, o con una plantilla nueva. |

### Benchmark de 350 (D, 184 no correctos)

| Causa | Casos | Componente responsable |
|---|---|---|
| Columnas distintas al Gold | 117 | **Generación SQL** (proyección) e intérprete (agrupaciones pedidas) |
| Rechazos del validador | 27 | Generación SQL (referencias no resueltas, alias engañosos, `LEFT JOIN` anulado) y validación |
| Sin filas | 18 | Generación SQL (filtros o estados mal elegidos) y datos |
| Filas, valores o cifras distintas | 21 | Generación SQL (JOIN, filtros, agregación) |
| Coincide solo al permutar columnas | 1 | Proyección |

**Conclusión:**

- En las preguntas **contables y de indicadores**, el problema era de conocimiento y de cálculo, no de capacidad del modelo. Se resolvió sin reentrenar: catálogo determinista y jerarquía PCGE.
- En el **benchmark de 350**, el límite actual es la **generación SQL libre** de XiYanSQL, sobre todo la **proyección exacta** (qué columnas devolver) y los filtros de estado o período. Es lo único que un reentrenamiento podría mejorar.

## 8.2 Evidencia de reentrenamientos anteriores

| Adaptador | Datos | Entrenamiento | EX en 60 casos | Estado |
|---|---|---|---|---|
| v1.7 (`xiyansql_v17_json_v10_balanced_full`) | — | — | **53,3 %** | En uso |
| v2.1 | 784 ejemplos | 196 pasos, r = 8, `q_proj`/`v_proj` | 45,0 % | NO CERTIFICADA |

- El último reentrenamiento **empeoró** el resultado.
- Reentrenar sin un conjunto bien controlado tiene un riesgo real de regresión. Por eso se recomienda una propuesta acotada y medible, no un reentrenamiento general.

## 8.3 Propuesta v2.2 (solo si se autoriza)

1. **Objetivo acotado:**
   - Disciplina de proyección: devolver solo las columnas pedidas, sin columnas descriptivas extra salvo que se pidan.
   - Agregar en lugar de listar cuando la pregunta pide un total.
   - Excluir los estados anulados o cancelados según las reglas del ERP.
   - Agrupar por mes.
   - CTE para preagregar el lado «muchos» antes de un JOIN (fan-out).
2. **Datos:**
   - 600–900 ejemplos **escritos a partir de las reglas** (`knowledge/business_rules_v2.json`) y del esquema de las 25 tablas, con SQL validado por el `SqlValidator` y ejecutado en la réplica aislada.
   - **No** se usan preguntas ni SQL Gold del benchmark ni del conjunto reservado.
3. **Control de contaminación:**
   - El mismo detector que en el conjunto especializado: similitud de secuencia > 0,9 o Jaccard > 0,8 frente a las 350 preguntas y las 50 reservadas → se excluye el ejemplo.
   - Deduplicación por SQL normalizado.
4. **Partición:** train y val 90/10 estratificada por módulo, con semilla fija.
5. **Configuración:**
   - QLoRA 4-bit sobre XiYanSQL-QwenCoder-7B.
   - r = 16, `q_proj`/`k_proj`/`v_proj`/`o_proj`.
   - LR 1e-4, 2–3 épocas, longitud máxima 1 024 tokens (el límite del perfil de inferencia).
6. **Recursos estimados:**
   - GPU local de 8 GiB. La inferencia actual usa unos 5,2 GiB.
   - El entrenamiento cabe con batch 1 y acumulación de gradiente 16.
   - Tiempo estimado: 2–4 h por época para 800 ejemplos.
   - El servidor de inferencia (WSL :8011) debe estar detenido durante el entrenamiento.
   - **Coste en la nube: 0**, todo es local. La evaluación posterior sí consume la API de OpenAI (ver `10_latencia_recursos.md`).
7. **Identidad:** el adaptador nuevo se llamará `xiyansql_v22_…`, en una carpeta propia. v1.7 no se toca y se registran los SHA-256 de ambos.
8. **Criterio de aceptación**, con el mismo pipeline y las mismas banderas, cambiando solo el adaptador:
   - EX en 60 casos ≥ v1.7 con McNemar no desfavorable.
   - Luego el benchmark de 350 (EX, VES y TS).
   - Si no mejora de forma significativa, se descarta.
9. **Atribución:** como las banderas D ya están activas en ambas corridas, cualquier diferencia será atribuible **solo al adaptador**.

## 8.4 Recomendación

- **No es imprescindible reentrenar** para el objetivo del docente: las preguntas contables ya se resuelven de forma determinista y verificable.
- Para acercar EX al 60 % en el benchmark, la palanca restante es la generación SQL. Se recomienda v2.2 con el objetivo acotado de 8.3, previa autorización.
