"""Fase 3b: Modelo R v1.7 vs Groq vs Gemini por ID, con la MISMA referencia Gold actual y el MISMO criterio EX.

Solo lee: resultados de Modelo R, su comparación (comparar_modelo_r_60.py --referencia), gold_N.json y los
informes del compañero en <ref>:eval/sql/results (nunca se modifican ni se vuelven a ejecutar sus modelos).
Escribe en --salida: resumen_ejecucion.json, comparacion_agentes_350.json e INFORME_EVALUACION_350.md.

    python comparar_agentes.py --ref 32e286f --dir eval/sql/results/modelo_r_v17_350
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_modelo_r_60 import canon, compare, gold_dicts  # noqa: E402  (criterio EX idéntico)

STATES = ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE", "NO_EVALUADO")
AGENTS = ("groq", "gemini")


def git_bytes(ref: str, path: str) -> bytes:
    return subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=True).stdout


def git_json(ref: str, path: str):
    return json.loads(git_bytes(ref, path))


def multiset(rows: list[dict]) -> Counter:
    return Counter(tuple(canon(v) for v in r.values()) for r in rows)


def run_dates(ref: str, agent: str, acc_cases: dict) -> dict[str, str]:
    """Fecha de la corrida individual de la que procede cada caso del informe acumulado (mismo SQL generado)."""
    names = subprocess.run(["git", "ls-tree", "--name-only", ref, "eval/sql/results/"], capture_output=True, text=True,
                           check=True).stdout.split()
    found: dict[str, str] = {}
    for n in sorted(names):
        if not n.split("/")[-1].startswith("report_2"):
            continue
        rep = git_json(ref, n)
        for ag in rep.get("agents", []):
            if ag.get("agent") != agent:
                continue
            for c in ag.get("cases", []):
                a = acc_cases.get(c["id"])
                if a and c.get("generated_sql") == a.get("generated_sql") and c.get("question") == a.get("question"):
                    found[c["id"]] = rep.get("generated_at")  # la más reciente gana (orden por nombre = fecha)
    return found


def classify_agent(case: dict | None, bench: dict, gold: dict | None) -> tuple[str, str, bool | None]:
    if case is None:
        return "NO_EVALUADO", "el agente no evaluó este ID", None
    if case.get("question") != bench["pregunta"] or case.get("expected_sql") != bench["sql_gold"]:
        return "NO_COMPARABLE", "pregunta o sql_gold de otra versión del benchmark", None
    if gold is None:
        return "NO_COMPARABLE", "sin referencia Gold actual", None
    drift = None
    if isinstance(case.get("gold_rows"), list):
        drift = multiset(case["gold_rows"]) != multiset(gold["rows"])
    rows = case.get("generated_rows")
    if not case.get("execution_succeeded") or not isinstance(rows, list):
        return "ERROR", "el agente no ejecutó SQL válido", drift
    cols = list(rows[0].keys()) if rows else []
    status, notes, _ = compare(gold["rows"], cols, [list(r.values()) for r in rows], bench["sql_gold"])
    return status, "; ".join(notes), drift


def ex_table(items: list[dict], key: str, field: str) -> dict:
    out = {}
    for k in sorted({i[field] for i in items}):
        g = [i for i in items if i[field] == k]
        c = Counter(i[key] for i in g)
        comp = sum(c[s] for s in ("CORRECTO", "INCORRECTO", "ERROR"))
        out[k] = {"n": len(g), **{s: c.get(s, 0) for s in STATES}, "EX": round(c["CORRECTO"] / len(g), 4),
                  "EX_comparables": round(c["CORRECTO"] / comp, 4) if comp else None}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--dir", type=Path, required=True)
    a = ap.parse_args()
    d = a.dir
    commit = subprocess.run(["git", "rev-parse", a.ref], capture_output=True, text=True, check=True).stdout.strip()
    bench = {c["id"]: c for c in git_json(commit, "eval/sql/benchmark_cases_350.json")["casos"]}
    entrada = json.loads((d / "casos_350_entrada.json").read_text(encoding="utf-8"))
    res = [json.loads(l) for l in (d / "resultados_350.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    cfg = json.loads((d / "configuracion_ejecucion.json").read_text(encoding="utf-8"))
    comp = json.loads((d / "comparacion_350.json").read_text(encoding="utf-8"))
    gdoc = json.loads((d / "gold_350.json").read_text(encoding="utf-8"))
    gold = {g["id"]: {"rows": gold_dicts(g["columnas"], g["filas"])} for g in gdoc["casos"] if not g["error"]}
    mr = {c["id"]: c for c in comp["casos"]}

    # ---------------------------------------------------------------- resumen de ejecución (fase 1)
    llegan = [r for r in res if r.get("ejecuciones_pg")]
    t = [r["duracion_cliente_ms"] for r in res]
    etapa_fallo = Counter(f"{e['etapa']}:{e.get('codigo')}" for r in res for e in (r.get("etapas") or [])
                          if e.get("estado") != "ok")
    rx = {"intentados": len(res), "esperados": entrada["total"], "pendientes": entrada["total"] - len({r["id"] for r in res}),
          "ids_unicos": len({r["id"] for r in res}), "http": dict(Counter(str(r["http"]) for r in res)),
          "llegaron_a_postgresql": len(llegan), "ejecuciones_pg_ok": len(llegan),
          "estados_chatbot": dict(Counter(str(r["estado"]) for r in res)),
          "rechazos_validacion_algun_intento": sum(1 for r in res if r.get("motivos_rechazo")),
          "reintentos": sum(1 for r in res if r.get("reintento")), "rutas": dict(Counter(str(r.get("ruta")) for r in res)),
          "adaptadores_informados": dict(Counter(str(r.get("adaptador")) for r in res)),
          "etapas_con_fallo": dict(etapa_fallo.most_common()), "errores_cliente": sum(1 for r in res if r.get("error")),
          "tiempo_total_ms": sum(t), "tiempo_medio_ms": round(sum(t) / len(t)), "tiempo_max_ms": max(t),
          "bd_inicio": cfg.get("bd_inicio"), "bd_fin": cfg.get("bd_fin"),
          "benchmark": {k: entrada[k] for k in ("commit", "sha256_lf", "sha256_crlf")}}
    (d / "resumen_ejecucion.json").write_text(json.dumps(rx, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------------------------------------------------------------- agentes
    reports, items = {}, []
    for ag in AGENTS:
        raw = git_bytes(commit, f"eval/sql/results/report_{ag}.json")
        md = git_bytes(commit, f"eval/sql/reports/report_{ag}.md")
        rep = json.loads(raw)
        cases = {c["id"]: c for c in rep["cases"]}
        reports[ag] = {"json": f"eval/sql/results/report_{ag}.json", "json_sha256": hashlib.sha256(raw).hexdigest(),
                       "md": f"eval/sql/reports/report_{ag}.md", "md_sha256": hashlib.sha256(md).hexdigest(),
                       "casos": len(cases), "ids": f"{min(cases)}..{max(cases)}",
                       "ex_declarado": {k: rep.get(k) for k in ("execution_accuracy_count", "execution_accuracy_denominator",
                                                                "execution_accuracy_rate")},
                       "fechas": sorted(set(run_dates(commit, ag, cases).values())), "_cases": cases}
    for cid in sorted(bench):
        b = bench[cid]
        m = mr[cid]
        it = {"id": cid, "modulo": b["modulo"], "dificultad": b["dificultad"], "modelo_r": m["estado_comparacion"],
              "modelo_r_chatbot": f"{m.get('http')}/{m.get('estado_modelo_r')}"}
        for ag in AGENTS:
            st, why, drift = classify_agent(reports[ag]["_cases"].get(cid), b, gold.get(cid))
            it[ag], it[f"{ag}_explicacion"], it[f"{ag}_deriva_gold"] = st, why, drift
        items.append(it)

    def ok(i, s):
        return i[s] == "CORRECTO"

    comparable = {s: {i["id"] for i in items if i[s] in ("CORRECTO", "INCORRECTO", "ERROR")} for s in ("modelo_r", *AGENTS)}
    sistemas = {}
    for s in ("modelo_r", *AGENTS):
        c = Counter(i[s] for i in items)
        n_comp = len(comparable[s])
        sistemas[s] = {**{k: c.get(k, 0) for k in STATES}, "EX_350": round(c["CORRECTO"] / 350, 4),
                       "comparables": n_comp, "EX_comparables": round(c["CORRECTO"] / n_comp, 4) if n_comp else None,
                       "por_modulo": ex_table(items, s, "modulo"), "por_dificultad": ex_table(items, s, "dificultad")}
    pares = {}
    for ag in AGENTS:
        ids = comparable["modelo_r"] & comparable[ag]
        sub = [i for i in items if i["id"] in ids]
        pares[ag] = {"ids_comunes": len(ids),
                     "EX_modelo_r": round(sum(ok(i, "modelo_r") for i in sub) / len(sub), 4) if sub else None,
                     f"EX_{ag}": round(sum(ok(i, ag) for i in sub) / len(sub), 4) if sub else None,
                     "modelo_r_acierta_agente_falla": [i["id"] for i in sub if ok(i, "modelo_r") and not ok(i, ag)],
                     "agente_acierta_modelo_r_falla": [i["id"] for i in sub if ok(i, ag) and not ok(i, "modelo_r")],
                     "ambos_aciertan": sum(ok(i, "modelo_r") and ok(i, ag) for i in sub),
                     "deriva_gold_agente": sum(1 for i in sub if i[f"{ag}_deriva_gold"])}
    tres = comparable["modelo_r"] & comparable["groq"] & comparable["gemini"]
    sub3 = [i for i in items if i["id"] in tres]
    trio = {"ids_comunes": len(tres), "correctos_los_tres": sum(all(ok(i, s) for s in ("modelo_r", *AGENTS)) for i in sub3),
            "solo_modelo_r": [i["id"] for i in sub3 if ok(i, "modelo_r") and not ok(i, "groq") and not ok(i, "gemini")],
            "agentes_aciertan_modelo_r_falla": [i["id"] for i in sub3 if not ok(i, "modelo_r") and (ok(i, "groq") or ok(i, "gemini"))],
            **{f"EX_{s}": round(sum(ok(i, s) for i in sub3) / len(sub3), 4) if sub3 else None for s in ("modelo_r", *AGENTS)}}
    for ag in AGENTS:
        reports[ag].pop("_cases")
    salida = {"benchmark": rx["benchmark"], "referencia_gold": {"archivo": "gold_350.json", "ejecutado": gdoc["ejecutado"],
              "usuario": gdoc["usuario"], "wal_lsn": [gdoc["wal_lsn_inicio"], gdoc["wal_lsn_fin"]],
              "errores": [g["id"] for g in gdoc["casos"] if g["error"]]},
              "criterio": "compare() de comparar_modelo_r_60.py para los tres sistemas (EX estricta)",
              "informes_agentes": reports, "sistemas": sistemas, "pares": pares, "tres_sistemas": trio, "casos": items}
    (d / "comparacion_agentes_350.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    write_report(d, rx, comp, salida, entrada)
    print(json.dumps({s: {k: v[k] for k in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE", "NO_EVALUADO", "EX_350",
                                            "comparables", "EX_comparables")} for s, v in sistemas.items()}, indent=1))
    print(json.dumps({"pares": {k: {x: (v[x] if not isinstance(v[x], list) else len(v[x])) for x in v} for k, v in pares.items()},
                      "tres": {k: (v if not isinstance(v, list) else len(v)) for k, v in trio.items()}}, indent=1))
    return 0


def write_report(d: Path, rx: dict, comp: dict, s: dict, entrada: dict) -> None:
    pct = lambda x: "—" if x is None else f"{x * 100:.1f} %".replace(".", ",")
    sy = s["sistemas"]
    first60 = [c for c in comp["casos"] if int(c["id"][5:]) <= 60]
    c60 = Counter(c["estado_comparacion"] for c in first60)
    causas = Counter((c.get("explicacion") or c["estado_comparacion"]).split(";")[0].split(" (")[0]
                     for c in comp["casos"] if c["estado_comparacion"] != "CORRECTO")
    L = ["# Evaluación de 350 casos — Modelo R v1.7 (pipeline real) vs Groq vs Gemini", "",
         f"- Benchmark: `{entrada['origen']}` · SHA-256 CRLF `{entrada['sha256_crlf'][:16]}…` · 350 IDs únicos.",
         f"- Referencia: `gold_350.json` (sql_gold actual ejecutado en Neon solo lectura el {s['referencia_gold']['ejecutado']}, "
         f"usuario {s['referencia_gold']['usuario']}; errores Gold: {len(s['referencia_gold']['errores'])}).",
         "- Criterio EX idéntico para los tres sistemas (`compare()` de `comparar_modelo_r_60.py`).",
         "- Fuentes: `resultados_350.jsonl`, `comparacion_350.json`, `comparacion_agentes_350.json`, "
         "`origin/develop:eval/sql/results/report_{groq,gemini}.json`.", "",
         "## Ejecución de Modelo R (fase 1)", "",
         f"Casos {rx['intentados']}/350 · IDs únicos {rx['ids_unicos']} · llegaron a PostgreSQL {rx['llegaron_a_postgresql']} · "
         f"HTTP {rx['http']} · estados {rx['estados_chatbot']} · reintentos {rx['reintentos']} · "
         f"tiempo {rx['tiempo_total_ms'] / 60000:.1f} min (media {rx['tiempo_medio_ms'] / 1000:.1f} s).", "",
         "## EX (350 IDs, misma referencia)", "",
         "| Sistema | Correcto | Incorrecto | Error | No comparable | No evaluado | EX /350 | Comparables | EX comparables |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, name in (("modelo_r", "Modelo R v1.7"), ("groq", "Groq"), ("gemini", "Gemini")):
        v = sy[k]
        L.append(f"| {name} | {v['CORRECTO']} | {v['INCORRECTO']} | {v['ERROR']} | {v['NO_COMPARABLE']} | {v['NO_EVALUADO']} | "
                 f"{pct(v['EX_350'])} | {v['comparables']} | {pct(v['EX_comparables'])} |")
    L += ["", "**Comparación por ID en IDs comparables comunes**", "", "| Par | IDs | EX Modelo R | EX agente | Δ pp | R✓ agente✗ | agente✓ R✗ | ambos✓ |",
          "|---|---|---|---|---|---|---|---|"]
    for ag in AGENTS:
        p = s["pares"][ag]
        dpp = (p["EX_modelo_r"] - p[f"EX_{ag}"]) * 100 if p["ids_comunes"] else 0
        L.append(f"| Modelo R vs {ag} | {p['ids_comunes']} | {pct(p['EX_modelo_r'])} | {pct(p[f'EX_{ag}'])} | {dpp:+.1f} | "
                 f"{len(p['modelo_r_acierta_agente_falla'])} | {len(p['agente_acierta_modelo_r_falla'])} | {p['ambos_aciertan']} |")
    t = s["tres_sistemas"]
    L += ["", f"Tres sistemas ({t['ids_comunes']} IDs comunes): correctos en los tres {t['correctos_los_tres']} · "
          f"solo Modelo R {len(t['solo_modelo_r'])} · algún agente acierta y Modelo R falla {len(t['agentes_aciertan_modelo_r_falla'])} · "
          f"EX R {pct(t['EX_modelo_r'])} / Groq {pct(t['EX_groq'])} / Gemini {pct(t['EX_gemini'])}.", ""]
    for field, title in (("por_modulo", "Módulo"), ("por_dificultad", "Dificultad")):
        L += [f"| {title} | n | Modelo R | Groq | Gemini |", "|---|---|---|---|---|"]
        for k, v in sy["modelo_r"][field].items():
            g, m = sy["groq"][field][k], sy["gemini"][field][k]
            L.append(f"| {k} | {v['n']} | {v['CORRECTO']} ({pct(v['EX'])}) | {g['CORRECTO']} ({pct(g['EX'])}, comp. {pct(g['EX_comparables'])}) | "
                     f"{m['CORRECTO']} ({pct(m['EX'])}, comp. {pct(m['EX_comparables'])}) |")
        L.append("")
    L += ["## Modelo R: TEST-001..060 en esta corrida (no comparable con el histórico 32/60: el benchmark cambió)", "",
          f"CORRECTO {c60['CORRECTO']} · INCORRECTO {c60['INCORRECTO']} · ERROR {c60['ERROR']} · NO_COMPARABLE {c60['NO_COMPARABLE']} · "
          f"EX {pct(c60['CORRECTO'] / 60)}.", "", "## Principales causas de error de Modelo R", ""]
    L += [f"- {k}: {v}" for k, v in causas.most_common(8)]
    L += ["", "## Agentes: procedencia y limitaciones", ""]
    for ag in AGENTS:
        r = s["informes_agentes"][ag]
        L.append(f"- {ag}: {r['casos']} casos ({r['ids']}), corridas {', '.join(x[:16] for x in r['fechas'])}; "
                 f"EX declarado en su informe {r['ex_declarado']['execution_accuracy_count']}/{r['ex_declarado']['execution_accuracy_denominator']} "
                 f"(criterio y referencia propios, solo contexto); casos con gold_rows distinto del Gold actual: "
                 f"{sum(1 for c in s['casos'] if c[f'{ag}_deriva_gold'])}.")
    L += ["- Las respuestas de los agentes se obtuvieron en otras fechas (no se re-ejecutaron); la deriva de datos se señala por caso.",
          "- Histórico independiente (benchmark anterior): v1.7 32/60 (53,3 %), v2.1 27/60 (45,0 %)."]
    (d / "INFORME_EVALUACION_350.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
