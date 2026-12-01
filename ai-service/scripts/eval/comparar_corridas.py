"""Compara una corrida nueva de Modelo R (350 casos) con corridas anteriores sobre el mismo benchmark. Solo lee.

Usa el EX ya calculado por comparar_modelo_r_60.py (comparacion_350.json) y los registros del pipeline
(resultados_350.jsonl). Escribe en --nuevo: comparacion_corridas.json, analisis_errores.json y
INFORME_EVALUACION_350_POST.md. Las carpetas anteriores nunca se modifican.

    python comparar_corridas.py --nuevo <dir> --previa "16-11=eval/.../modelo_r_v17_350" --previa "17-11=eval/.../modelo_r_v17_ex_ves_ts"
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path

STATES = ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def jsonl(p: Path):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def pctl(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    k = (len(s) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return round(s[f] + (s[c] - s[f]) * (k - f), 1)


def lat(xs):
    return {"n": len(xs), "media": round(statistics.mean(xs), 1) if xs else None, "p50": pctl(xs, 0.5), "p95": pctl(xs, 0.95)}


def stage_ms(r, name):
    v = [e["ms"] for e in r.get("etapas") or [] if e["etapa"] == name and e.get("ms") is not None]
    return sum(v) if v else None


def codes(r):
    return [e.get("codigo") for e in r.get("etapas") or [] if e.get("codigo")]


def error_type(r):
    """Tipo de fallo de los casos que no llegaron a PostgreSQL (o con fallo de ejecución)."""
    if r.get("http") != 200:
        return "infraestructura (HTTP %s)" % r.get("http")
    et = r.get("etapas") or []
    fails = [e for e in et if e.get("estado") not in ("ok", None)]
    if r.get("estado") == "requiere_aclaracion":
        return "aclaración solicitada (%s)" % ",".join(e.get("codigo") or "" for e in fails)
    if any(e["etapa"] == "ejecucion_sql" for e in fails):
        return "ejecución SQL"
    if any(e["etapa"] == "validacion_sql" for e in fails) or r.get("motivos_rechazo"):
        return "validación SQL"
    if any(e["etapa"] == "generacion_sql" for e in fails) or not r.get("sql_generado"):
        return "generación SQL"
    return "otro (%s)" % ",".join(e["etapa"] for e in fails)


def norm_sql(s):
    return re.sub(r"\s+", " ", (s or "").strip().rstrip(";")).lower()


def binom_two_sided(b, c):
    """McNemar exacto: p bilateral de Binomial(b+c, 0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def summarize(d: Path):
    comp, res = load(d / "comparacion_350.json"), jsonl(d / "resultados_350.jsonl")
    casos = {c["id"]: c for c in comp["casos"]}
    recs = {r["id"]: r for r in res}
    cnt = Counter(c["estado_comparacion"] for c in casos.values())
    n = len(casos)
    not_pg = [r for r in res if not r.get("ejecuciones_pg")]
    causas = Counter((c.get("explicacion") or "").split(";")[0].split(" (")[0] or c["estado_comparacion"]
                     for c in casos.values() if c["estado_comparacion"] != "CORRECTO")
    gen = [x for x in (stage_ms(r, "generacion_sql") for r in res) if x is not None]
    exe = [x for x in (stage_ms(r, "ejecucion_sql") for r in res) if x is not None]
    return {
        "carpeta": str(d), "N": n, **{s: cnt.get(s, 0) for s in STATES},
        "EX": round(100 * cnt.get("CORRECTO", 0) / n, 2),
        "por_modulo": comp["resumen"]["por_modulo"], "por_dificultad": comp["resumen"]["por_dificultad"],
        "llegaron_a_postgresql": sum(1 for r in res if r.get("ejecuciones_pg")),
        "reintentos": sum(1 for r in res if r.get("reintento")),
        "reintentos_por_motivo": dict(Counter(str(r["reintento"]) for r in res if r.get("reintento"))),
        "http": dict(Counter(str(r.get("http")) for r in res)),
        "estados_chatbot": dict(Counter(str(r.get("estado")) for r in res)),
        "fallos_sin_postgresql_por_tipo": dict(Counter(error_type(r) for r in not_pg)),
        "codigos_etapas": dict(Counter(c for r in res for c in codes(r))),
        "causas_no_correcto": dict(causas.most_common()),
        "latencia_chatbot_ms": lat([r["duracion_cliente_ms"] for r in res if r.get("duracion_cliente_ms") is not None]),
        "latencia_generacion_sql_ms": lat(gen), "latencia_ejecucion_sql_en_pipeline_ms": lat(exe),
        "tiempo_total_min": round(sum(r.get("duracion_cliente_ms") or 0 for r in res) / 60000, 1),
        "respuestas_con_texto": sum(1 for r in res if (r.get("respuesta_texto") or "").strip()),
        "_casos": casos, "_recs": recs,
    }


def transitions(new, old, control):
    trans, detail = Counter(), {"mejora": [], "empeora": [], "igual_correcto": [], "igual_no_correcto": []}
    for cid, c in new["_casos"].items():
        a = old["_casos"].get(cid, {}).get("estado_comparacion") == "CORRECTO"
        b = c["estado_comparacion"] == "CORRECTO"
        k = "mejora" if b and not a else "empeora" if a and not b else "igual_correcto" if b else "igual_no_correcto"
        trans[k] += 1
        item = {"id": cid, "modulo": c["modulo"], "dificultad": c["dificultad"],
                "antes": old["_casos"].get(cid, {}).get("estado_comparacion"), "ahora": c["estado_comparacion"]}
        if k in ("mejora", "empeora"):
            rn, ro = new["_recs"].get(cid, {}), old["_recs"].get(cid, {})
            sn = norm_sql((new["_casos"][cid].get("modelo_r") or {}).get("sql_ejecutado"))
            so = norm_sql((old["_casos"].get(cid, {}).get("modelo_r") or {}).get("sql_ejecutado"))
            cn = codes(rn)
            if cid in control:
                atrib = "datos: el veredicto cambia al recomprobar en una misma instantánea"
            elif "MISLEADING_ALIAS" in cn:
                atrib = "pipeline: comprobación MISLEADING_ALIAS con reintento"
            elif sn and sn == so:
                atrib = "mismo SQL ejecutado: cambio de datos o de procesamiento del resultado"
            elif rn.get("ruta") != ro.get("ruta"):
                atrib = f"ruta distinta ({ro.get('ruta')} → {rn.get('ruta')}): interpretación/plan"
            elif (rn.get("estado") != ro.get("estado")) and not (sn and so):
                atrib = f"estado del pipeline distinto ({ro.get('estado')} → {rn.get('estado')})"
            else:
                atrib = "SQL distinto con la misma ruta: variabilidad de generación (OpenAI + XiYanSQL)"
            item.update(atribucion_hipotesis=atrib, codigos_ahora=cn, codigos_antes=codes(ro),
                        explicacion_ahora=c.get("explicacion"),
                        explicacion_antes=old["_casos"].get(cid, {}).get("explicacion"))
        detail[k].append(item)
    b, cc = trans["mejora"], trans["empeora"]
    return {"transiciones": dict(trans), "mcnemar_exacto_p": round(binom_two_sided(b, cc), 4),
            "atribucion_mejoras": dict(Counter(i["atribucion_hipotesis"].split(":")[0].split(" (")[0] for i in detail["mejora"])),
            "atribucion_empeoras": dict(Counter(i["atribucion_hipotesis"].split(":")[0].split(" (")[0] for i in detail["empeora"])),
            "casos": detail}


def pct(x):
    return "—" if x is None else f"{x:.1f} %".replace(".", ",")


def num(x):
    return "—" if x is None else f"{x:,.0f}".replace(",", " ")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nuevo", type=Path, required=True)
    ap.add_argument("--previa", action="append", required=True, help="etiqueta=carpeta")
    a = ap.parse_args()
    d = a.nuevo
    new = summarize(d)
    prevs = {}
    for p in a.previa:
        k, v = p.split("=", 1)
        prevs[k] = summarize(Path(v))
    man = load(d / "benchmark_manifest.json")
    ctrl_doc = load(d / "control_instantanea.json") if (d / "control_instantanea.json").exists() else None
    control = set(ctrl_doc["resumen"]["cambian_veredicto"]) if ctrl_doc else set()
    comps = {k: transitions(new, o, control) for k, o in prevs.items()}
    labels = list(prevs)
    # Variabilidad de referencia: entre las corridas anteriores (mismo benchmark, adaptador y perfil).
    base = transitions(prevs[labels[-1]], prevs[labels[0]], set()) if len(labels) > 1 else None
    strip = lambda s: {k: v for k, v in s.items() if not k.startswith("_")}  # noqa: E731

    hist = {"benchmark": {k: man[k] for k in ("commit", "blob", "sha256_crlf", "total", "ids_unicos")},
            "mismo_benchmark_que_previas": man["frente_a_evaluacion_anterior"]["identico"],
            "actual": strip(new), "previas": {k: strip(v) for k, v in prevs.items()},
            "comparaciones": {k: {kk: vv for kk, vv in c.items() if kk != "casos"} for k, c in comps.items()},
            "variabilidad_entre_previas": ({kk: vv for kk, vv in base.items() if kk != "casos"} if base else None),
            "control_instantanea": ctrl_doc["resumen"] if ctrl_doc else None,
            "nota": "El adaptador QLoRA v1.7 es el mismo (SHA-256 idéntico): ninguna diferencia se atribuye a LoRA. "
                    "La atribución por caso es una hipótesis basada en códigos de etapa, ruta y SQL ejecutado."}
    (d / "comparacion_corridas.json").write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    errores = {"fallos_sin_postgresql_por_tipo": new["fallos_sin_postgresql_por_tipo"],
               "causas_no_correcto": new["causas_no_correcto"], "codigos_etapas": new["codigos_etapas"],
               "casos_por_transicion": {k: c["casos"] for k, c in comps.items()},
               "no_correctos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["dificultad"], "estado": c["estado_comparacion"],
                                 "explicacion": c.get("explicacion"), "estado_pipeline": c.get("estado_modelo_r"), "ruta": c.get("ruta"),
                                 "tipo_fallo": error_type(new["_recs"][c["id"]]) if c["estado_comparacion"] == "ERROR" else None}
                                for c in new["_casos"].values() if c["estado_comparacion"] != "CORRECTO"]}
    (d / "analisis_errores.json").write_text(json.dumps(errores, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------------ informe
    cols = labels + ["actual"]
    runs = [prevs[k] for k in labels] + [new]
    L = ["# Reevaluación de los 350 casos: Modelo R v1.7 tras las correcciones del pipeline", "",
         f"- Benchmark `{man['archivo']}` en `{man['commit'][:8]}` (último cambio del archivo: `{man['ultimo_cambio_archivo'][:8]}`), "
         f"SHA-256 CRLF `{man['sha256_crlf'][:16]}…`, {man['total']} casos con {man['ids_unicos']} ID únicos. Es idéntico al de las corridas anteriores: "
         f"{man['frente_a_evaluacion_anterior']['preguntas_distintas']} preguntas y {man['frente_a_evaluacion_anterior']['sql_gold_distintas']} SQL Gold distintas.",
         "- Adaptador `xiyansql_v17_json_v10_balanced_full`, con el SHA-256 idéntico al de las evaluaciones anteriores. Se evaluó el pipeline completo "
         "(OpenAI → RAG Milvus → XiYanSQL → validador → Neon de solo lectura), con el código actual.", "",
         "## Resumen", "", "| Indicador | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    rows = [("Casos", lambda r: str(r["N"])), ("Correctos", lambda r: str(r["CORRECTO"])), ("EX", lambda r: pct(r["EX"])),
            ("Incorrectos", lambda r: str(r["INCORRECTO"])), ("Errores", lambda r: str(r["ERROR"])),
            ("No comparables", lambda r: str(r["NO_COMPARABLE"])), ("Llegaron a PostgreSQL", lambda r: str(r["llegaron_a_postgresql"])),
            ("Reintentos", lambda r: str(r["reintentos"])),
            ("Latencia media del chatbot (ms)", lambda r: num(r["latencia_chatbot_ms"]["media"])),
            ("Latencia p50 / p95 del chatbot (ms)", lambda r: f"{num(r['latencia_chatbot_ms']['p50'])} / {num(r['latencia_chatbot_ms']['p95'])}"),
            ("Generación SQL p50 / p95 (ms)", lambda r: f"{num(r['latencia_generacion_sql_ms']['p50'])} / {num(r['latencia_generacion_sql_ms']['p95'])}"),
            ("Ejecución SQL en pipeline p50 / p95 (ms)", lambda r: f"{num(r['latencia_ejecucion_sql_en_pipeline_ms']['p50'])} / {num(r['latencia_ejecucion_sql_en_pipeline_ms']['p95'])}"),
            ("Tiempo total (min)", lambda r: str(r["tiempo_total_min"]))]
    for name, f in rows:
        L.append(f"| {name} | " + " | ".join(f(r) for r in runs) + " |")
    L += ["", "## Comparación por ID", "", "| Frente a | Δ EX (pp) | Mejoran | Empeoran | Siguen correctos | Siguen fallando | McNemar exacto p |",
          "|---|---|---|---|---|---|---|"]
    for k, c in comps.items():
        t = c["transiciones"]
        L.append(f"| {k} | {new['EX'] - prevs[k]['EX']:+.1f} | {t.get('mejora', 0)} | {t.get('empeora', 0)} | {t.get('igual_correcto', 0)} | "
                 f"{t.get('igual_no_correcto', 0)} | {c['mcnemar_exacto_p']} |")
    if base:
        t = base["transiciones"]
        L.append(f"| *referencia: {labels[-1]} frente a {labels[0]} (sin cambios en el sistema)* | {prevs[labels[-1]]['EX'] - prevs[labels[0]]['EX']:+.1f} | "
                 f"{t.get('mejora', 0)} | {t.get('empeora', 0)} | {t.get('igual_correcto', 0)} | {t.get('igual_no_correcto', 0)} | {base['mcnemar_exacto_p']} |")
    for k, c in comps.items():
        L += ["", f"Atribución (hipótesis) frente a {k}: mejoras {c['atribucion_mejoras']} · empeoras {c['atribucion_empeoras']}."]
    for k in ("por_modulo", "por_dificultad"):
        L += ["", f"## {'Por módulo' if k == 'por_modulo' else 'Por dificultad'}", "",
              "| Grupo | n | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
        for g, v in new[k].items():
            L.append(f"| {g} | {v['n']} | " + " | ".join(f"{r[k][g]['CORRECTO']} ({pct(100 * r[k][g]['EX'])})" for r in runs) + " |")
    L += ["", "## Errores y causas (corrida actual)", "",
          f"- Fallos sin ejecución en PostgreSQL, por tipo: {new['fallos_sin_postgresql_por_tipo']}.",
          f"- Causas de los casos no correctos: {new['causas_no_correcto']}.",
          f"- Códigos de etapa: {new['codigos_etapas']}.",
          f"- Reintentos por motivo: {new['reintentos_por_motivo']}.",
          f"- HTTP {new['http']} · estados del chatbot {new['estados_chatbot']} · respuestas con texto: {new['respuestas_con_texto']}/{new['N']}. "
          "La calidad de la explicación no forma parte de EX; EX compara solo las filas del SQL ejecutado."]
    if ctrl_doc:
        r = ctrl_doc["resumen"]
        L += ["", "## Control de datos (misma instantánea)", "",
              f"Se recomprobaron {r['recomprobados']} casos, ejecutando el SQL del pipeline y el Gold en la misma transacción REPEATABLE READ. "
              f"Correctos en la instantánea: {r['correctos_en_instantanea']}. Cambia el veredicto: {r['cambian_veredicto'] or 'ninguno'}. "
              f"La predicción difiere de la corrida en {len(r['pred_distinta_a_corrida'])} casos y el Gold difiere de gold_350 en {len(r['gold_distinto_a_gold_350'])}. "
              f"Errores del control: {r['errores_control'] or 'ninguno'}. El EX principal no se modifica."]
    L += ["", "## Meta", "", f"EX {pct(new['EX'])} frente a la meta del 60 %: {'CUMPLE' if new['EX'] >= 60 else 'NO CUMPLE'}.", "",
          "Archivos: comparacion_350.json, comparacion_corridas.json, analisis_errores.json, control_instantanea.json, gold_350.json, resultados_350.jsonl."]
    (d / "INFORME_EVALUACION_350_POST.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[6:24]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
