"""Analisis de estabilidad: tablas por corrida, estadisticas de las 5 corridas principales (el control va aparte),
estabilidad por pregunta, tokens y costos, y grafico SVG (sin dependencias). Lee solo los archivos de cada corrida."""
from __future__ import annotations

import json, statistics as st
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAIN = [f"corrida_{i}" for i in range(1, 11)]
EXPL_P50, EXPL_P95 = 1554, 2794  # explicacion de la corrida A' (2026-11-29), para la latencia APROXIMADA de produccion


def load(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def pct(vals, q):
    v = sorted(vals)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))] if v else None


def run_metrics(name):
    d = HERE / name
    res = load(d / "resultados_350.jsonl")
    if not res or not (d / "metricas_ts.json").exists():
        return None
    comp = json.loads((d / "comparacion_350.json").read_text(encoding="utf-8"))["casos"]
    ts = json.loads((d / "metricas_ts.json").read_text(encoding="utf-8"))
    ves = json.loads((d / "metricas_ves.json").read_text(encoding="utf-8"))
    exr = {c["id"]: next((x["ok"] for x in c.get("detalle", []) if x["origen"] == "replica_benchmark"), False) for c in ts["casos"]}
    tsok = {c["id"]: c["estado"] == "PASA" for c in ts["casos"]}
    exo = {c["id"]: c.get("estado_comparacion") == "CORRECTO" for c in comp}
    lat = [r["duracion_servidor_ms"] for r in res if r.get("duracion_servidor_ms") is not None and r.get("http") == 200]
    stage = {}
    for r in res:
        for e in r.get("etapas") or []:
            stage.setdefault(e["etapa"], []).append(e["ms"])
    rej = sum(1 for r in res if any(e["etapa"] == "validacion_sql" and e["estado"] == "fallo" for e in r.get("etapas") or []))
    ledger = [x for x in load(HERE / "presupuesto.jsonl") if x["corrida"] == name]
    return {
        "corrida": name, "casos": len(res), "http_no_200": sum(1 for r in res if r.get("http") != 200),
        "EX_oficial": round(100 * sum(exo.values()) / 350, 2), "EX_replica": round(100 * sum(exr.values()) / 350, 2),
        "VES": ves["VES"], "R_VES": ves["R_VES"], "TS": round(100 * sum(tsok.values()) / 350, 2),
        "lat_p50_ms": pct(lat, .5), "lat_p95_ms": pct(lat, .95),
        "lat_prod_aprox_p50_ms": (pct(lat, .5) or 0) + EXPL_P50, "lat_prod_aprox_p95_ms": (pct(lat, .95) or 0) + EXPL_P95,
        "interpretacion_p50_ms": pct(stage.get("interpretacion", []), .5), "generacion_sql_p50_ms": pct(stage.get("generacion_sql", []), .5),
        "rechazos_validador": rej, "llamadas_openai": len(ledger),
        "tokens_entrada": sum(x["tokens_entrada"] for x in ledger), "tokens_salida": sum(x["tokens_salida"] for x in ledger),
        "costo_usd": str(sum((Decimal(x["costo"]) for x in ledger), Decimal("0"))),
        "_exo": exo, "_exr": exr, "_ts": tsok, "_sql": {r["id"]: r.get("sql_validado") for r in res},
    }


def stats(vals):
    return {"media": round(st.mean(vals), 3), "desv_est": round(st.stdev(vals), 3) if len(vals) > 1 else None,
            "varianza": round(st.variance(vals), 3) if len(vals) > 1 else None, "min": min(vals), "max": max(vals), "n": len(vals)}


def svg(rows, keys, path):
    w, h, left, top, bottom = 760, 360, 60, 30, 50
    lo = min(r[k] for r in rows for k in keys) - 3
    hi = max(r[k] for r in rows for k in keys) + 3
    y = lambda v: top + (hi - v) / (hi - lo) * (h - top - bottom)
    colors = ["#2a6fdb", "#d9822b", "#2e9e5b", "#b5477a", "#6b5bd2", "#1f9aa8", "#c2492f", "#7a8a1c", "#8c5a2b", "#555555"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif" font-size="12">',
           f'<rect width="{w}" height="{h}" fill="white"/>',
           f'<text x="{w/2}" y="18" text-anchor="middle" font-size="14">Variabilidad entre corridas (n={len(rows)}; punto = corrida, barra = media ± 1 DE)</text>']
    for t in range(int(lo), int(hi) + 1, 5):
        out.append(f'<line x1="{left}" x2="{w-10}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#eee"/><text x="{left-6}" y="{y(t)+4:.1f}" text-anchor="end">{t}</text>')
    slot = (w - left - 10) / len(keys)
    for i, k in enumerate(keys):
        cx = left + slot * (i + .5)
        vals = [r[k] for r in rows]
        m, s = st.mean(vals), (st.stdev(vals) if len(vals) > 1 else 0)
        out.append(f'<line x1="{cx}" x2="{cx}" y1="{y(m+s):.1f}" y2="{y(m-s):.1f}" stroke="black" stroke-width="2"/>')
        out.append(f'<line x1="{cx-12}" x2="{cx+12}" y1="{y(m):.1f}" y2="{y(m):.1f}" stroke="black" stroke-width="3"/>')
        for j, v in enumerate(vals):
            out.append(f'<circle cx="{cx - 3.5 * (len(vals) - 1) + j * 7:.1f}" cy="{y(v):.1f}" r="3.5" fill="{colors[j % len(colors)]}"/>')
        out.append(f'<text x="{cx}" y="{h-28}" text-anchor="middle">{k.replace("_", " ")}</text><text x="{cx}" y="{h-12}" text-anchor="middle">{m:.2f} ± {s:.2f}</text>')
    out.append("</svg>")
    path.write_text("\n".join(out), encoding="utf-8")


