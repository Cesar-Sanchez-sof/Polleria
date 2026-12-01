"""SOLO ANÁLISIS. Categorías de los casos que FALLAN en TS en A′ y en B (rasgos de diagnosticar_brecha_ex_ts.py, sin
cambiarlos) y matriz de superposición entre las cuatro familias pedidas. No deriva reglas.

    python categorias_error_AB.py
"""
from __future__ import annotations
import itertools, json, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "modelo_r_optimizacion_semantica" / "diagnostico"))
from diagnosticar_brecha_ex_ts import categorize, features, parse  # noqa: E402

FAMILIAS = {
    "agrupación por nombre": {"GROUP BY por nombre no único (sin clave de la entidad)"},
    "filtros de estado": {"filtro (estado/valor) ausente", "filtro (estado/valor) añadido"},
    "relaciones": {"relaciones: tablas distintas", "JOIN interno frente a externo", "NULL frente a cero (sin COALESCE)"},
    "orden y empates": {"orden / límite / empates"},
}

def run(d: str) -> dict:
    ts = {c["id"]: c for c in json.loads((HERE / d / "metricas_ts.json").read_text(encoding="utf-8"))["casos"]}
    gold = {c["id"]: c["sql_gold"] for c in json.loads((HERE / d / "gold_350.json").read_text(encoding="utf-8"))["casos"]}
    res = {json.loads(l)["id"]: json.loads(l) for l in (HERE / d / "resultados_350.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    fails = [i for i in ts if ts[i]["estado"] != "PASA"]
    per, cats_c, fam_c, combos = {}, Counter(), Counter(), Counter()
    for i in fails:
        pg = res[i].get("ejecuciones_pg") or []
        p, g = (parse(pg[-1]["sql"]) if pg else None), parse(gold[i])
        cats = ["sin SQL ejecutado / no analizable"] if p is None or g is None else categorize(features(p), features(g))
        fams = sorted(f for f, s in FAMILIAS.items() if s & set(cats)) or ["otras"]
        per[i] = {"categorias": cats, "familias": fams, "modulo": res[i]["modulo"], "ruta": res[i]["ruta"],
                  "ex_replica": next((x["ok"] for x in ts[i].get("detalle", []) if x["origen"] == "replica_benchmark"), False)}
        cats_c.update(cats); fam_c.update(fams); combos[" + ".join(fams)] += 1
    names = [*FAMILIAS, "otras"]
    matriz = {a: {b: sum(1 for v in per.values() if a in v["familias"] and b in v["familias"]) for b in names} for a in names}
    return {"fallan_ts": len(fails), "familias": fam_c.most_common(), "combinaciones": combos.most_common(),
            "con_varias_familias": sum(1 for v in per.values() if len(v["familias"]) > 1), "matriz_superposicion": matriz,
            "categorias": cats_c.most_common(), "brecha_ex_ts": sum(1 for v in per.values() if v["ex_replica"]), "detalle": per}

out = {d: run(d) for d in ("A", "B")}
(HERE / "categorias_error_AB.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for d, r in out.items():
    print(d, "fallan", r["fallan_ts"], "brecha EX–TS", r["brecha_ex_ts"], "varias familias", r["con_varias_familias"]); print("  ", r["familias"])
    for a, row in r["matriz_superposicion"].items(): print("   ", f"{a:24s}", [row[b] for b in row])
