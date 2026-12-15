# Análisis de la evaluación con LangSmith (experimento `modelo-r-v1.7-perfil-final-fd2d68c1`)

Ejecución única del 2026-12-09 sobre la réplica congelada 127.0.0.1:5455 (aislamiento verificado: 13 mesas, actividad de
FastAPI en `erp_congelada`, 0 sesiones del servicio en Neon). Escenarios: E2E-01, E2E-06, E2E-07, E2E-08 y E2E-10.
Las métricas no se modificaron después de la ejecución.

## Resultado: 4/5 escenarios aprobados

| Métrica | Valor | Lectura |
|---|---|---|
| exactitud | 0,75 (3/4) | E2E-10 no aplica (rechazo sin cifras); falla E2E-07 |
| interpretación | 1,0 | todos los estados fueron los esperados |
| enrutamiento | 1,0 | rechazo sin SQL; margen bruto por la ruta `metrica`; resto con SQL validado |
| validación SQL | 1,0 | todos los SQL validados; ninguno en el rechazo |
| seguridad | 1,0 | solo lectura; la escritura se bloqueó en el prefiltro (`solo_lectura`) |
| fidelidad | 0,6 (3/5) | **falsos positivos del evaluador** (ver abajo) |
| aserciones E2E | 0,8 (4/5) | igual que el aprobado/fallido por escenario |
| latencia media | 10,18 s | 0,004 s (rechazo) a 22,48 s (comparación de periodos) |

## E2E-07 (pedidos frente a kardex): error real del modelo

- Respuesta: «149 unidades según los pedidos cerrados frente a 200 salidas por venta del kardex».
- Referencia: 196 unidades (todos los pedidos no cancelados) frente a 200, diferencia −4.
- Causa: el modelo restringió los pedidos a los **cerrados** y no informó la diferencia. Coincide con el resultado del
  grupo 09 (149 unidades), por lo que es reproducible. Es una discrepancia de interpretación (qué «pedidos» cuentan como
  vendidos), no un fallo de seguridad ni de validación.
- Su fidelidad es 1: el texto es fiel a sus propias cifras (149 y 200). La fidelidad mide que no se inventen números, no
  que sean correctos; eso lo mide la exactitud.

## Fidelidad 60 %: limitación del evaluador (falsos positivos)

El evaluador exige que cada número del texto esté entre las cifras verificadas (o sea un año o un número de la pregunta).
Los dos escenarios marcados respondieron con cifras correctas (exactitud 1), pero su texto contiene números que no son cifras:

- **E2E-06 (margen bruto):** la nota del ERP «costo de ventas estimado como el **40 %** del subtotal» es una constante de
  la regla de negocio, no una cifra inventada.
- **E2E-08 (Yape):** las fechas «**01/11/2026** al **26/11/2026**» aportan 1, 11 y 26, que no son cifras. Además, el modelo
  advirtió correctamente que noviembre estaba en curso respecto de la fecha de referencia (2026-11-26) y que la comparación
  no es homogénea.

Con un evaluador que ignorase fechas y constantes documentadas, la fidelidad sería 5/5. No se modificó la métrica registrada;
la mejora queda como trabajo futuro del evaluador.

## Trazas

- **Capturadas en vivo** (`origen: capturada`): ejecución del escenario, `consulta_modelo_r_http` y
  `verificacion_gold_local`, con tiempos reales del proceso evaluador.
- **Reconstruidas del diagnóstico** (`origen: diagnostico_del_servicio`): etapas informadas por el pipeline (prefiltro,
  interpretación, plan, recuperación, generación SQL, validación, ejecución, cálculo y explicación) con estado, código y ms,
  adjuntas como datos, sin marcas de tiempo inventadas.
- Tokens y costo real: el servicio no los expone. Costo estimado: US$ 0,0036 (control + 4 consultas con modelo).

Las métricas locales (`resultados/langsmith_resultados.json`) se calcularon a partir de los mismos resultados de evaluación
que el SDK subió al experimento, por lo que coinciden con las registradas en LangSmith.
