# Modelo R sin el adaptador QLoRA v1.7: ablación en los 350 casos

Mide cuánto aporta el ajuste QLoRA v1.7 de XiYanSQL dentro del asistente híbrido completo, sobre el benchmark congelado de 350 casos (`test/agents/text-to-sql/benchmark_cases_350.json`).

Se compara la corrida `control` de la evaluación de estabilidad (modelo base + QLoRA v1.7) con una corrida en la que XiYanSQL usa solo el modelo base. El resto es idéntico:

- **Interpretaciones:** las grabadas en `corrida_1`, reproducidas en modo estricto. No hubo llamadas nuevas a OpenAI.
- **Base de datos y evaluación:** la misma réplica congelada de PostgreSQL 16 (solo lectura), el mismo Gold, el mismo comparador y las mismas VES/R-VES y TS.
- **Configuración:** el mismo perfil `final` (ver `../modelo_r_350_estabilidad/README.md`).
- **Modelo:** XiYanSQL-QwenCoder-7B-2504 en NF4, con el tokenizador y la plantilla de v1.7. Decodificación voraz (`do_sample=False`, `num_beams=1`, `max_new_tokens=256`) y tiempo límite de 15 s.

| Métrica | Con QLoRA v1.7 | Sin adaptador | Diferencia | McNemar p exacto |
|---|---|---|---|---|
| EX oficial | 82,00 % | 70,57 % | +11,43 pp | 1,1·10⁻¹⁰ (42 frente a 2 casos discordantes) |
| EX réplica | 84,00 % | 76,00 % | +8,00 pp | 2,5·10⁻⁷ (30 frente a 2) |
| VES / R-VES | 81,80 / 77,33 | 71,27 / 68,24 | +10,53 / +9,09 | — |
| TS | 66,29 % | 48,86 % | +17,43 pp | 3,9·10⁻¹⁴ (67 frente a 6) |

De los 42 casos que solo acierta v1.7 en EX oficial:

- En 24, el modelo base devuelve las mismas filas en otro orden.
- En 13, el validador rechaza su SQL.
- En 5, las cifras son distintas.

Casi toda la diferencia está en la ruta `ampliada`: 242 frente a 202 de 289 casos. En la ruta `entrenada` empatan (45 de 47 en ambas).

| Archivo | Contenido |
|---|---|
| `Reporte_Modelo_R_sin_adaptador_350.pdf` | Reporte con diseño, resultados, desgloses, casos discordantes (con su SQL) y resultado por caso |
| `por_caso_y_configuracion.csv` | Una fila por caso y configuración (2 × 350). Las columnas son las de `../modelo_r_350_estabilidad/README.md`, con `configuracion` (`qlora_v17` o `sin_adaptador`) en lugar de `corrida` |
| `resumen.json` | Métricas, tabla 2 × 2 y McNemar, causas de fallo, desgloses por ruta, módulo y dificultad, configuración, incidencias y SHA-256 de las fuentes |

**Incidencia:** 6 casos (TEST-106 a TEST-111) agotaron el tiempo límite durante un corte de energía, con la GPU funcionando con batería. Se repitieron en las mismas condiciones y el resto de la corrida no tuvo ningún HTTP distinto de 200.

## Reproducir

Para ejecutar el experimento hace falta lo mismo que para la evaluación de estabilidad: la GPU en WSL, la réplica congelada y las grabaciones de `corrida_1`, que son locales.

```powershell
cd ai-service
.venv\Scripts\python.exe ..\eval\sql\results\modelo_r_estabilidad\experimento_sin_adaptador.py ejecutar
.venv\Scripts\python.exe scripts\eval\exportar_modelo_r_sin_adaptador.py       # CSV, resumen.json y PDF
```

Para comprobar las cifras solo con estos archivos:

```bash
python ai-service/scripts/eval/exportar_modelo_r_sin_adaptador.py --recalcular
```

El modo sin adaptador (`xiyansql_base_sin_adaptador`) solo se acepta con `AI_SERVICE_EVAL_MODE=1`. El servicio de inferencia lo arranca con `scripts/perf/iniciar_xiyan.ps1 -Adaptador sin_adaptador`. (`-Adaptador base` es otro modo sin QLoRA, `xiyansql_base_sin_lora`, que toma el tokenizador del modelo base.)

No se publican filas de PostgreSQL, respuestas en texto, cifras, grabaciones de OpenAI ni rutas locales.
