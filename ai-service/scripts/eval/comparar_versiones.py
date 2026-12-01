"""Resumen de ejecución + comparación v1.7 vs v2.1 (solo lee resultados y comparaciones ya guardados).

    python comparar_versiones.py <dir_v17> <dir_v21>
Escribe en <dir_v21>: resumen_ejecucion.json, comparacion_v17_vs_v21.json, INFORME_V21_60.md
"""
import json
import sys
from collections import Counter
from pathlib import Path

STATES = ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")


def load_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def categoria(c):
    """Categoría automática a partir de la explicación del comparador (mismo texto para ambas versiones)."""
    if c["estado_comparacion"] == "ERROR":
        return "rechazo_validacion"
    if c["estado_comparacion"] != "INCORRECTO":
        return None
    e = c.get("explicacion", "")
    if "distinto orden" in e:
        return "orden"
    if c.get("gold_contenido_en_modelo_r"):
        return "columnas_extra_con_gold_contenido"
    for key, cat in (("Modelo R sin filas", "sin_filas"), ("PostgreSQL sin filas", "filas_de_mas"),
                     ("columnas distintas", "columnas_distintas"), ("cantidad de filas", "cantidad_filas"),
                     ("NULL distintos", "null_vs_valor"), ("orden", "orden"), ("cifras distintas", "cifras_distintas"),
                     ("valores distintos", "valores_distintos")):
        if key in e:
            return cat
    return "otro"


def resumen_ejecucion(res, cfg):
    llegan = [r for r in res if r.get("ejecuciones_pg")]
    t = [r["duracion_cliente_ms"] for r in res]
    return {
        "intentados": len(res), "pendientes": 60 - len(res),
        "http": dict(Counter(str(r["http"]) for r in res)),
        "llegaron_a_postgresql": len(llegan), "ejecutadas_ok": len(llegan),
        "estados": dict(Counter(r["estado"] for r in res)),
        "rechazos_validacion": [r["id"] for r in res if r.get("motivos_rechazo")],
        "reintentos": sum(1 for r in res if r.get("reintento")),
        "rutas": dict(Counter(str(r.get("ruta")) for r in res)),
        "adaptadores_informados": dict(Counter(str(r.get("adaptador")) for r in res)),
        "errores_cliente": sum(1 for r in res if r.get("error")),
        "tiempo_total_ms": sum(t), "tiempo_medio_ms": round(sum(t) / len(t)), "tiempo_max_ms": max(t),
        "bd_inicio": cfg.get("bd_inicio", {}).get("now"), "bd_fin": cfg.get("bd_fin", {}).get("now"),
        "wal_lsn": [cfg.get("bd_inicio", {}).get("wal_lsn"), cfg.get("bd_fin", {}).get("wal_lsn")],
    }


