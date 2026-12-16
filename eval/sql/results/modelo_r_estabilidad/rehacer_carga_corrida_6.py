"""Repite SOLO los casos de la corrida 6 que fallaron porque XiYanSQL aun estaba cargando (503 SQLGEN_UNAVAILABLE /
MODEL_LOADING), con la misma configuracion; conserva los registros originales en resultados_350_fallos_carga.jsonl.
Los timeouts de OpenAI (fallos reales del sistema, corridas 3 y 5) NO se repiten. Despues: metricas, analisis y PDF."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import orquestar as o  # noqa: E402

res = HERE / "corrida_6" / "resultados_350.jsonl"
lines = [l for l in res.read_text(encoding="utf-8").splitlines() if l.strip()]
bad = [l for l in lines if json.loads(l).get("http") == 503 and any(
    (e.get("codigo") if isinstance(e, dict) else e) == "MODEL_LOADING" for e in (json.loads(l).get("errores") or []))]
o.log(f"corrida_6: {len(bad)} casos con MODEL_LOADING se repiten: {[json.loads(l)['id'] for l in bad]}")
if bad:
    (HERE / "corrida_6" / "resultados_350_fallos_carga.jsonl").write_text("\n".join(bad) + "\n", encoding="utf-8")
    res.write_text("\n".join(l for l in lines if l not in bad) + "\n", encoding="utf-8")
    o.start_services()
    try:
        o.time.sleep(30)  # margen tras el aviso de listo
        st = o.run("corrida_6", o.SRC / "casos_350_entrada.json", [])
        if st in ("completa", "incompleta"):
            o.metrics("corrida_6")
    finally:
        o.stop_services()
o.sh([o.PY, str(HERE / "analizar_estabilidad.py")], check=False)
o.sh([o.PY, str(HERE / "generar_reporte_pdf.py")], check=False)
o.log("=== fin de la repeticion de casos de carga y del reporte ===")