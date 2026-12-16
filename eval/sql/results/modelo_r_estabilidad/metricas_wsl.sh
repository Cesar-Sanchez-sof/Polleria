# VES/R-VES y TS (+ EX sobre la réplica) de una corrida, con los scripts existentes (igual que en la comparación A/B).
set -e
PY=~/erp_eval_pg/venv/bin/python
D="$1"
cd "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/ai-service/scripts/eval"
cp "$D/ts/replica_neon.json" "$D/replica_neon.json"
$PY replica_pg.py construir --replica "$D/replica_neon.json" > /dev/null 2>&1
$PY replica_pg.py validar --replica "$D/replica_neon.json" --gold "$D/gold_350.json" --salida "$D/replica_validacion.json" > /dev/null 2>&1
$PY ves_erp.py --dir "$D" --comparacion comparacion_350.json > "$D/ves.log" 2>&1
cp "$D/resultados_350.jsonl" "$D/ts/resultados_350.jsonl"
$PY ts_erp.py evaluate --dir "$D/ts" --resultados resultados_350.jsonl > "$D/ts_evaluate.log" 2>&1
cp "$D/ts/metricas_ts.json" "$D/metricas_ts.json"