def main(d17, d21):
    d17, d21 = Path(d17), Path(d21)
    res21, cfg21 = load_jsonl(d21 / "resultados_60.jsonl"), json.loads((d21 / "configuracion_ejecucion.json").read_text(encoding="utf-8"))
    cfg17 = json.loads((d17 / "configuracion_ejecucion.json").read_text(encoding="utf-8"))
    rx = resumen_ejecucion(res21, cfg21)
    (d21 / "resumen_ejecucion.json").write_text(json.dumps(rx, ensure_ascii=False, indent=1), encoding="utf-8")

    c17 = {c["id"]: c for c in json.loads((d17 / "comparacion_60.json").read_text(encoding="utf-8"))["casos"]}
    comp21 = json.loads((d21 / "comparacion_60.json").read_text(encoding="utf-8"))
    c21 = {c["id"]: c for c in comp21["casos"]}
    casos, trans = [], Counter()
    for cid in sorted(c21):
        a, b = c17[cid], c21[cid]
        ok17, ok21 = a["estado_comparacion"] == "CORRECTO", b["estado_comparacion"] == "CORRECTO"
        cambio = "mejora" if ok21 and not ok17 else "empeora" if ok17 and not ok21 else "igual_correcto" if ok21 else "igual_no_correcto"
        trans[cambio] += 1
        casos.append({"id": cid, "modulo": b["modulo"], "dificultad": b["dificultad"], "pregunta": b["pregunta"],
                      "v17": a["estado_comparacion"], "v21": b["estado_comparacion"], "cambio": cambio,
                      "categoria_v17": categoria(a), "categoria_v21": categoria(b),
                      "explicacion_v21": b.get("explicacion", ""),
                      "sql_v21": (b.get("modelo_r") or {}).get("sql_ejecutado")})
    r17 = json.loads((d17 / "comparacion_60.json").read_text(encoding="utf-8"))["resumen"]
    r21 = comp21["resumen"]
    cat = {v: dict(Counter(c[f"categoria_{v}"] for c in casos if c[f"categoria_{v}"])) for v in ("v17", "v21")}
    out = {
        "referencia": comp21["referencia"],
        "condiciones": {
            "v17": {"adaptador": cfg17["adaptador_configurado"], "ventana_bd": [cfg17["bd_inicio"]["now"], cfg17.get("bd_fin", {}).get("now")],
                    "wal_lsn": [cfg17["bd_inicio"].get("wal_lsn"), cfg17.get("bd_fin", {}).get("wal_lsn")]},
            "v21": {"adaptador": cfg21["adaptador_configurado"], "ventana_bd": [rx["bd_inicio"], rx["bd_fin"]], "wal_lsn": rx["wal_lsn"]},
            "mismo_perfil": {k: (cfg17.get(k), cfg21.get(k)) for k in ("llm", "rag_mode", "perf_opt", "perf_cache", "rol", "usuario_evaluador")},
        },
        "ex": {"v17": r17["EX_sobre_60"], "v21": r21["EX_sobre_60"]},
        "estados": {"v17": {s: r17[s] for s in STATES}, "v21": {s: r21[s] for s in STATES}},
        "transiciones": dict(trans),
        "por_modulo": {"v17": r17["por_modulo"], "v21": r21["por_modulo"]},
        "por_dificultad": {"v17": r17["por_dificultad"], "v21": r21["por_dificultad"]},
        "categorias_error": cat,
        "casos": casos,
    }
    (d21 / "comparacion_v17_vs_v21.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    pct = lambda x: f"{x * 100:.1f} %".replace(".", ",")
    md = ["# Modelo R v2.1 — TEST-001..060 (comparación con PostgreSQL directo y v1.7)", "",
          f"- Referencia: `{comp21['referencia']['reporte']}` @ `{comp21['referencia']['commit'][:8]}` (solo `gold_rows`), mismo criterio EX estricto que v1.7.",
          f"- Ejecución v2.1: {rx['intentados']}/60, {rx['llegaron_a_postgresql']} en PostgreSQL, estados {rx['estados']}, tiempo {rx['tiempo_total_ms'] / 1000:.0f} s.",
          f"- Ventanas BD: v1.7 {out['condiciones']['v17']['ventana_bd']} · v2.1 {out['condiciones']['v21']['ventana_bd']}; WAL v2.1 {rx['wal_lsn']}.",
          "", f"**EX v1.7 = {pct(r17['EX_sobre_60'])} ({r17['CORRECTO']}/60) · EX v2.1 = {pct(r21['EX_sobre_60'])} ({r21['CORRECTO']}/60)**", "",
          f"Transiciones: {dict(trans)}", "", "| Grupo | n | v1.7 | v2.1 |", "|---|---|---|---|"]
    for g in ("por_modulo", "por_dificultad"):
        for k, v in r21[g].items():
            a = r17[g][k]
            md.append(f"| {k} | {v['n']} | {a['CORRECTO']} ({pct(a['EX'])}) | {v['CORRECTO']} ({pct(v['EX'])}) |")
    md += ["", f"Categorías de error v1.7: {cat['v17']}", f"Categorías de error v2.1: {cat['v21']}", "",
           "| ID | Mód. | Dif. | v1.7 | v2.1 | Cambio | Explicación v2.1 |", "|---|---|---|---|---|---|---|"]
    for c in casos:
        md.append(f"| {c['id']} | {c['modulo']} | {c['dificultad']} | {c['v17']} | {c['v21']} | {c['cambio']} | {c['explicacion_v21']} |")
    (d21 / "INFORME_V21_60.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("ex", "estados", "transiciones", "categorias_error")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
