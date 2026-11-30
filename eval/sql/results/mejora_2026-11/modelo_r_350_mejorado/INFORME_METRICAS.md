# Evaluación EX, VES y TS — Modelo R v1.7 (pipeline completo)

- Benchmark congelado: `eval/sql/benchmark_cases_350.json` @ `245c50ad` (blob `85553be1`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos. Idéntico al de la evaluación anterior (0 preguntas distintas).
- Modelo: XGenerationLab/XiYanSQL-QwenCoder-7B-2504 + `xiyansql_v17_json_v10_balanced_full`; adaptadores informados {'xiyansql_v17_json_v10_balanced_full': 349, 'None': 1}.
- Réplica aislada para VES/TS: Gold idéntico a Neon en 350/350 casos.

| Métrica | Meta | Resultado | Cumplimiento |
|---|---|---|---|
| EX | 60,0 % | 47,4 % | NO CUMPLE |
| VES | 60,0 % | 48,2 % | NO CUMPLE |
| TS (benchmark ERP) | 73,0 % | 32,0 % | NO CUMPLE |

## EX

166/350 correctos · INCORRECTO 157 · ERROR 27 · NO_COMPARABLE 0. Causas: columnas distintas 117, validación del sistema rechazó el SQL 27, Modelo R sin filas 18, cantidad de filas distinta 9, valores distintos 8.

## VES

VES 48,2 % (N=350; 166 pares equivalentes cronometrados, 100 iteraciones, tiempo de servidor). R-VES (mini_dev, aparte) 45,6 %. Mitades de iteraciones [48.19, 48.34]. Mediana t_gold 0.033 ms, t_pred 0.0325 ms.

## TS (benchmark ERP, no la suite oficial de Spider)

PASA 112 · FALLA 238 · NO_EVALUABLE 0 · TS sobre evaluables 32,0 % · sobre 350 32,0 % · instancias válidas 1803 (por caso {'min': 3, 'max': 7, 'media': 5.15}).

## Histórico

Anterior EX 48,0 % (168/350) → actual 47,4 % (166/350), mismo benchmark. Transiciones por ID: {'igual_no_correcto': 155, 'igual_correcto': 139, 'empeora': 29, 'mejora': 27}.

Archivos: metricas_ex.json, metricas_ves.json, metricas_ts.json, comparacion_historica.json, configuracion_evaluacion.json.
