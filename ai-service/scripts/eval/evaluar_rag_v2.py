"""Evaluación de la generación SQL con distintos contextos RAG (optimización RAG v2) sobre eval/modelo_r_rag_v2.

Lee los resultados del lote (``ejecutar_modelo_r_60.py``), la bitácora de trazas (``AI_TRACE_FILE``: ruta, tokens y
composición del prompt) y las referencias (columnas y filas completas). No conecta con ninguna base de datos.

Por caso, con el ÚLTIMO SQL ejecutado en PostgreSQL:
- ``ex``: criterio EX del benchmark (``comparar_modelo_r_60.compare``: multiconjunto de filas, orden si el Gold lo fija).
- ``ex_tol``: igual, con tolerancia numérica de 0,01 (o 0,01 %) y fechas/horas comparadas por día (promedios sin ROUND).
- ``columnas_ok``: mismo número de columnas que la referencia; ``columnas_extra``: cuántas de más.
- ``contenido``: las filas de referencia aparecen al proyectar columnas del resultado (diagnóstico).
- ``tablas_ok``: el SQL usa exactamente las tablas de la referencia (JOIN); ``tablas_faltan``.
- ``filtros_ok``: los literales de filtro de la referencia (estados, tipos, fechas de inicio) aparecen en el SQL.
- ``agregacion_ok``: mismas funciones de agregación en la proyección principal (COUNT/SUM/AVG/MIN/MAX).
- rechazos, reintentos, latencia, tokens del prompt de XiYanSQL, contexto usado y fidelidad del texto.

    python evaluar_rag_v2.py --resultados <r.jsonl> --trazas <t.jsonl> --referencias <ref.json> --salida <eval.json>
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import sqlglot
from sqlglot import exp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_modelo_r_60 import compare, gold_contained, gold_dicts  # noqa: E402
from evaluar_especializado import _faithful  # noqa: E402

AGGS = (exp.Count, exp.Sum, exp.Avg, exp.Min, exp.Max)


def _num(v) -> Decimal | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError):
        return None


def _day(v) -> str | None:
    if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}", v):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00").replace(" ", "T")).date().isoformat()
        except ValueError:
            return v[:10]
    return None


def _same(a, b) -> bool:
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return abs(na - nb) <= max(Decimal("0.01"), abs(nb) * Decimal("0.0001"))
    da, db = _day(a), _day(b)
    if da is not None and db is not None:
        return da == db
    return (str(a).strip().lower() if a is not None else None) == (str(b).strip().lower() if b is not None else None)


def tolerant_equal(ref_rows: list[list], rows: list[list]) -> bool:
    """Multiconjunto de filas con columnas en el mismo orden y tolerancia numérica (emparejamiento voraz)."""
    if len(ref_rows) != len(rows) or (ref_rows and len(ref_rows[0]) != len(rows[0])):
        return False
    pending = list(rows)
    for r in ref_rows:
        match = next((i for i, m in enumerate(pending) if all(_same(x, y) for x, y in zip(m, r))), None)
        if match is None:
            return False
        pending.pop(match)
    return True


def _parse(sql: str | None):
    if not sql:
        return None
    try:
        return sqlglot.parse_one(sql, read="postgres")
    except Exception:
        return None


def tables_of(tree) -> set[str]:
    ctes = {c.alias_or_name for c in tree.find_all(exp.CTE)} if tree is not None else set()
    return {t.name for t in tree.find_all(exp.Table) if t.name not in ctes} if tree is not None else set()


def filter_literals(tree) -> set[str]:
    """Literales de texto en WHERE/HAVING/ON (estados, tipos, fechas: solo AAAA-MM-DD de inicio de rango)."""
    out = set()
    if tree is None:
        return out
    for node in tree.find_all(exp.Where, exp.Having, exp.Join):
        for lit in node.find_all(exp.Literal):
            if lit.is_string:
                v = lit.this.strip()
                out.add(v[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", v) else v.lower())
        for b in node.find_all(exp.Boolean):
            out.add(str(b.this).lower())
    return out


def date_starts(literals: set[str]) -> set[str]:
    return {v for v in literals if re.match(r"^\d{4}-\d{2}-\d{2}$", v)}


def top_aggregates(tree) -> Counter:
    if tree is None:
        return Counter()
    select = tree if isinstance(tree, exp.Select) else tree.find(exp.Select)
    if select is None:
        return Counter()
    names = Counter()
    for e in select.expressions:
        for a in e.find_all(*AGGS):
            names[type(a).__name__.upper()] += 1
    return names


def evaluate_case(ref: dict, res: dict, trace: dict | None) -> dict:
    pg = res.get("ejecuciones_pg") or []
    last = pg[-1] if pg else None
    item = {"id": ref["id"], "modulo": ref["modulo"], "ruta": res.get("ruta"), "estado": res.get("estado"),
            "reintento": res.get("reintento"), "ms": res.get("duracion_cliente_ms")}
    codes = [s.get("codigo") for s in (res.get("etapas") or []) if s.get("codigo")]
    item["codigos"] = codes
    item["interpretacion_grabada"] = any(s.get("etapa") == "interpretacion" and s.get("codigo") == "CACHE_HIT"
                                         for s in (res.get("etapas") or []))
    ref_tree, sql = _parse(ref["sql_referencia"]), (last or {}).get("sql") or res.get("sql_validado")
    tree = _parse(sql)
    if last is None:
        item.update(ex=False, ex_tol=False, ex_perm=False, columnas_ok=False, columnas_extra=None, contenido=False, ejecutado=False)
    else:
        status, notes, _checks = compare(gold_dicts(ref["columnas"], ref["filas"]), last["columnas"], last["filas"],
                                         ref["sql_referencia"])
        item["ex"] = status == "CORRECTO"
        item["ex_tol"] = item["ex"] or tolerant_equal(ref["filas"], last["filas"])
        # Mismos valores con las columnas en otro orden (EX estricto lo cuenta como fallo; se informa aparte).
        item["ex_perm"] = item["ex_tol"] or (len(last["columnas"]) == len(ref["columnas"]) and any(
            tolerant_equal(ref["filas"], [[r[i] for i in perm] for r in last["filas"]])
            for perm in itertools.permutations(range(len(ref["columnas"])))) if len(ref["columnas"]) <= 4 else False)
        item["columnas_ok"] = len(last["columnas"]) == len(ref["columnas"])
        item["columnas_extra"] = len(last["columnas"]) - len(ref["columnas"])
        item["contenido"] = item["ex_tol"] or gold_contained(gold_dicts(ref["columnas"], ref["filas"]), last["filas"])
        item["ejecutado"] = True
        item["notas"] = notes[:3]
    rt, mt = tables_of(ref_tree), tables_of(tree)
    item["tablas_ok"] = bool(tree is not None) and rt == mt
    item["tablas_faltan"] = sorted(rt - mt) if tree is not None else sorted(rt)
    rl, ml = filter_literals(ref_tree), filter_literals(tree)
    dates = date_starts(rl)  # del rango solo se exige el inicio: el fin puede escribirse como < día siguiente o <= último día
    required = (rl - dates) | ({min(dates)} if dates else set())
    item["filtros_ok"] = bool(tree is not None) and required <= ml
    item["agregacion_ok"] = bool(tree is not None) and set(top_aggregates(ref_tree)) == set(top_aggregates(tree))
    item["fiel"] = _faithful(res.get("respuesta_texto") or "", res.get("cifras") or [], ref["pregunta"]) \
        if res.get("estado") == "respondida" else None
    if ref.get("claves"):
        # Cifras clave (casos compuestos): cada valor de referencia aparece entre las cifras verificadas de la respuesta.
        figures = [f.get("valor") for f in (res.get("cifras") or [])]
        item["cifras_ok"] = res.get("estado") == "respondida" and all(
            any(_same(v, ref_value) for v in figures) for ref_value in ref["claves"].values() if ref_value is not None)
    item["tipo"] = ref.get("tipo")
    item["conocimiento_ids"] = ((trace or {}).get("conocimiento_interprete") or {}).get("ids", [])
    item["consulta"] = (trace or {}).get("consulta")
    prompt = (trace or {}).get("prompt_sql") or {}
    tokens = (trace or {}).get("tokens_sql") or {}
    item["tokens_prompt"] = tokens.get("prompt")
    item["caracteres_prompt"] = (prompt.get("caracteres") or {})
    item["contexto_usado"] = prompt.get("contexto_usado", [])
    item["contexto_recortado"] = prompt.get("contexto_recortado", [])
    item["seleccion_ms"] = prompt.get("seleccion_ms")
    return item


def _rate(items: list[dict], key: str) -> dict:
    vals = [i[key] for i in items if i.get(key) is not None]
    return {"n": len(vals), "ok": sum(bool(v) for v in vals), "pct": round(100 * sum(bool(v) for v in vals) / len(vals), 1) if vals else None}


def summarize(items: list[dict]) -> dict:
    ms = sorted(i["ms"] for i in items if i.get("ms"))
    tok = sorted(i["tokens_prompt"] for i in items if i.get("tokens_prompt"))
    out = {k: _rate(items, k) for k in ("ex", "ex_tol", "ex_perm", "cifras_ok", "columnas_ok", "contenido", "tablas_ok", "filtros_ok", "agregacion_ok", "fiel")}
    out["rechazados"] = sum(1 for i in items if not i.get("ejecutado"))
    out["reintentos"] = sum(1 for i in items if i.get("reintento"))
    out["columnas_extra_media"] = round(statistics.mean([i["columnas_extra"] for i in items if i.get("columnas_extra") is not None] or [0]), 2)
    out["latencia_ms"] = {"p50": ms[len(ms) // 2] if ms else None, "p95": ms[max(0, int(len(ms) * 0.95) - 1)] if ms else None}
    out["tokens_prompt"] = {"media": round(statistics.mean(tok)) if tok else None, "max": max(tok) if tok else None}
    out["prompt_too_long"] = sum(1 for i in items if "PROMPT_TOO_LONG" in (i.get("codigos") or []))
    out["rutas"] = dict(Counter(i.get("ruta") for i in items))
    out["interpretacion_grabada"] = sum(1 for i in items if i.get("interpretacion_grabada"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultados", required=True, type=Path)
    ap.add_argument("--trazas", required=True, type=Path)
    ap.add_argument("--referencias", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    a = ap.parse_args()
    refs = {r["id"]: r for r in json.loads(a.referencias.read_text(encoding="utf-8"))}
    results = {}
    for line in a.resultados.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            results[r["id"]] = r
    traces = {}
    if a.trazas.exists():
        for line in a.trazas.read_text(encoding="utf-8").splitlines():
            if line.strip():
                t = json.loads(line)
                traces[t["id_traza"]] = t
    items = [evaluate_case(refs[cid], results[cid], traces.get(results[cid].get("id_traza"))) for cid in refs if cid in results]
    report = {"casos": len(items), "global": summarize(items),
              "ruta_libre": summarize([i for i in items if i.get("ruta") == "ampliada"]),
              "por_tipo": {t: summarize([i for i in items if (i.get("tipo") or "-") == t]) for t in sorted({i.get("tipo") or "-" for i in items})},
              "por_modulo": {m: summarize([i for i in items if i["modulo"] == m]) for m in sorted({i["modulo"] for i in items})},
              "detalle": items}
    a.salida.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    g = report["global"]
    print(f"casos {len(items)} | EX {g['ex']['ok']}/{g['ex']['n']} | EX_tol {g['ex_tol']['ok']} | columnas {g['columnas_ok']['ok']} "
          f"| ex_perm {g['ex_perm']['ok']} | tablas {g['tablas_ok']['ok']} | filtros {g['filtros_ok']['ok']} | agregación {g['agregacion_ok']['ok']} "
          f"| rechazados {g['rechazados']} | reintentos {g['reintentos']} | tokens {g['tokens_prompt']} | p50 {g['latencia_ms']['p50']} "
          f"| rutas {g['rutas']} | grabadas {g['interpretacion_grabada']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
