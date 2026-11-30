# Evaluación EX, VES y TS — Modelo R v1.7 (pipeline completo)

- Benchmark congelado: `eval/sql/benchmark_cases_350.json` @ `245c50ad` (blob `85553be1`), SHA-256 CRLF `65fa5ba628840504…`, 350 casos. Idéntico al de la evaluación anterior (0 preguntas distintas).
- Modelo: XGenerationLab/XiYanSQL-QwenCoder-7B-2504 + `xiyansql_v17_json_v10_balanced_full`; adaptadores informados {'xiyansql_v17_json_v10_balanced_full': 345, 'None': 5}.
- Réplica aislada para VES/TS: Gold idéntico a Neon en 350/350 casos.

| Métrica | Meta | Resultado | Cumplimiento |
|---|---|---|---|
| EX | 60,0 % | 44,6 % | NO CUMPLE |
| VES | 60,0 % | 45,6 % | NO CUMPLE |
| TS (benchmark ERP) | 73,0 % | 20,9 % | NO CUMPLE |

## EX

156/350 correctos · INCORRECTO 164 · ERROR 30 · NO_COMPARABLE 0. Causas: columnas distintas 130, validación del sistema rechazó el SQL 30, Modelo R sin filas 15, cantidad de filas distinta 10, valores distintos 6.

## VES

VES 45,6 % (N=350; 156 pares equivalentes cronometrados, 100 iteraciones, tiempo de servidor). R-VES (mini_dev, aparte) 43,2 %. Mitades de iteraciones [45.54, 45.84]. Mediana t_gold 0.069 ms, t_pred 0.0678 ms.

## TS (benchmark ERP, no la suite oficial de Spider)

PASA 73 · FALLA 277 · NO_EVALUABLE 0 · TS sobre evaluables 20,9 % · sobre 350 20,9 % · instancias válidas 1803 (por caso {'min': 3, 'max': 7, 'media': 5.15}).

## Histórico

Anterior EX 48,0 % (168/350) → actual 44,6 % (156/350), mismo benchmark. Transiciones por ID: {'igual_no_correcto': 165, 'igual_correcto': 139, 'empeora': 29, 'mejora': 17}.

Archivos: metricas_ex.json, metricas_ves.json, metricas_ts.json, comparacion_historica.json, configuracion_evaluacion.json.
