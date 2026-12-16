"""Exporta, para publicación, el experimento de ablación de Modelo R sin el adaptador QLoRA v1.7 (350 casos) frente a
la corrida ``control`` de la evaluación de estabilidad, y genera su reporte PDF.

    python ai-service/scripts/eval/exportar_modelo_r_sin_adaptador.py               # CSV + resumen.json + PDF
    python ai-service/scripts/eval/exportar_modelo_r_sin_adaptador.py --verificar   # comprueba lo publicado
    python ai-service/scripts/eval/exportar_modelo_r_sin_adaptador.py --recalcular  # recalcula desde el CSV publicado

Lee los archivos locales (ignorados por Git) de ``eval/sql/results/modelo_r_estabilidad/{control,sin_adaptador}/`` y
escribe en ``eval/sql/results/publicado/modelo_r_350_sin_adaptador/``:

- ``por_caso_y_configuracion.csv``: una fila por caso y configuración (2 × 350), con las mismas columnas que el CSV de
  las 7 corridas de estabilidad (ruta, estado, EX oficial, EX réplica, TS, aportes a VES y R-VES, categoría, SQL).
- ``resumen.json``: métricas, diferencias, tabla 2 × 2 y prueba exacta de McNemar, desgloses por ruta, módulo y
  dificultad, configuración, incidencias y SHA-256 de las fuentes.
- ``Reporte_Modelo_R_sin_adaptador_350.pdf``: el reporte (HTML -> PDF con Microsoft Edge headless), hecho solo con
  los datos publicados.

Como en la exportación de las 7 corridas, no se publican filas de PostgreSQL, respuestas en texto, cifras,
grabaciones de OpenAI ni rutas locales.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exportar_modelo_r_por_caso import (  # noqa: E402
    BENCHMARK, CONFIGURACION, RAIZ, a_csv, categoria, ex_replica, leer_json, leer_jsonl, sha256,
)

FUENTE = RAIZ / "eval/sql/results/modelo_r_estabilidad"
DESTINO = RAIZ / "eval/sql/results/publicado/modelo_r_350_sin_adaptador"
PDF = "Reporte_Modelo_R_sin_adaptador_350.pdf"
CONFIGS = {"qlora_v17": "control", "sin_adaptador": "sin_adaptador"}
ETIQUETA = {"qlora_v17": "Con QLoRA v1.7 (control)", "sin_adaptador": "Sin adaptador (modelo base)"}
ARCHIVOS = ("comparacion_350.json", "resultados_350.jsonl", "metricas_ves.json", "metricas_ts.json",
            "configuracion_ejecucion.json")
BINARIAS = ("EX_oficial", "EX_replica", "TS")
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def mcnemar_exacto(b: int, c: int) -> float:
    """p bilateral exacto: binomial(n = b + c, p = 0,5) sobre los casos discordantes."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def construir() -> dict[str, str]:
    filas, fuentes, metricas, conf = [], {}, {}, {}
    por = {}
    for clave, carpeta in CONFIGS.items():
        d = FUENTE / carpeta
        faltan = [n for n in ARCHIVOS if not (d / n).exists()]
        if faltan:
            raise SystemExit(f"{carpeta}: faltan {faltan} (archivos locales de la evaluación)")
        comp, ts, ves = (leer_json(d / n) for n in ("comparacion_350.json", "metricas_ts.json", "metricas_ves.json"))
        res = {r["id"]: r for r in leer_jsonl(d / "resultados_350.jsonl")}
        tsc, vesc = {c["id"]: c for c in ts["casos"]}, {c["id"]: c for c in ves["casos"]}
        assert len(comp["casos"]) == len(res) == len(tsc) == len(vesc) == 350, carpeta
        fuentes.update({f"{carpeta}/{n}": sha256(d / n) for n in ARCHIVOS})
        c = leer_json(d / "configuracion_ejecucion.json")
        conf[clave] = {"adaptador": c.get("adaptador_configurado"), "interprete": c.get("llm"), "rag": c.get("rag_mode"),
                       "base_de_datos": {k: (c.get("bd_inicio") or {}).get(k)
                                         for k in ("database", "transaction_read_only", "server_version")}}
        por[clave] = {}
        for caso in comp["casos"]:
            cid = caso["id"]
            r, t, v = res[cid], tsc[cid], vesc[cid]
            fila = {
                "configuracion": clave, "id": cid, "modulo": caso["modulo"], "dificultad": caso["dificultad"],
                "pregunta": caso["pregunta"], "ruta": r.get("ruta") or "", "estado_modelo_r": r.get("estado") or "",
                "http": r.get("http"), "estado_comparacion": caso["estado_comparacion"],
                "ex_oficial": int(caso["estado_comparacion"] == "CORRECTO"), "ex_replica": ex_replica(t),
                "ts": int(t["estado"] == "PASA"), "ts_estado": t["estado"],
                "ts_instancias": f"{t.get('instancias_superadas', 0)}/{t.get('instancias_validas', 0)}",
                "ves_aporte": round(v.get("aporte_ves", 0.0), 6), "rves_aporte": round(v.get("aporte_rves", 0.0), 6),
                "time_ratio": round(v.get("time_ratio", 0.0), 6),
                "categoria": categoria(caso.get("explicacion"), caso["estado_comparacion"]),
                "motivos_rechazo": "|".join(m if isinstance(m, str) else json.dumps(m, ensure_ascii=False)
                                            for m in r.get("motivos_rechazo") or []),
                "reintento": int(bool(r.get("reintento"))),
                "sql_generado": r.get("sql_generado") or "", "sql_validado": r.get("sql_validado") or "",
                "duracion_servidor_ms": r.get("duracion_servidor_ms"), "latencia_modelo_ms": r.get("latencia_modelo_ms"),
            }
            filas.append(fila)
            por[clave][cid] = fila
        lat = [f["latencia_modelo_ms"] for f in por[clave].values() if f["latencia_modelo_ms"]]
        metricas[clave] = {
            "EX_oficial": round(100 * sum(f["ex_oficial"] for f in por[clave].values()) / 350, 2),
            "EX_replica": round(100 * sum(f["ex_replica"] for f in por[clave].values()) / 350, 2),
            "VES": ves["VES"], "R_VES": ves["R_VES"], "TS": round(100 * ts["TS_sobre_total"], 2),
            "estados_comparacion": {k: v for k, v in comp["resumen"].items()
                                    if k in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")},
            "http_distinto_de_200": sum(f["http"] != 200 for f in por[clave].values()),
            "latencia_modelo_ms": {"casos_con_xiyansql": len(lat), "p50": statistics.median(lat),
                                   "p95": sorted(lat)[math.ceil(0.95 * len(lat)) - 1]},
        }
    ids = sorted(por["qlora_v17"])
    a, b = por["qlora_v17"], por["sin_adaptador"]
    pruebas = {}
    for m in BINARIAS:
        col = m.lower()
        n11 = sum(a[i][col] and b[i][col] for i in ids)
        n10 = sum(a[i][col] and not b[i][col] for i in ids)
        n01 = sum(not a[i][col] and b[i][col] for i in ids)
        n00 = 350 - n11 - n10 - n01
        pruebas[m] = {"diferencia_pp": round(metricas["qlora_v17"][m] - metricas["sin_adaptador"][m], 2),
                      "ambas_aciertan": n11, "solo_qlora_v17": n10, "solo_sin_adaptador": n01, "ninguna": n00,
                      "mcnemar_p_exacto": float(f"{mcnemar_exacto(n10, n01):.3g}")}
    for m in ("VES", "R_VES"):
        pruebas[m] = {"diferencia": round(metricas["qlora_v17"][m] - metricas["sin_adaptador"][m], 2)}

    def desglose(campo):
        out = {}
        for i in ids:
            x = out.setdefault(a[i][campo], {"casos": 0, "EX_oficial_qlora_v17": 0, "EX_oficial_sin_adaptador": 0,
                                             "TS_qlora_v17": 0, "TS_sin_adaptador": 0})
            x["casos"] += 1
            x["EX_oficial_qlora_v17"] += a[i]["ex_oficial"]; x["EX_oficial_sin_adaptador"] += b[i]["ex_oficial"]
            x["TS_qlora_v17"] += a[i]["ts"]; x["TS_sin_adaptador"] += b[i]["ts"]
        return dict(sorted(out.items()))

    causas = {}
    for i in ids:
        if a[i]["ex_oficial"] and not b[i]["ex_oficial"]:
            k = f"{b[i]['estado_comparacion']}: {b[i]['categoria']}"
            causas[k] = causas.get(k, 0) + 1
    rehechos = FUENTE / "sin_adaptador" / "rehechos_fallidos.jsonl"
    repetidos = sorted({r["id"] for r in leer_jsonl(rehechos)}) if rehechos.exists() else []
    resumen = {
        "descripcion": "Ablación de Modelo R en el benchmark congelado de 350 casos: el mismo pipeline con XiYanSQL "
                       "sin el adaptador QLoRA v1.7 frente a la corrida 'control' de la evaluación de estabilidad.",
        "diseno": {
            "igual_en_ambas": [
                "interpretaciones: reproducción estricta de las grabadas en corrida_1 (sin llamadas nuevas a OpenAI)",
                "réplica congelada de PostgreSQL 16 (erp_congelada, solo lectura), Gold, comparador, VES/R-VES y TS",
                "perfil 'final' de ai-service/scripts/perf/perfiles_modelo_r.json",
                "XiYanSQL-QwenCoder-7B-2504 cuantizado NF4, mismo tokenizador y plantilla (los de v1.7)",
                "decodificación voraz: do_sample=False, num_beams=1, max_new_tokens=256; tiempo límite 15 s",
            ],
            "unica_diferencia": "control: modelo base + adaptador QLoRA v1.7 (xiyansql_v17_json_v10_balanced_full); "
                                "sin_adaptador: solo el modelo base (xiyansql_base_sin_adaptador)",
            "configuracion_del_pipeline": CONFIGURACION,
        },
        "metricas": metricas,
        "comparacion": pruebas,
        "causas_sin_adaptador_en_casos_que_solo_acierta_v17": dict(sorted(causas.items(), key=lambda x: -x[1])),
        "por_ruta": desglose("ruta"),
        "por_modulo": desglose("modulo"),
        "por_dificultad": desglose("dificultad"),
        "configuracion_por_ejecucion": conf,
        "incidencias": (f"{len(repetidos)} casos ({', '.join(repetidos)}) agotaron el tiempo límite durante un corte de "
                        "energía (GPU con batería) y se repitieron en las mismas condiciones; el resto de la corrida no "
                        "tuvo ningún HTTP distinto de 200. Un primer intento de repetición no llegó a generar SQL porque "
                        "el servicio aún no había cargado el modelo; se descartó y se repitió.") if repetidos else "ninguna",
        "benchmark_sha256": sha256(BENCHMARK),
        "fuentes_sha256": fuentes,
    }
    return {"por_caso_y_configuracion.csv": a_csv(filas, list(filas[0])),
            "resumen.json": json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"}


# ---------------------------------------------------------------- PDF (solo con los datos publicados)
CSS = """body{font-family:Segoe UI,Arial,sans-serif;font-size:10.5px;color:#222;margin:0}
h1{font-size:19px;margin:0 0 6px}h2{font-size:14.5px;margin:16px 0 6px}h3{font-size:12px;margin:0 0 4px}
p{margin:4px 0}.muted{color:#777}.small{font-size:9.5px}
table{border-collapse:collapse;margin:4px 0}td,th{border:1px solid #ccc;padding:2px 6px;text-align:left;vertical-align:top}
th{background:#f2f2f2}td.n{text-align:right}.ok{color:#1a7f37;font-weight:bold}.ko{color:#c0392b;font-weight:bold}
.case{border:1px solid #ccc;border-radius:4px;padding:6px 8px;margin:0 0 8px;page-break-inside:avoid}
.meta{color:#666;font-size:9.5px;margin-bottom:3px}
pre{white-space:pre-wrap;word-break:break-all;background:#f5f5f5;padding:4px;font-size:8.8px;margin:2px 0}
.cols{display:flex;gap:8px}.cols>div{flex:1;min-width:0}table.casos td,table.casos th{font-size:8.6px;padding:1px 4px}
@page{size:A4;margin:14mm 12mm}"""


def _e(s) -> str:
    return html.escape("" if s is None else str(s))


def _tabla(cab: list[str], filas: list[list], num_desde: int = 1, cls: str = "") -> str:
    h = "".join(f"<th>{_e(c)}</th>" for c in cab)
    cuerpo = "".join("<tr>" + "".join(f"<td class='{'n' if j >= num_desde else ''}'>{v}</td>" for j, v in enumerate(f))
                     + "</tr>" for f in filas)
    return f"<table class='{cls}'><thead><tr>{h}</tr></thead><tbody>{cuerpo}</tbody></table>"


def _pct(x: int, n: int) -> str:
    return f"{x} ({100 * x / n:.1f} %)" if n else "-"


def _marca(v) -> str:
    return "<span class='ok'>&#10003;</span>" if int(v) else "<span class='ko'>&#10007;</span>"


def generar_pdf(resumen: dict, filas: list[dict]) -> Path:
    m, c = resumen["metricas"], resumen["comparacion"]
    q, s = m["qlora_v17"], m["sin_adaptador"]
    por = {k: {f["id"]: f for f in filas if f["configuracion"] == k} for k in CONFIGS}
    ids = sorted(por["qlora_v17"])
    p = [f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Modelo R sin adaptador QLoRA (350 casos)"
         f"</title><style>{CSS}</style></head><body>"]
    p.append("<h1>Modelo R sin el adaptador QLoRA v1.7: ablación en el benchmark congelado de 350 casos</h1>")
    p.append("<p>Mide cuánto aporta el ajuste QLoRA v1.7 de XiYanSQL dentro del asistente híbrido completo. Se compara "
             "la corrida <b>control</b> de la evaluación de estabilidad (modelo base + QLoRA v1.7) con una corrida en la "
             "que XiYanSQL usa <b>solo el modelo base</b>. Todo lo demás es idéntico.</p>")
    p.append("<h2>1. Diseño</h2><ul>" + "".join(f"<li>{_e(x)}</li>" for x in resumen["diseno"]["igual_en_ambas"]) +
             f"</ul><p><b>Única diferencia:</b> {_e(resumen['diseno']['unica_diferencia'])}.</p>"
             f"<p class='small muted'>{_e(resumen['diseno']['configuracion_del_pipeline'])}</p>")
    p.append("<h2>2. Resultados</h2>")
    filas_m = []
    for k, nombre in (("EX_oficial", "EX oficial (Gold en Neon)"), ("EX_replica", "EX réplica congelada"),
                      ("VES", "VES"), ("R_VES", "R-VES"), ("TS", "TS (test-suite)")):
        x = c[k]
        unidad = " %" if k in BINARIAS else ""
        dif = x.get("diferencia_pp", x.get("diferencia"))
        extra = ([str(x["solo_qlora_v17"]), str(x["solo_sin_adaptador"]), f"{x['mcnemar_p_exacto']:.2g}"]
                 if k in BINARIAS else ["-", "-", "-"])
        filas_m.append([nombre, f"{q[k]}{unidad}", f"{s[k]}{unidad}", f"+{dif}" + (" pp" if unidad else ""), *extra])
    p.append(_tabla(["Métrica", ETIQUETA["qlora_v17"], ETIQUETA["sin_adaptador"], "Diferencia",
                     "Solo acierta v1.7", "Solo acierta base", "McNemar p exacto"], filas_m))
    p.append("<p class='small muted'>McNemar exacto bilateral sobre los casos discordantes (mismos 350 casos en ambas "
             "configuraciones). VES y R-VES no son binarias por caso, por eso no llevan prueba de McNemar.</p>")
    t = c["EX_oficial"]
    p.append("<h3>Tabla 2 × 2 de EX oficial</h3>" + _tabla(
        ["", "Sin adaptador acierta", "Sin adaptador falla"],
        [["QLoRA v1.7 acierta", t["ambas_aciertan"], t["solo_qlora_v17"]],
         ["QLoRA v1.7 falla", t["solo_sin_adaptador"], t["ninguna"]]]))
    est = [[ETIQUETA[k], *(m[k]["estados_comparacion"].get(e, 0) for e in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")),
            m[k]["latencia_modelo_ms"]["p50"], m[k]["latencia_modelo_ms"]["p95"]] for k in CONFIGS]
    p.append("<h3>Estados del comparador y latencia de XiYanSQL</h3>" + _tabla(
        ["Configuración", "Correcto", "Incorrecto", "Error", "No comparable", "Latencia p50 ms", "Latencia p95 ms"], est))

    def bloque(titulo, clave):
        rows = []
        for nombre, x in resumen[clave].items():
            n = x["casos"]
            rows.append([_e(nombre), n, _pct(x["EX_oficial_qlora_v17"], n), _pct(x["EX_oficial_sin_adaptador"], n),
                         _pct(x["TS_qlora_v17"], n), _pct(x["TS_sin_adaptador"], n)])
        return f"<div style='page-break-inside:avoid'><h3>{titulo}</h3>" + _tabla([clave.replace("por_", "").capitalize(), "Casos", "EX oficial v1.7",
                                              "EX oficial base", "TS v1.7", "TS base"], rows) + "</div>"

    causas = resumen["causas_sin_adaptador_en_casos_que_solo_acierta_v17"]
    p.append(f"<h3>Por qué falla el modelo base en los {c['EX_oficial']['solo_qlora_v17']} casos que solo acierta v1.7"
             "</h3>" + _tabla(["Resultado sin adaptador (comparador o validador)", "Casos"],
                              [[_e(k), v] for k, v in causas.items()]))
    p.append("<h2>3. Desgloses</h2>" + bloque("Por ruta del pipeline", "por_ruta") +
             "<p class='small muted'>Las rutas <i>metrica</i> y <i>saldo</i> no usan XiYanSQL (motor determinista): dan el "
             "mismo resultado en ambas configuraciones y en EX oficial figuran como no comparables.</p>" +
             bloque("Por módulo", "por_modulo") + bloque("Por dificultad", "por_dificultad"))
    p.append("<h2>4. Lectura</h2><ul>"
             f"<li>Sin el adaptador, EX oficial baja {c['EX_oficial']['diferencia_pp']} pp y TS baja "
             f"{c['TS']['diferencia_pp']} pp. En EX oficial, v1.7 acierta {c['EX_oficial']['solo_qlora_v17']} casos que el "
             f"modelo base falla, y el modelo base solo acierta {c['EX_oficial']['solo_sin_adaptador']} que v1.7 falla "
             f"(p = {c['EX_oficial']['mcnemar_p_exacto']:.2g}).</li>"
             + (f"<li>De esos {c['EX_oficial']['solo_qlora_v17']} casos, en "
                f"{sum(v for k, v in causas.items() if 'distinto orden' in k)} el modelo base devuelve las mismas filas en "
                "otro orden (el comparador exige el orden cuando el SQL Gold define ORDER BY), en "
                f"{sum(v for k, v in causas.items() if k.startswith('ERROR'))} el validador rechaza su SQL y en "
                f"{sum(v for k, v in causas.items() if 'cifras distintas' in k)} las cifras son distintas. El adaptador "
                "aporta sobre todo las convenciones del ERP (orden, filtros registrados, alias) además de la "
                "corrección del cálculo.</li>")
             + "".join(f"<li>Ruta <i>{_e(r)}</i> ({x['casos']} casos): EX oficial {x['EX_oficial_qlora_v17']} con v1.7 "
                       f"y {x['EX_oficial_sin_adaptador']} sin adaptador.</li>"
                       for r, x in resumen["por_ruta"].items() if r in ("ampliada", "entrenada")) +
             "<li>La caída de TS es mayor que la de EX: parte del SQL del modelo base acierta en la base real pero no "
             "en las bases aleatorias de la test-suite, es decir, acierta por los datos y no por la lógica.</li>"
             "<li>Es una corrida por configuración. XiYanSQL usa decodificación voraz y las interpretaciones son las "
             "mismas grabadas; la variabilidad del intérprete se midió aparte en las 7 corridas de estabilidad "
             "(EX oficial 81,88 ± 0,99).</li></ul>")
    p.append(f"<p class='small'><b>Incidencias:</b> {_e(resumen['incidencias'])}</p>")
    p.append(f"<p class='small muted'>Benchmark SHA-256 {resumen['benchmark_sha256']}. Datos: "
             "eval/sql/results/publicado/modelo_r_350_sin_adaptador/ (por_caso_y_configuracion.csv, resumen.json). "
             "No incluye filas de la base ni cifras de las respuestas.</p>")

    disc = [i for i in ids if por["qlora_v17"][i]["ex_oficial"] != por["sin_adaptador"][i]["ex_oficial"]]
    p.append(f"<h2 style='page-break-before:always'>Anexo A. Casos en que difiere EX oficial ({len(disc)})</h2>")
    for i in disc:
        x, y = por["qlora_v17"][i], por["sin_adaptador"][i]
        gana = "v1.7" if int(x["ex_oficial"]) else "modelo base"
        p.append(f"<div class='case'><h3>{_e(i)} · {_e(x['pregunta'])}</h3><div class='meta'>Módulo {_e(x['modulo'])} · "
                 f"{_e(x['dificultad'])} · ruta {_e(x['ruta'])} · acierta solo {gana}</div><div class='cols'>")
        for k, f in (("qlora_v17", x), ("sin_adaptador", y)):
            p.append(f"<div><b>{ETIQUETA[k]}</b>: {_e(f['estado_comparacion'])}"
                     + (f" · {_e(f['categoria'])}" if f["categoria"] else "")
                     + (f" · rechazo: {_e(f['motivos_rechazo'])}" if f["motivos_rechazo"] else "")
                     + f"<pre>{_e(f['sql_validado'] or f['sql_generado'] or '(sin SQL)')}</pre></div>")
        p.append("</div></div>")
    p.append(f"<h2 style='page-break-before:always'>Anexo B. Resultado por caso (350)</h2>")
    filas_c = [[_e(i), _e(por["qlora_v17"][i]["modulo"]), _e(por["qlora_v17"][i]["dificultad"]),
                _e(por["qlora_v17"][i]["ruta"]),
                *(_marca(por[k][i][col]) for col in ("ex_oficial", "ex_replica", "ts") for k in CONFIGS)] for i in ids]
    p.append(_tabla(["Caso", "Módulo", "Dificultad", "Ruta", "EX ofi. v1.7", "EX ofi. base", "EX rép. v1.7",
                     "EX rép. base", "TS v1.7", "TS base"], filas_c, num_desde=99, cls="casos"))
    p.append("</body></html>")
    edge = next((e for e in EDGE if Path(e).exists()), None)
    if edge is None:
        raise SystemExit("No se encontró Microsoft Edge para generar el PDF")
    destino = DESTINO / PDF
    with tempfile.TemporaryDirectory() as tmp:
        h = Path(tmp) / "reporte.html"
        h.write_text("".join(p), encoding="utf-8")
        subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={destino}",
                        h.as_uri()], check=False, capture_output=True, timeout=600)
    if not destino.exists():
        raise SystemExit("El PDF no se generó")
    return destino


def recalcular_publicado() -> int:
    resumen = leer_json(DESTINO / "resumen.json")
    filas = list(csv.DictReader((DESTINO / "por_caso_y_configuracion.csv").open(encoding="utf-8")))
    errores = []
    por = {k: {f["id"]: f for f in filas if f["configuracion"] == k} for k in CONFIGS}
    for k, fs in por.items():
        calc = {"EX_oficial": round(100 * sum(int(f["ex_oficial"]) for f in fs.values()) / len(fs), 2),
                "EX_replica": round(100 * sum(int(f["ex_replica"]) for f in fs.values()) / len(fs), 2),
                "TS": round(100 * sum(int(f["ts"]) for f in fs.values()) / len(fs), 2),
                "VES": round(100 * sum(float(f["ves_aporte"]) for f in fs.values()) / len(fs), 2),
                "R_VES": round(100 * sum(float(f["rves_aporte"]) for f in fs.values()) / len(fs), 2)}
        for m, v in calc.items():
            if abs(v - resumen["metricas"][k][m]) > 0.011:
                errores.append(f"{k} {m}: {v} != {resumen['metricas'][k][m]}")
        print(k, calc)
    for m in BINARIAS:
        col = m.lower()
        b = sum(int(por["qlora_v17"][i][col]) and not int(por["sin_adaptador"][i][col]) for i in por["qlora_v17"])
        c = sum(not int(por["qlora_v17"][i][col]) and int(por["sin_adaptador"][i][col]) for i in por["qlora_v17"])
        p = float(f"{mcnemar_exacto(b, c):.3g}")
        esperado = resumen["comparacion"][m]
        if (b, c, p) != (esperado["solo_qlora_v17"], esperado["solo_sin_adaptador"], esperado["mcnemar_p_exacto"]):
            errores.append(f"{m}: {(b, c, p)} no coincide")
        print(m, {"solo_qlora_v17": b, "solo_sin_adaptador": c, "mcnemar_p_exacto": p})
    print("Coincide con resumen.json" if not errores else "\n".join(errores))
    return 1 if errores else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true", help="no escribe; falla si lo publicado no coincide")
    ap.add_argument("--recalcular", action="store_true", help="recalcula las cifras desde el CSV publicado")
    ap.add_argument("--sin-pdf", action="store_true", help="no regenera el PDF")
    args = ap.parse_args()
    if args.recalcular:
        return recalcular_publicado()
    archivos = construir()
    if args.verificar:
        distintos = [n for n, t in archivos.items()
                     if not (DESTINO / n).exists() or (DESTINO / n).read_text(encoding="utf-8") != t]
        print("Coincide" if not distintos else f"Distintos: {distintos}")
        return 1 if distintos else 0
    DESTINO.mkdir(parents=True, exist_ok=True)
    for n, t in archivos.items():
        (DESTINO / n).write_text(t, encoding="utf-8", newline="\n")
    if not args.sin_pdf:
        filas = list(csv.DictReader(io_text(archivos["por_caso_y_configuracion.csv"])))
        print("PDF:", generar_pdf(json.loads(archivos["resumen.json"]), filas).relative_to(RAIZ))
    print(json.dumps(json.loads(archivos["resumen.json"])["comparacion"], ensure_ascii=False, indent=1))
    return 0


def io_text(texto: str):
    import io
    return io.StringIO(texto)


if __name__ == "__main__":
    sys.exit(main())