def main():
    runs = [m for m in (run_metrics(n) for n in MAIN) if m]
    complete = [r for r in runs if r["casos"] == 350]
    ctrl = run_metrics("control")
    keys = ["EX_oficial", "EX_replica", "VES", "R_VES", "TS"]
    summary = {"corridas": [{k: v for k, v in r.items() if not k.startswith("_")} for r in runs],
               "incompletas": [r["corrida"] for r in runs if r["casos"] != 350]}
    if complete:
        summary["estadisticas_principales"] = {k: stats([r[k] for r in complete]) for k in keys + ["lat_p50_ms", "lat_p95_ms", "rechazos_validador", "costo_usd"]
                                                if k != "costo_usd"}
        per_q = {}
        for metric in ("_exr", "_ts", "_exo"):
            ids = complete[0][metric].keys()
            counts = [sum(r[metric].get(i, False) for r in complete) for i in ids]
            n = len(complete)
            per_q[metric[1:]] = {"siempre_correctas": sum(c == n for c in counts), "siempre_incorrectas": sum(c == 0 for c in counts),
                                 "variables": sum(0 < c < n for c in counts)}
        summary["estabilidad_por_pregunta"] = per_q
        sqls = [r["_sql"] for r in complete]
        summary["sql_validado_identico_en_todas"] = sum(1 for i in sqls[0] if len({s.get(i) for s in sqls}) == 1)
        svg(complete, keys, HERE / "variabilidad.svg")
    if ctrl and complete:
        base = next(r for r in complete if r["corrida"] == "corrida_1")
        summary["control"] = {**{k: v for k, v in ctrl.items() if not k.startswith("_")},
                              "cambios_vs_corrida_1": {m[1:]: sum(1 for i in base[m] if base[m][i] != ctrl[m].get(i)) for m in ("_exr", "_ts", "_exo")},
                              "sql_distinto_vs_corrida_1": sum(1 for i in base["_sql"] if base["_sql"][i] != ctrl["_sql"].get(i))}
    ledger = load(HERE / "presupuesto.jsonl")
    summary["costo_total_usd"] = str(sum((Decimal(x["costo"]) for x in ledger), Decimal("0")))
    summary["llamadas_openai_total"] = len(ledger)
    extra = [x for x in ledger if x["corrida"] in [f"corrida_{n}" for n in range(6, 11)]]
    summary["costo_corridas_adicionales_usd"] = str(sum((Decimal(x["costo"]) for x in extra), Decimal("0")))
    (HERE / "resumen_estabilidad.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    lines = ["# Estabilidad de Modelo R (benchmark congelado de 350; evaluación histórica y de regresión)", "",
             "| Corrida | EX oficial | EX réplica | VES | R-VES | TS | p50 ms* | p95 ms* | Rechazos | HTTP≠200 | Llamadas | Tokens ent./sal. | Costo US$ |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in summary["corridas"] + ([summary["control"]] if "control" in summary else []):
        lines.append(f"| {r['corrida']} | {r['EX_oficial']} | {r['EX_replica']} | {r['VES']} | {r['R_VES']} | {r['TS']} | {r['lat_p50_ms']} | {r['lat_p95_ms']} | "
                     f"{r['rechazos_validador']} | {r['http_no_200']} | {r['llamadas_openai']} | {r['tokens_entrada']}/{r['tokens_salida']} | {r['costo_usd']} |")
    lines += ["", "*Latencia del servidor sin la explicación generativa (sustituida por texto determinista en la evaluación). "
              "Latencia de producción APROXIMADA (no medida) = + p50/p95 históricos de la explicación (1 554 / 2 794 ms).", ""]
    if "estadisticas_principales" in summary:
        lines += [f"| Métrica ({len(complete)} corridas principales) | Media | DE muestral | Varianza | Mín | Máx |", "|---|---|---|---|---|---|"]
        for k, s in summary["estadisticas_principales"].items():
            lines.append(f"| {k} | {s['media']} | {s['desv_est']} | {s['varianza']} | {s['min']} | {s['max']} |")
        lines += ["", f"| Por pregunta ({len(complete)} corridas) | Siempre correctas | Siempre incorrectas | Variables |", "|---|---|---|---|"]
        for k, v in summary["estabilidad_por_pregunta"].items():
            lines.append(f"| {k} | {v['siempre_correctas']} | {v['siempre_incorrectas']} | {v['variables']} |")
        lines.append(f"\nSQL validado idéntico (texto) en las {len(complete)} corridas: {summary['sql_validado_identico_en_todas']}/350.")
    if "control" in summary:
        lines.append(f"\nControl (interpretaciones de la corrida 1 reproducidas; sin OpenAI): cambios frente a la corrida 1 = "
                     f"{summary['control']['cambios_vs_corrida_1']}; SQL distinto = {summary['control']['sql_distinto_vs_corrida_1']}.")
    lines.append(f"\nCosto total OpenAI: US$ {summary['costo_total_usd']} ({summary['llamadas_openai_total']} llamadas, incluida la prueba de humo); corridas 6-7: US$ {summary['costo_corridas_adicionales_usd']}.")
    (HERE / "RESUMEN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k != "corridas"}, ensure_ascii=False, default=str)[:3000])


if __name__ == "__main__":
    main()