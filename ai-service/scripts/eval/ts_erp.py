"""Test Suite Accuracy del benchmark ERP (adaptación a PostgreSQL de Zhong, Yu y Klein, EMNLP 2020).

NO es la TS oficial de Spider (SQLite, suites publicadas): es una TS propia del benchmark ERP con la misma lógica,
adaptada de modeloQLoRA/src/evaluation/ts_local_v21.py:
  1. Bases aleatorias (fuzzing) por consulta Gold, generadas solo desde el esquema de la réplica y las constantes del
     Gold (fechas ±1 día, números, cadenas, etiquetas enum): integridad referencial, NULL en columnas anulables,
     varias filas hijas por padre (duplicados) y tablas vacías.
  2. Consultas vecinas = mutantes del Gold (mismas categorías que typed_mutants: BORDE, PREDICADO, JOIN, NULL,
     EXISTS, AGREGADO, ORDEN, LIMIT); no dependen de ninguna predicción.
  3. Destilación voraz: réplica original del benchmark + bases que distinguen más mutantes aún no distinguidos
     (máx. MAX_SELECTED) + EXTRA_NONEMPTY bases con Gold no vacío.
  4. Se descartan bases donde el Gold falla o cuyo resultado cambia al recargar las filas en orden inverso.
  5. build congela la suite (SHA-256) SIN leer predicciones; evaluate verifica el hash y ejecuta las predicciones ya
     guardadas: TS=1 solo si la predicción coincide con el Gold en TODAS las instancias válidas (compare() de EX).
Todo ocurre en el PostgreSQL embebido aislado (replica_pg.py); nunca en Neon.

    ts_erp.py build    --dir <dir> [--ids TEST-001,TEST-002]     (piloto con --ids y --salida-suite distinta)
    ts_erp.py evaluate --dir <dir> --resultados resultados_350.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import psycopg
import sqlglot
from psycopg import sql as S
from sqlglot import exp

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comparar_modelo_r_60 import compare, gold_dicts  # noqa: E402
from replica_pg import create_db, db_uri, run_ro  # noqa: E402

N_RANDOM, MAX_SELECTED, EXTRA_NONEMPTY = 60, 10, 2
SEED = os.environ.get("TS_ERP_SEED", "ts_erp_v17")  # semilla de las bases aleatorias (por defecto, la del benchmark de 350)
DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}:\d{2}))?$")
WORK_DB = "ts_trabajo"


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# --------------------------------------------------------------------------- esquema
class Col:
    def __init__(self, c: dict, enums: dict, pk: bool):
        self.name, self.pk, self.nullable = c["nombre"], pk, c["nullable"]
        t = c["tipo"].lower()
        self.enum = enums.get(c["udt"])
        self.max_len = int(m.group(1)) if (m := re.search(r"character varying\((\d+)\)", t)) else None
        m = re.match(r"numeric\((\d+),(\d+)\)", t)
        self.max_abs = Decimal(10) ** (int(m.group(1)) - int(m.group(2))) if m else Decimal(10 ** 6)
        self.kind = ("enum" if self.enum else "boolean" if t == "boolean" else "timestamp" if t.startswith("timestamp")
                     else "date" if t == "date" else "int" if t in ("integer", "bigint", "smallint") else
                     "num" if t.startswith(("numeric", "double", "real")) else "text")


def load_schema(replica: dict):
    tables = {t: {c["nombre"]: Col(c, replica["enums"], c["nombre"] in s["pk"]) for c in s["columnas"]}
              for t, s in replica["tablas"].items()}
    fks = [(f["tabla"], f["columna"], f["ref_tabla"], f["ref_columna"]) for f in replica["fks"]]
    return tables, fks


def topo_order(tables, fks):
    deps = {t: {rt for (tt, _, rt, _) in fks if tt == t and rt != t} for t in tables}
    out, done = [], set()
    while len(out) < len(tables):
        ready = sorted(t for t in tables if t not in done and deps[t] <= done)
        if not ready:  # ciclo: se rompe por orden alfabético
            ready = [sorted(t for t in tables if t not in done)[0]]
        for t in ready:
            out.append(t)
            done.add(t)
    return out


def tables_of(sql: str) -> set[str]:
    return {t.name for t in sqlglot.parse_one(sql, read="postgres").find_all(exp.Table)}


def needed_tables(gold: str, tables, fks) -> set:
    need = {t for t in tables_of(gold) if t in tables}
    changed = True
    while changed:
        changed = False
        for (t, c, rt, _) in fks:
            if t in need and rt not in need and not tables[t][c].nullable:
                need.add(rt)
                changed = True
    return need


# --------------------------------------------------------------------------- fuzzing
def gold_pools(sql: str) -> dict:
    ast = sqlglot.parse_one(sql, read="postgres")
    dates, nums, strs = set(), set(), set()
    for lit in ast.find_all(exp.Literal):
        v = str(lit.this)
        m = DATE_RE.match(v) if lit.is_string else None
        if m:
            d = date.fromisoformat(m.group(1))
            dates |= {d, d - timedelta(days=1), d + timedelta(days=1)}
        elif lit.is_string:
            strs.add(v)
        else:
            try:
                n = Decimal(v)
                nums |= {n, n + 1, n - 1, n + Decimal("0.01")} if n == n.to_integral() else {n, n + Decimal("0.01")}
            except Exception:  # noqa: BLE001
                pass
    if not dates:
        dates = {date(2026, 1, 1) + timedelta(days=30 * i) for i in range(12)}
    return {"dates": sorted(dates), "nums": sorted(nums), "strs": sorted(strs)}


def _value(col: Col, rng: random.Random, pools: dict):
    k = col.kind
    if k == "enum":
        lit = [s for s in pools["strs"] if s in col.enum]
        return rng.choice(lit) if lit and rng.random() < 0.6 else rng.choice(col.enum)
    if k == "boolean":
        return rng.random() < 0.7
    if k in ("date", "timestamp"):
        if rng.random() < 0.7:
            d = rng.choice(pools["dates"])
        else:
            lo, hi = pools["dates"][0] - timedelta(days=40), pools["dates"][-1] + timedelta(days=40)
            d = lo + timedelta(days=rng.randrange((hi - lo).days + 1))
        if k == "date":
            return d.isoformat()
        return f"{d.isoformat()} {rng.choice(['00:00:00', '09:15:00', '12:30:00', '23:59:59'])}"
    if k == "int":
        cands = [int(n) for n in pools["nums"] if n == n.to_integral() and abs(n) < 10_000] + [0, 1, 2, 3, 5, 10]
        return rng.choice(cands)
    if k == "num":
        cands = [n for n in pools["nums"] if abs(n) < col.max_abs] + [Decimal(x) for x in
                                                                     ("0", "10.00", "25.50", "40.00", "100.00", "150.75")]
        return str(rng.choice(cands))
    m = col.max_len or 40
    cands = [s for s in pools["strs"] if len(s) <= m] + ["A", "B", "x1"]
    return rng.choice(cands)[:m]


def gen_db(tables, fks, needed: set, pools: dict, rng: random.Random) -> dict:
    fk_of = {(t, c): (rt, rc) for (t, c, rt, rc) in fks}
    data = {t: [] for t in tables}
    for t in topo_order(tables, fks):
        if t not in needed:
            continue
        n = rng.choice([0, 1, 2, 3, 3, 4, 5, 6, 8])
        for i in range(1, n + 1):
            row = {}
            for c in tables[t].values():
                if c.pk:
                    row[c.name] = i
                    continue
                if (t, c.name) in fk_of:
                    rt, rc = fk_of[(t, c.name)]
                    parents = [r[rc] for r in data[rt]]
                    if c.nullable and (not parents or rng.random() < 0.2):
                        row[c.name] = None
                    elif not parents:
                        row = None
                        break
                    else:  # sesgo al primer padre: varias filas hijas por padre (duplicados)
                        row[c.name] = parents[0] if rng.random() < 0.4 else rng.choice(parents)
                    continue
                if c.nullable and rng.random() < 0.15:
                    row[c.name] = None
                    continue
                row[c.name] = _value(c, rng, pools)
            if row is not None:
                data[t].append(row)
    return {t: rows for t, rows in data.items() if rows}


# --------------------------------------------------------------------------- mutantes (categorías de typed_mutants)
def _top_select(ast):
    return ast if isinstance(ast, exp.Select) else ast.find(exp.Select)


def mutants(sql: str) -> list[dict]:
    base = sqlglot.parse_one(sql, read="postgres")
    seen, out = {base.sql(dialect="postgres")}, []

    def emit(cat, ast):
        s = ast.sql(dialect="postgres")
        if s not in seen:
            seen.add(s)
            out.append({"categoria": cat, "sql": s})

    swaps = {exp.GTE: exp.GT, exp.GT: exp.GTE, exp.LT: exp.LTE, exp.LTE: exp.LT}
    for i, _ in enumerate(list(base.find_all(*swaps))):
        m = base.copy()
        t = list(m.find_all(*swaps))[i]
        t.replace(swaps[type(t)](this=t.this.copy(), expression=t.expression.copy()))
        emit("BORDE", m)
    for sel_i, sel in enumerate(list(base.find_all(exp.Select))):
        for key in ("where", "having"):
            cl = sel.args.get(key)
            if cl is None:
                continue
            parts = []

            def flat(n):
                if isinstance(n, exp.And):
                    flat(n.this)
                    flat(n.expression)
                else:
                    parts.append(n)
            flat(cl.this)
            for j in range(len(parts)):
                m = base.copy()
                ms = list(m.find_all(exp.Select))[sel_i]
                rest = [p.copy() for k, p in enumerate(parts) if k != j]
                if rest:
                    cond = rest[0]
                    for r in rest[1:]:
                        cond = exp.And(this=cond, expression=r)
                    ms.args[key].set("this", cond)
                else:
                    ms.set(key, None)
                emit("PREDICADO", m)
    for i, j in enumerate(list(base.find_all(exp.Join))):
        if j.args.get("on") is None:
            continue
        m = base.copy()
        jj = list(m.find_all(exp.Join))[i]
        jj.set("side", None if (jj.args.get("side") or "").upper() == "LEFT" else "LEFT")
        emit("JOIN", m)
    for i, _ in enumerate(list(base.find_all(exp.Coalesce))):
        m = base.copy()
        c = list(m.find_all(exp.Coalesce))[i]
        c.replace(c.this.copy())
        emit("NULL", m)
    for cls, cat in ((exp.Is, "NULL"), (exp.Exists, "EXISTS")):
        for i, _ in enumerate(list(base.find_all(cls))):
            m = base.copy()
            t = list(m.find_all(cls))[i]
            if isinstance(t.parent, exp.Not):
                t.parent.replace(t.copy())
            else:
                t.replace(exp.Not(this=t.copy()))
            emit(cat, m)
    for i, _ in enumerate(list(base.find_all(exp.Sum))):
        m = base.copy()
        s = list(m.find_all(exp.Sum))[i]
        s.replace(exp.Avg(this=s.this.copy()))
        emit("AGREGADO", m)
    for i, c in enumerate(list(base.find_all(exp.Count))):
        if isinstance(c.this, exp.Distinct):
            m = base.copy()
            cc = list(m.find_all(exp.Count))[i]
            cc.set("this", cc.this.expressions[0].copy())
            emit("AGREGADO", m)
    sel = _top_select(base)
    if sel is not None and sel.args.get("order") is not None:
        m = base.copy()
        k = _top_select(m).args["order"].expressions[0]
        k.set("desc", not bool(k.args.get("desc")))
        emit("ORDEN", m)
    lim = sel.args.get("limit") if sel is not None else None
    if lim is not None:
        m = base.copy()
        ml = _top_select(m).args["limit"]
        val = ml.args.get("expression")
        if isinstance(val, exp.Literal) and val.is_int:
            ml.set("expression", exp.Literal.number(int(val.this) + 1))
            emit("LIMIT", m)
    return out


# --------------------------------------------------------------------------- ejecución en la base de trabajo
class Work:
    def __init__(self, replica: dict, tables):
        self.replica, self.tables = replica, tables
        create_db(WORK_DB, replica, {}, with_fk=False)
        self.conn = psycopg.connect(db_uri(WORK_DB), autocommit=True)

    def load(self, data: dict, reverse: bool = False):
        c = self.conn
        c.execute("TRUNCATE " + ", ".join(f'"{t}"' for t in self.tables))
        for t, rows in data.items():
            if not rows:
                continue
            names = list(self.tables[t])
            vals = [[r.get(n) for n in names] for r in (reversed(rows) if reverse else rows)]
            with c.cursor() as cur:
                cur.executemany(S.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    S.Identifier(t), S.SQL(", ").join(map(S.Identifier, names)),
                    S.SQL(", ").join(S.Placeholder() * len(names))), vals)

    def query(self, sql: str):
        self.conn.autocommit = False
        try:
            return run_ro(self.conn, sql, 5000), None
        except psycopg.Error as e:
            self.conn.rollback()
            return None, e.sqlstate or type(e).__name__
        finally:
            self.conn.autocommit = True


def same(gold_res, other_res, gold_sql) -> bool:
    gcols, grows = gold_res
    ocols, orows = other_res
    return compare(gold_dicts(gcols, grows), ocols, orows, gold_sql)[0] == "CORRECTO"


def replica_data(replica: dict) -> dict:
    from replica_pg import dec
    out = {}
    for t, s in replica["tablas"].items():
        names = [c["nombre"] for c in s["columnas"]]
        out[t] = [dict(zip(names, [dec(v) for v in r])) for r in s["filas"]]
    return out


def build_case(w: Work, case: dict, fks, original: dict) -> tuple[dict, list[dict]]:
    gold = case["sql_gold"]
    muts = mutants(gold)
    sens = any(s.args.get("order") or s.args.get("limit") for s in sqlglot.parse_one(gold, read="postgres").find_all(exp.Select))

    def probe(data):
        w.load(data)
        g, err = w.query(gold)
        if err:
            return {"invalida": err}
        kills = set()
        for i, m in enumerate(muts):
            r, e = w.query(m["sql"])
            if e or not same(g, r, gold):
                kills.add(i)
        amb = False
        if sens:
            w.load(data, reverse=True)
            g2, e2 = w.query(gold)
            amb = bool(e2) or not same(g, g2, gold)
        return {"kills": kills, "filas_gold": len(g[1]), "ambigua": amb}

    suite, killed = [], set()
    pr = probe(original)
    suite.append({"origen": "replica_benchmark", "datos": None, "filas_gold": pr.get("filas_gold"),
                  "invalida": pr.get("invalida") or ("orden_ambiguo" if pr.get("ambigua") else None)})
    if not suite[0]["invalida"]:
        killed |= pr["kills"]
    by_original = len(killed)
    pools, need = gold_pools(gold), needed_tables(gold, w.tables, fks)
    cands, invalid, ambiguous = [], 0, 0
    for k in range(N_RANDOM):
        data = gen_db(w.tables, fks, need, pools, random.Random(f"{SEED}:{case['id']}:{k}"))
        pr = probe(data)
        if "invalida" in pr:
            invalid += 1
            continue
        if pr["ambigua"]:
            ambiguous += 1
            continue
        cands.append((k, data, pr))
    chosen = []
    while len(chosen) < MAX_SELECTED:
        best = max(cands, key=lambda c: (len(c[2]["kills"] - killed), c[2]["filas_gold"] > 0, -c[0]), default=None)
        if best is None or not best[2]["kills"] - killed:
            break
        chosen.append(best)
        killed |= best[2]["kills"]
        cands.remove(best)
    extra = [c for c in cands if c[2]["filas_gold"] > 0][:EXTRA_NONEMPTY]
    for k, data, pr in chosen + extra:
        suite.append({"origen": "sintetico", "semilla": f"{SEED}:{case['id']}:{k}", "datos": data,
                      "filas_gold": pr["filas_gold"], "invalida": None,
                      "motivo": "distingue mutantes" if any(k == c[0] for c in chosen) else "Gold no vacío"})
    valid = [s for s in suite if not s["invalida"]]
    info = {"mutantes": len(muts), "mutantes_por_categoria": dict(Counter(m["categoria"] for m in muts)),
            "distinguidos_replica": by_original, "distinguidos_suite": len(killed),
            "no_distinguidos": [muts[i]["categoria"] for i in range(len(muts)) if i not in killed],
            "bases_aleatorias": N_RANDOM, "bases_invalidas_gold_falla": invalid, "bases_orden_ambiguo": ambiguous,
            "instancias": len(suite), "instancias_validas": len(valid),
            "instancias_gold_no_vacio": sum(1 for s in valid if s["filas_gold"]),
            "evaluable": bool(valid) and any(s["filas_gold"] for s in valid)}
    return info, suite


def step_build(d: pathlib.Path, ids: list[str] | None, out_name: str) -> int:
    out = d / out_name
    if out.exists():
        raise SystemExit(f"{out.name} ya existe (suite congelada): no se sobrescribe")
    bench = json.loads((d / "benchmark_congelado.json").read_text(encoding="utf-8"))["casos"]
    replica = json.loads((d / "replica_neon.json").read_text(encoding="utf-8"))
    tables, fks = load_schema(replica)
    original = {t: rows for t, rows in replica_data(replica).items()}
    w = Work(replica, tables)
    suites, info = {}, {}
    for c in bench:
        if ids and c["id"] not in ids:
            continue
        info[c["id"]], suites[c["id"]] = build_case(w, c, fks, original)
        i = info[c["id"]]
        print(c["id"], {k: i[k] for k in ("mutantes", "distinguidos_suite", "instancias_validas", "instancias_gold_no_vacio")},
              flush=True)
    doc = {"metrica": "TS del benchmark ERP (adaptación PostgreSQL de Zhong et al. 2020; no es la TS oficial de Spider)",
           "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "parametros": {"bases_aleatorias_por_caso": N_RANDOM, "max_sinteticas_seleccionadas": MAX_SELECTED,
                          "extra_gold_no_vacio": EXTRA_NONEMPTY, "semilla": SEED},
           "predicciones_leidas_al_construir": False,
           "benchmark_sha256": sha(d / "benchmark_congelado.json"), "replica_sha256": sha(d / "replica_neon.json"),
           "generador_sha256": sha(pathlib.Path(__file__)), "suites": suites, "cobertura": info}
    with out.open("x", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, default=str)
    man = d / (out.stem + ".sha256")
    man.write_text(sha(out) + "  " + out.name + "\n", encoding="utf-8")
    print(f"[TS] suite congelada {out.name} sha256 {sha(out)[:16]} ({len(suites)} casos)")
    return 0


def step_evaluate(d: pathlib.Path, resultados: str, suite_name: str, out_name: str, preds_file: str | None) -> int:
    sp = d / suite_name
    expected = (d / (sp.stem + ".sha256")).read_text(encoding="utf-8").split()[0]
    if sha(sp) != expected:
        raise SystemExit("La suite no coincide con su hash congelado")
    doc = json.loads(sp.read_text(encoding="utf-8"))
    bench = {c["id"]: c for c in json.loads((d / "benchmark_congelado.json").read_text(encoding="utf-8"))["casos"]}
    replica = json.loads((d / "replica_neon.json").read_text(encoding="utf-8"))
    tables, fks = load_schema(replica)
    original = replica_data(replica)
    if preds_file:  # predicciones alternativas (p. ej. controles del piloto): {id: sql}
        preds = json.loads((d / preds_file).read_text(encoding="utf-8"))
    else:
        preds = {}
        for line in (d / resultados).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                ex = r.get("ejecuciones_pg") or []
                preds[r["id"]] = ex[-1]["sql"] if ex else None
    w = Work(replica, tables)
    casos = []
    for cid, suite in doc["suites"].items():
        b, cov, pred = bench[cid], doc["cobertura"][cid], preds.get(cid)
        gold = b["sql_gold"]
        item = {"id": cid, "modulo": b["modulo"], "dificultad": b["dificultad"], "instancias_validas": cov["instancias_validas"],
                "mutantes": cov["mutantes"], "mutantes_distinguidos": cov["distinguidos_suite"]}
        if not cov["evaluable"]:
            item.update(estado="NO_EVALUABLE", motivo="sin instancias válidas con Gold no vacío")
        elif pred is None:
            item.update(estado="FALLA", motivo="Modelo R no produjo SQL ejecutado (error del sistema)", instancias_superadas=0)
        else:
            passed, detail = 0, []
            for inst in suite:
                if inst["invalida"]:
                    continue
                w.load(original if inst["origen"] == "replica_benchmark" else inst["datos"])
                g, eg = w.query(gold)
                p, ep = w.query(pred)
                ok = eg is None and ep is None and same(g, p, gold)
                passed += ok
                detail.append({"origen": inst["origen"], "semilla": inst.get("semilla"), "ok": ok, "error_pred": ep})
            n = sum(1 for i in suite if not i["invalida"])
            item.update(estado="PASA" if passed == n else "FALLA", instancias_superadas=passed, detalle=detail,
                        falla_en_replica=not detail[0]["ok"] if detail and detail[0]["origen"] == "replica_benchmark" else None)
        casos.append(item)
        print(cid, item["estado"], f"{item.get('instancias_superadas', '-')}/{item['instancias_validas']}", flush=True)
    cnt = Counter(c["estado"] for c in casos)
    evaluables = [c for c in casos if c["estado"] != "NO_EVALUABLE"]

    def agg(field):
        res = {}
        for k in sorted({c[field] for c in casos}):
            g = [c for c in casos if c[field] == k]
            ev = [c for c in g if c["estado"] != "NO_EVALUABLE"]
            res[k] = {"n": len(g), "evaluables": len(ev), "pasan": sum(c["estado"] == "PASA" for c in g),
                      "TS_evaluables": round(sum(c["estado"] == "PASA" for c in g) / len(ev), 4) if ev else None}
        return res
    out = {"metrica": doc["metrica"], "suite": suite_name, "suite_sha256": expected, "parametros": doc["parametros"],
           "formula": "TS = casos que PASAN (coinciden con el Gold en todas las instancias válidas) / casos evaluables; "
                      "también se informa sobre el total",
           "total": len(casos), "PASA": cnt["PASA"], "FALLA": cnt["FALLA"], "NO_EVALUABLE": cnt["NO_EVALUABLE"],
           "TS_evaluables": round(cnt["PASA"] / len(evaluables), 4) if evaluables else None,
           "TS_sobre_total": round(cnt["PASA"] / len(casos), 4) if casos else None,
           "instancias_validas_total": sum(c["instancias_validas"] for c in casos),
           "instancias_por_caso": {"min": min(c["instancias_validas"] for c in casos),
                                   "max": max(c["instancias_validas"] for c in casos),
                                   "media": round(sum(c["instancias_validas"] for c in casos) / len(casos), 2)},
           "por_modulo": agg("modulo"), "por_dificultad": agg("dificultad"), "casos": casos}
    (d / out_name).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[TS] PASA {cnt['PASA']} · FALLA {cnt['FALLA']} · NO_EVALUABLE {cnt['NO_EVALUABLE']} · "
          f"TS (evaluables) {out['TS_evaluables']} · TS (total) {out['TS_sobre_total']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paso", choices=("build", "evaluate"))
    ap.add_argument("--dir", type=pathlib.Path, required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--suite", default="ts_suite.json")
    ap.add_argument("--resultados", default="resultados_350.jsonl")
    ap.add_argument("--predicciones", default=None, help="JSON {id: sql} alternativo (controles del piloto)")
    ap.add_argument("--salida", default="metricas_ts.json")
    a = ap.parse_args()
    ids = [x for x in a.ids.split(",") if x] or None
    if a.paso == "build":
        return step_build(a.dir, ids, a.suite)
    return step_evaluate(a.dir, a.resultados, a.suite, a.salida, a.predicciones)


if __name__ == "__main__":
    sys.exit(main())
