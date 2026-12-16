# Modelo R en las 100 preguntas nuevas selladas

Evaluación del asistente híbrido con el conjunto sellado de `eval/modelo_r_100_nuevas/`. Son 100 preguntas, 20 por módulo, ninguna parecida a las del benchmark de 350. Sus referencias se calcularon antes de ejecutar ningún modelo.

> **Versión del conjunto.** Estos resultados corresponden a la **primera versión sellada** (commit `7c4bc0a`; `entrada.json` `c38063e25c48…`, `referencias.json` `455310de123a…`). Después de estas corridas, el commit `3cde833` de `develop` sustituyó el conjunto por otras 100 preguntas diversificadas por módulo (`entrada.json` `138e593d…`, `referencias.json` `922f3ed9…`). Esa nueva versión **no se evaluó aquí**. El exportador lee el conjunto del commit `7c4bc0a`, no del árbol de trabajo.

- **corrida_1 … corrida_5**: pipeline completo con XiYanSQL + QLoRA v1.7 y el intérprete OpenAI en vivo. La corrida 1 graba las interpretaciones.
- **sin_adaptador**: el mismo pipeline con XiYanSQL sin QLoRA. Reproduce en modo estricto las interpretaciones de la corrida 1, sin llamadas a OpenAI. Se compara con la corrida 1.
- **Base de datos**: réplica local congelada de Neon, PostgreSQL 16, solo lectura. El SQL Gold sellado da en ella los mismos resultados que `referencias.json` en 100/100 casos, y los recuentos de filas coinciden con `meta.json`.
- **Métricas**:
  - EX estricto frente a las filas selladas, con el mismo comparador que el benchmark de 350;
  - VES/R-VES;
  - TS, con una suite propia de estas 100 preguntas generada con la semilla 20261215.

| | EX | VES | R-VES | TS |
|---|---|---|---|---|
| Con QLoRA v1.7, media ± DE de 5 corridas | 64,2 ± 1,6 % | 60,45 ± 2,56 | 56,15 ± 1,68 | 40,6 ± 1,3 % |
| Corrida 1 (v1.7) | 63 % | 58,85 | 54,83 | 39 % |
| Sin adaptador | 62 % | 58,26 | 54,20 | 35 % |

**Comparación de la corrida 1 con la corrida sin adaptador:**
- **EX:** 3 casos los acierta solo v1.7 y 2 solo el modelo base. McNemar p = 1.
- **TS:** 4 casos solo v1.7 y 0 solo el modelo base. p = 0,125.
- En estas preguntas el adaptador no cambia el resultado de forma significativa.
- Todas las preguntas devuelven un único valor, sin GROUP BY ni ORDER BY. En el benchmark de 350 la mayor parte de la ventaja de v1.7 venía del orden de las filas y de los filtros registrados, que aquí no intervienen.

**Por qué falla:** casi todos los fallos dan las mismas claves con cifras distintas, y aparecen igual con y sin adaptador. La pregunta se interpretó de otra forma que el Gold. Por ejemplo:
- «cajas abiertas en agosto» se tomó como estado `OPEN` en vez de fecha de apertura;
- en «factura» faltó filtrar el tipo de comprobante.

**Redondeo:** 7 incorrectos coinciden con el Gold al redondear a 2 decimales. EX los cuenta como fallo; se marcan como diagnóstico en `difiere_solo_por_redondeo`.

| Archivo | Contenido |
|---|---|
| `Reporte_Modelo_R_100_nuevas.pdf` | Diseño, resultados, comparación, causas, configuración y semillas. Detalle por pregunta: Gold, respuesta, SQL y por qué falló, en las 5 corridas y sin adaptador |
| `por_caso_y_corrida.csv` | Una fila por caso y corrida (6 × 100). Columnas: ruta, estado, `ex`, `ts`, aportes a VES y R-VES, `categoria` y `motivos_rechazo` (causa del fallo), `difiere_solo_por_redondeo`, `sql_generado`, `sql_validado`, `respuesta` y latencias |
| `matriz_ex.csv`, `matriz_ts.csv` | Una fila por caso: 1/0 en cada corrida y aciertos en las 5 con adaptador |
| `resumen.json` | Métricas por corrida, media ± DE, estabilidad por pregunta, McNemar, causas, configuración de cada corrida (adaptador, intérprete, base, costo y tokens de OpenAI), semillas y decodificación, validación de la réplica y SHA-256 de las fuentes |

**Semillas y temperatura:**
- 20261215 es la semilla del conjunto; también se usa en la suite TS y como `PYTHONHASHSEED`.
- XiYanSQL decodifica de forma voraz (`do_sample=False`, `num_beams=1`), así que no tiene muestreo ni semilla.
- Al intérprete (`gpt-6-luna`, reasoning effort `low`) no se le envía temperatura ni semilla; por eso se repitió 5 veces.
- La explicación generativa se sustituyó por un texto determinista con las cifras verificadas.

**Datos publicados:** aquí sí se publica la respuesta, porque cada pregunta devuelve un único valor y `referencias.json` ya publica esas cifras. No se publican trazas, grabaciones de OpenAI, la réplica ni rutas locales.

## Reproducir

Los scripts de corrida leen `eval/modelo_r_100_nuevas/` del árbol de trabajo. Para repetir exactamente esta evaluación, restaura antes la versión evaluada (`git checkout 7c4bc0a -- eval/modelo_r_100_nuevas`) y, al terminar, vuelve a la actual (`git checkout HEAD -- eval/modelo_r_100_nuevas`).

```powershell
cd ai-service
# 1. Réplica congelada (lectura de Neon en solo lectura) y validación contra las referencias selladas
.venv\Scripts\python.exe scripts\eval\exportar_replica.py --salida ..\eval\sql\results\modelo_r_100_nuevas\datos\replica_neon.json
wsl -e bash -lc "cd '<repo>/eval/sql/results/modelo_r_100_nuevas' && ~/erp_eval_pg/venv/bin/python preparar_replica_100.py iniciar && ~/erp_eval_pg/venv/bin/python preparar_replica_100.py cargar && ~/erp_eval_pg/venv/bin/python preparar_replica_100.py validar"
# 2. Suite TS (antes de leer predicciones), corridas y métricas
wsl -e bash -lc "cd '<repo>/ai-service/scripts/eval' && TS_ERP_SEED=20261215 ~/erp_eval_pg/venv/bin/python ts_erp.py build --dir '<repo>/eval/sql/results/modelo_r_100_nuevas/datos/ts'"
.venv\Scripts\python.exe ..\eval\sql\results\modelo_r_100_nuevas\orquestar_100.py todo
# 3. Publicación
.venv\Scripts\python.exe scripts\eval\exportar_modelo_r_100_nuevas.py
```

`<repo>` es la ruta del repositorio en WSL (`/mnt/d/...`).

La validación del paso 1 solo pasa si Neon conserva los datos del sellado. Si cambiaron, el paso se detiene: comparar contra las referencias selladas ya no sería válido.

Para comprobar las cifras solo con estos archivos:

```bash
python ai-service/scripts/eval/exportar_modelo_r_100_nuevas.py --recalcular
```
