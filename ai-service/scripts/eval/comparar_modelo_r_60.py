"""Compara las filas del Modelo R (resultados_60.jsonl) con las filas Gold ejecutadas en PostgreSQL por el
evaluador del compañero (origin/develop:eval/sql/results/report_groq.json). Solo lee archivos guardados.

Criterio EX (mismo núcleo que eval/sql/evaluate_agents.py::canonical_rows): multiconjunto de filas, se ignoran los
alias de columnas y el orden de filas, se conservan duplicados, los números se comparan por valor decimal. Además se
registran, sin ocultarlos: número de columnas, orden (si el Gold tiene ORDER BY y >1 fila), NULL, tipo entero vs
decimal, escala decimal y coincidencia solo permutando columnas.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import subprocess
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

REF_REPORT = "eval/sql/results/report_groq.json"
REF_RUNS = ("eval/sql/results/report_20261109_194836_990419.json", "eval/sql/results/report_20261109_202931_880794.json")
SYSTEM_VALIDATION_ERRORS = {"TEST-014", "TEST-049"}
DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?([+-]\d{2}(:?\d{2})?|Z)?$")


def git_json(ref: str, path: str):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=True).stdout
    return json.loads(out)


def canon(v):
    """Igual que _canonical_value del compañero; fechas/horas a ISO con 'T' para no penalizar el formato."""
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(Decimal(str(v)).normalize())
    if isinstance(v, str):
        if DT_RE.match(v):
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00").replace(" ", "T")).isoformat()
            except ValueError:
                return v
        try:
            return str(Decimal(v).normalize())
        except InvalidOperation:
            return v
    return str(v)


def kind(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, str):
        try:
            d = Decimal(v)
            return "int" if d == d.to_integral_value() and "." not in v and "e" not in v.lower() else "dec"
        except InvalidOperation:
            return "fecha" if DT_RE.match(v) or re.match(r"^\d{4}-\d{2}-\d{2}$", v) else "texto"
    return type(v).__name__


def scale(v):
    if isinstance(v, str) and re.match(r"^-?\d+\.\d+$", v):
        return len(v.split(".")[1])
    return 0


def has_top_order_by(sql: str) -> bool:
    depth, s = 0, sql.lower()
    for i, ch in enumerate(s):
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0 and s.startswith("order by", i):
            return True
    return False


def first_order_key(sql: str) -> tuple[str, bool] | None:
    """Primera clave del ORDER BY de nivel superior (alias sin prefijo de tabla) y si es DESC."""
    depth, s = 0, sql
    for i, ch in enumerate(s):
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0 and s.lower().startswith("order by", i):
            m = re.match(r"\s*([\w.]+)\s*(asc|desc)?", s[i + 8:], re.I)
            if m:
                return m.group(1).split(".")[-1], (m.group(2) or "").lower() == "desc"
    return None


def gold_dicts(columns: list[str], rows: list[list]) -> list[dict]:
    """Filas Gold como dicts en el orden de columnas (nombres repetidos se desambiguan sin perder valores)."""
    seen: Counter = Counter()
    names = []
    for c in columns:
        seen[c] += 1
        names.append(c if seen[c] == 1 else f"{c}__{seen[c]}")
    return [dict(zip(names, r)) for r in rows]


def gold_contained(gold_rows: list[dict], mr_rows: list[list]) -> bool:
    """Diagnóstico secundario (no cuenta para EX): ¿las filas Gold aparecen exactamente al proyectar un subconjunto
    ordenado de columnas del Modelo R, con la misma cantidad de filas?"""
    if not gold_rows or not mr_rows or len(gold_rows) != len(mr_rows):
        return False
    ncol, mcol = len(gold_rows[0]), len(mr_rows[0])
    if mcol < ncol:
        return False
    g = Counter(tuple(canon(v) for v in r.values()) for r in gold_rows)
    return any(Counter(tuple(canon(r[i]) for i in perm) for r in mr_rows) == g
               for perm in itertools.permutations(range(mcol), ncol))


# Causa revisada manualmente leyendo SQL Gold vs SQL ejecutado (mismos filtros de fecha en los 60 casos).
CAUSAS = {
    "TEST-001": "métrica distinta: cuenta comprobantes (COUNT) en vez de sumar total_amount y omite status='Issued' (pregunta ambigua: 'total de comprobantes')",
    "TEST-036": "métrica distinta: cuenta comprobantes (COUNT) en vez de sumar total_amount y omite status='Issued' (pregunta ambigua: 'total de comprobantes')",
    "TEST-010": "devuelve payment_type_id en vez del nombre del medio (sin JOIN a payment_type)",
    "TEST-013": "devuelve product_id en vez del nombre del producto (sin JOIN a product)",
    "TEST-027": "agrupa por producto y tipo con columnas pivotadas en vez de solo por tipo de ítem",
    "TEST-030": "devuelve debe y haber por separado en vez del saldo neto, con columnas extra",
    "TEST-031": "agrupa por fecha en vez de por diario (book)",
    "TEST-033": "filtra aa.code = '1' en vez de LIKE '1%' y no calcula saldo neto: sin filas",
    "TEST-053": "filtra por opened_at sin status='CLOSED' (Gold usa closed_at): devuelve una caja que el Gold excluye",
    "TEST-054": "SUM sin COALESCE: devuelve NULL donde el Gold devuelve 0 (no hay sesiones cerradas en el período)",
    "TEST-056": "JOIN erróneo cash_register.id = cash_movement.session_id (omite cash_session): sin filas",
}


def compare(gold_rows: list[dict], mr_cols: list[str], mr_rows: list[list], gold_sql: str) -> tuple[str, list[str], dict]:
    notes: list[str] = []
    g = [tuple(r.values()) for r in gold_rows]
    m = [tuple(r) for r in mr_rows]
    gc, mc = Counter(tuple(canon(x) for x in r) for r in g), Counter(tuple(canon(x) for x in r) for r in m)
    gncol = len(gold_rows[0]) if gold_rows else None
    mncol = len(mr_cols)
    checks = {"filas_pg": len(g), "filas_mr": len(m), "columnas_pg": gncol, "columnas_mr": mncol}
    if gc == mc:
        status = "CORRECTO"
        if g and has_top_order_by(gold_sql) and len(g) > 1:
            key = first_order_key(gold_sql)
            names = list(gold_rows[0].keys())
            idx = names.index(key[0]) if key and key[0] in names else None
            if idx is not None:
                gk = [canon(r[idx]) for r in g]
                if len(set(gk)) < len(gk):
                    notes.append("orden del Gold no determinado (empates en la clave ORDER BY); no se exige")
                else:
                    mk = [Decimal(canon(r[idx])) if kind(r[idx]) in ("int", "dec") else canon(r[idx]) for r in m]
                    # Semántica de PostgreSQL por defecto: ASC → NULLS LAST, DESC → NULLS FIRST.
                    nk = [(v is None, v if v is not None else 0) for v in mk]
                    if nk != sorted(nk, reverse=key[1]):
                        status = "INCORRECTO"
                        notes.append("mismas filas en distinto orden; el Gold define ORDER BY")
            elif [tuple(canon(x) for x in r) for r in g] != [tuple(canon(x) for x in r) for r in m]:
                status = "INCORRECTO"
                notes.append("mismas filas en distinto orden; el Gold define ORDER BY")
        kinds_g = [tuple(kind(x) for x in r) for r in g]
        kinds_m = [tuple(kind(x) for x in r) for r in m]
        if sorted(map(repr, kinds_g)) != sorted(map(repr, kinds_m)):
            notes.append("valores iguales con tipo distinto (entero/decimal)")
        if sorted(scale(x) for r in g for x in r) != sorted(scale(x) for r in m for x in r):
            notes.append("misma magnitud con escala decimal distinta")
        if not g:
            notes.append("ambos sin filas")
        return status, notes, checks
    # --- diagnóstico de la diferencia
    if not m and g:
        notes.append(f"Modelo R sin filas; PostgreSQL devolvió {len(g)}")
    elif m and not g:
        notes.append(f"PostgreSQL sin filas; Modelo R devolvió {len(m)}")
    else:
        if gncol is not None and gncol != mncol:
            notes.append(f"columnas distintas ({gncol} vs {mncol})")
        if len(g) != len(m):
            notes.append(f"cantidad de filas distinta ({len(g)} vs {len(m)})")
        if gncol == mncol and gncol and gncol <= 6:
            for perm in itertools.permutations(range(mncol)):
                if Counter(tuple(canon(r[i]) for i in perm) for r in m) == gc:
                    notes.append("coincide solo permutando columnas")
                    break
        if len(g) == len(m) and gncol == mncol:
            gn = sum(x is None for r in g for x in r)
            mn = sum(x is None for r in m for x in r)
            if gn != mn:
                notes.append(f"NULL distintos ({gn} vs {mn})")
            # ¿solo difieren valores numéricos manteniendo las claves de texto/fecha?
            def keys(rows):
                return Counter(tuple(canon(x) for x in r if kind(x) in ("texto", "fecha")) for r in rows)
            if keys(g) == keys(m) and any(kind(x) in ("int", "dec") for r in g for x in r):
                notes.append("mismas claves, cifras distintas")
            elif not any(kind(x) in ("texto", "fecha") for r in g for x in r):
                notes.append("cifras distintas")
            else:
                notes.append("valores distintos")
    return "INCORRECTO", notes, checks


def drift_flag(status: str, notes: list[str], checks: dict) -> str | None:
    """Indicador prudente: diferencias compatibles con cambios de datos entre ambas ejecuciones (no hubo
    instantánea única). No reclasifica el caso; solo lo señala para revisión."""
    if status != "INCORRECTO":
        return None
    same_shape = checks["filas_pg"] == checks["filas_mr"] and checks["columnas_pg"] == checks["columnas_mr"]
    if same_shape and any(n.startswith(("mismas claves, cifras", "cifras distintas")) for n in notes):
        return "posible: misma forma y claves, solo cambian cifras"
    if any("sin filas" in n for n in notes):
        return "posible: diferencia vacío/no vacío"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultados", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--ref", default="origin/develop")
    ap.add_argument("--anotaciones", choices=("v17", "ninguna"), default="v17",
                    help="causas revisadas a mano (solo válidas para la corrida v1.7); no afectan a EX")
    ap.add_argument("--referencia", type=Path, default=None,
                    help="gold_N.json de ejecutar_gold.py (Gold actual ejecutado en solo lectura) en lugar de report_groq.json")
    ap.add_argument("--benchmark", type=Path, default=None,
                    help="JSON con casos {id, pregunta, sql_gold} (p. ej. las 100 preguntas nuevas) en lugar del "
                         "benchmark de 350 del commit --ref; exige --referencia")
    a = ap.parse_args()
    causas = CAUSAS if a.anotaciones == "v17" else {}
    if a.benchmark:
        if not a.referencia:
            raise SystemExit("--benchmark exige --referencia")
        ref_commit = "archivo:" + hashlib.sha256(a.benchmark.read_bytes()).hexdigest()
        bench = {c["id"]: c for c in json.loads(a.benchmark.read_text(encoding="utf-8"))["casos"]}
    else:
        ref_commit = subprocess.run(["git", "rev-parse", a.ref], capture_output=True, text=True, check=True).stdout.strip()
        bench = {c["id"]: c for c in git_json(a.ref, "eval/sql/benchmark_cases_350.json")["casos"]}
    acc, origin, gold_doc = {}, {}, None
    if a.referencia:
        gold_doc = json.loads(a.referencia.read_text(encoding="utf-8"))
        if not a.benchmark and gold_doc["commit"] != ref_commit:
            raise SystemExit("La referencia Gold no corresponde al commit del benchmark indicado en --ref.")
        for g in gold_doc["casos"]:
            if g.get("error") is None and g["sql_gold"] == bench[g["id"]]["sql_gold"]:
                acc[g["id"]] = {"question": bench[g["id"]]["pregunta"], "expected_sql": g["sql_gold"],
                                "gold_rows": gold_dicts(g["columnas"], g["filas"]), "gold_execution_seconds": g["segundos"]}
                origin[g["id"]] = (a.referencia.name, gold_doc["ejecutado"], True)
    else:
        acc = {c["id"]: c for c in git_json(a.ref, REF_REPORT)["cases"]}
        for p in REF_RUNS:
            rep = git_json(a.ref, p)
            for c in rep["agents"][0]["cases"]:
                origin[c["id"]] = (Path(p).name, rep["generated_at"], c["gold_rows"] == acc.get(c["id"], {}).get("gold_rows"))
    mr = [json.loads(l) for l in Path(a.resultados).read_text(encoding="utf-8").splitlines() if l.strip()]

    casos = []
    for r in mr:
        cid = r["id"]
        ref = acc.get(cid)
        b = bench[cid]
        item = {"id": cid, "modulo": r["modulo"], "dificultad": r["dificultad"], "pregunta": r["pregunta"],
                "estado_modelo_r": r["estado"], "ruta": r.get("ruta"), "http": r.get("http"), "id_traza": r.get("id_traza")}
        valid_ref = (ref is not None and ref.get("question") == b["pregunta"] and ref.get("expected_sql") == b["sql_gold"]
                     and isinstance(ref.get("gold_rows"), list) and ref.get("gold_execution_seconds") is not None
                     and origin.get(cid, (None, None, False))[2])
        if valid_ref:
            item["referencia"] = {"reporte_origen": origin[cid][0], "generado": origin[cid][1],
                                  "filas": ref["gold_rows"], "segundos_pg": ref["gold_execution_seconds"]}
        execs = r.get("ejecuciones_pg") or []
        if execs:
            last = execs[-1]
            item["modelo_r"] = {"sql_ejecutado": last["sql"], "columnas": last["columnas"], "filas": last["filas"],
                                "ejecuciones_pg": len(execs), "respuesta": r.get("respuesta_texto")}
        forced = a.anotaciones == "v17" and cid in SYSTEM_VALIDATION_ERRORS  # lista propia de la corrida v1.7
        if forced or not execs:
            item["estado_comparacion"] = "ERROR"
            codes = (r.get("motivos_rechazo") or []) or [r.get("reintento") or ""] or r.get("errores") or []
            item["explicacion"] = ("validación del sistema rechazó el SQL (" + ",".join(c for c in codes if c) +
                                   "); no llegó a PostgreSQL")
        elif not valid_ref:
            item["estado_comparacion"] = "NO_COMPARABLE"
            item["explicacion"] = "sin referencia PostgreSQL válida"
        elif len(execs) > 1:
            item["estado_comparacion"] = "NO_COMPARABLE"
            item["explicacion"] = "el pipeline ejecutó varias consultas; no hay un único resultado tabular"
        else:
            status, notes, checks = compare(ref["gold_rows"], execs[-1]["columnas"], execs[-1]["filas"], b["sql_gold"])
            item["estado_comparacion"] = status
            item["comprobaciones"] = checks
            item["explicacion"] = "; ".join(notes) if notes else ""
            if status == "INCORRECTO":
                contained = gold_contained(ref["gold_rows"], execs[-1]["filas"])
                item["gold_contenido_en_modelo_r"] = contained
                item["causa"] = causas.get(cid) or (
                    "columnas adicionales: las filas Gold están contenidas en el resultado" if contained else "sin revisar")
                # Sin instantánea única: solo se señala cambio de BD si la lógica SQL es equivalente.
                item["posible_cambio_bd"] = ("no: la lógica SQL difiere del Gold; mismos filtros de fecha"
                                             if a.anotaciones == "v17" else "sin revisar")
        casos.append(item)

    def agg(key):
        out = {}
        for k in sorted({c[key] for c in casos}):
            g = [c for c in casos if c[key] == k]
            cnt = Counter(c["estado_comparacion"] for c in g)
            out[k] = {"n": len(g), **{s: cnt.get(s, 0) for s in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")},
                      "EX": round(cnt.get("CORRECTO", 0) / len(g), 4)}
        return out

    cnt = Counter(c["estado_comparacion"] for c in casos)
    comparables = len(casos) - cnt.get("NO_COMPARABLE", 0)
    resumen = {
        "total": len(casos), **{s: cnt.get(s, 0) for s in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")},
        "EX_sobre_60": round(cnt.get("CORRECTO", 0) / len(casos), 4),  # nombre histórico: EX sobre el total de casos
        "EX_global": round(cnt.get("CORRECTO", 0) / len(casos), 4),
        "EX_sobre_comparables": round(cnt.get("CORRECTO", 0) / comparables, 4) if comparables else None,
        "incorrectos_atribuibles_a_cambio_bd": 0 if a.anotaciones == "v17" else "sin revisar",
        "diagnostico_secundario_gold_contenido_con_columnas_extra": sum(
            1 for c in casos if c.get("gold_contenido_en_modelo_r")),
        "por_modulo": agg("modulo"), "por_dificultad": agg("dificultad"),
    }
    if gold_doc:
        referencia = {"commit": ref_commit, "archivo": str(a.referencia), "ejecutado": gold_doc["ejecutado"],
                      "sha256_crlf_benchmark": gold_doc.get("sha256_crlf"),
                      "nota": "sql_gold actual ejecutado en Neon (solo lectura) tras la corrida, sin entregarse al modelo"}
        ejecucion = "ver configuracion_ejecucion.json (bd_inicio/bd_fin)"
    else:
        referencia = {"commit": ref_commit, "reporte": REF_REPORT, "corridas_origen": list(REF_RUNS),
                      "nota": "filas gold_rows = SQL Gold ejecutada en PostgreSQL por evaluate_agents.py (2026-11-09 -05)"}
        ejecucion = "2026-11-10 19:16-19:30 -05 (Neon, sin instantánea única)"
    salida = {
        "referencia": referencia,
        "modelo_r": {"archivo": a.resultados, "ejecucion": ejecucion},
        "criterio": __doc__.strip(),
        "resumen": resumen, "casos": casos,
    }
    Path(a.salida).write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
