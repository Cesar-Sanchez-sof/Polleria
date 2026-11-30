"""Diagnóstico de CATEGORÍAS de la brecha EX–TS de la corrida consolidada (solo análisis; no produce reglas).

Para los casos correctos por EX que fallan en TS compara la ESTRUCTURA del SQL ejecutado por Modelo R con la del
SQL de referencia del benchmark (rasgos generales: filtros de estado, tipo de JOIN, COALESCE, DISTINCT, GROUP BY,
HAVING, agregados, ORDER/LIMIT, límites de fecha en columnas timestamp). El benchmark se usa solo como diagnóstico de
categorías; ninguna regla de inferencia se deriva de los SQL de referencia.

    python diagnosticar_brecha_ex_ts.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import sqlglot
from sqlglot import exp

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / "modelo_r_350_consolidado"
TIMESTAMP_COLS = {"paid_at", "ordered_at", "moved_at", "opened_at", "closed_at", "created_at", "received_at", "annulled_at",
                  "date"}  # transformation.date / informal_purchase.date son TIMESTAMP en el ERP


def parse(sql):
    try:
        return sqlglot.parse_one(sql, read="postgres")
    except Exception:  # noqa: BLE001
        return None


def literals(tree) -> set[str]:
    return {l.this for l in tree.find_all(exp.Literal) if l.is_string and not re.match(r"^\d{4}-\d{2}-\d{2}", l.this)}


def status_filters(tree) -> set[str]:
    out = set()
    for cond in tree.find_all(exp.EQ, exp.NEQ, exp.In, exp.Is):
        col = cond.find(exp.Column)
        if col is not None and col.name in ("status", "active", "annulled", "dish_status", "sellable"):
            out.add(f"{col.name}:{type(cond).__name__}:{cond.sql()[-30:]}")
    return out


def joins(tree) -> Counter:
    c = Counter()
    for j in tree.find_all(exp.Join):
        c[(j.args.get("side") or "INNER").upper()] += 1
    return c


def features(tree) -> dict:
    sel = tree if isinstance(tree, exp.Select) else tree.find(exp.Select)
    return {
        "tables": sorted({t.name for t in tree.find_all(exp.Table)}),
        "joins": joins(tree),
        "coalesce": tree.find(exp.Coalesce) is not None,
        "distinct": tree.find(exp.Distinct) is not None or any(isinstance(a.this, exp.Distinct) for a in tree.find_all(exp.Count)),
        "group": bool(sel and sel.args.get("group")),
        "having": tree.find(exp.Having) is not None,
        "order": tree.find(exp.Order) is not None,
        "limit": (sel.args.get("limit").expression.sql() if sel is not None and sel.args.get("limit") else None),
        "aggs": sorted({type(a).__name__ for a in tree.find_all(exp.AggFunc)}),
        "literals": literals(tree),
        "status": status_filters(tree),
        "le_end_on_timestamp": any(isinstance(c, exp.LTE) and (col := c.find(exp.Column)) is not None and col.name in TIMESTAMP_COLS
                                   for c in tree.find_all(exp.LTE)),
        "count_star": any(isinstance(a.this, exp.Star) for a in tree.find_all(exp.Count)),
        "group_cols": sorted({c.name for g in ([sel.args["group"]] if sel is not None and sel.args.get("group") else []) for c in g.find_all(exp.Column)}),
        "date_cols": sorted({c.name for cmp in tree.find_all(exp.GTE, exp.GT) for c in cmp.find_all(exp.Column) if c.name in TIMESTAMP_COLS | {"issued_at", "entry_date"}}),
        "agg_of_expr": any(isinstance(a.this, (exp.Sub, exp.Add)) for a in tree.find_all(exp.Sum)),
    }


def categorize(pred: dict, gold: dict) -> list[str]:
    cats = []
    if set(gold["literals"]) - set(pred["literals"]):
        cats.append("filtro (estado/valor) ausente")
    if set(pred["literals"]) - set(gold["literals"]):
        cats.append("filtro (estado/valor) añadido")
    if pred["tables"] != gold["tables"]:
        cats.append("relaciones: tablas distintas")
    elif pred["joins"] != gold["joins"]:
        cats.append("JOIN interno frente a externo")
    if gold["coalesce"] and not pred["coalesce"]:
        cats.append("NULL frente a cero (sin COALESCE)")
    if gold["distinct"] != pred["distinct"]:
        cats.append("DISTINCT / cardinalidad")
    if gold["group"] != pred["group"] or gold["having"] != pred["having"]:
        cats.append("GROUP BY / HAVING")
    if gold["aggs"] != pred["aggs"] or gold["count_star"] != pred["count_star"]:
        cats.append("agregación distinta")
    if gold["order"] != pred["order"] or (gold["limit"] or "") != (pred["limit"] or "") and (gold["limit"] in ("1", "3", "5") or pred["limit"] in ("1", "3", "5")):
        cats.append("orden / límite / empates")
    if pred["le_end_on_timestamp"] and not gold["le_end_on_timestamp"]:
        cats.append("período: fin incluido en columna timestamp")
    if gold["group"] and pred["group"] and any(c == "id" or c.endswith("_id") for c in gold["group_cols"]) and not any(
            c == "id" or c.endswith("_id") for c in pred["group_cols"]):
        cats.append("GROUP BY por nombre no único (sin clave de la entidad)")
    if pred["date_cols"] and gold["date_cols"] and pred["date_cols"] != gold["date_cols"]:
        cats.append("período: columna temporal distinta")
    if pred["agg_of_expr"] != gold["agg_of_expr"]:
        cats.append("NULL en expresión agregada (SUM(a − b) frente a SUM(a) − SUM(b))")
    return cats or ["otra (valores en estados no cubiertos)"]


def main() -> int:
    ts = {c["id"]: c for c in json.loads((RUN / "metricas_ts.json").read_text(encoding="utf-8"))["casos"]}
    ex = {c["id"]: c for c in json.loads((RUN / "comparacion_350.json").read_text(encoding="utf-8"))["casos"]}
    gold = {c["id"]: c["sql_gold"] for c in json.loads((RUN / "gold_350.json").read_text(encoding="utf-8"))["casos"]}
    res = {json.loads(l)["id"]: json.loads(l) for l in (RUN / "resultados_350.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    gap = [i for i in ex if ex[i]["estado_comparacion"] == "CORRECTO" and ts[i]["estado"] != "PASA"]
    per_case, counts, solo = {}, Counter(), Counter()
    for i in gap:
        pg = res[i].get("ejecuciones_pg") or []
        p, g = parse(pg[-1]["sql"]) if pg else None, parse(gold[i])
        if p is None or g is None:
            cats = ["no analizable"]
        else:
            cats = categorize(features(p), features(g))
        per_case[i] = {"categorias": cats, "modulo": res[i]["modulo"], "ruta": res[i]["ruta"],
                       "instancias": f'{ts[i]["instancias_superadas"]}/{ts[i]["instancias_validas"]}'}
        counts.update(cats)
        if len(cats) == 1:
            solo[cats[0]] += 1
    out = {"casos_brecha": len(gap), "categorias": counts.most_common(), "categoria_unica": solo.most_common(),
           "por_ruta": Counter(v["ruta"] for v in per_case.values()), "por_modulo": Counter(v["modulo"] for v in per_case.values()),
           "detalle": per_case}
    (HERE / "brecha_ex_ts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    print("casos", len(gap)); print("categorías (un caso puede tener varias):", counts.most_common())
    print("con una sola categoría:", solo.most_common()); print("rutas", out["por_ruta"], "módulos", out["por_modulo"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
