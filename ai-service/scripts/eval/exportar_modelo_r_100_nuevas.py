"""Exporta, para publicación, la evaluación de Modelo R en las 100 preguntas nuevas selladas
(``eval/modelo_r_100_nuevas/``): 5 corridas con XiYanSQL + QLoRA v1.7 y 1 sin adaptador, y genera el reporte PDF.

    python ai-service/scripts/eval/exportar_modelo_r_100_nuevas.py               # CSV + resumen.json + PDF
    python ai-service/scripts/eval/exportar_modelo_r_100_nuevas.py --verificar   # comprueba lo publicado
    python ai-service/scripts/eval/exportar_modelo_r_100_nuevas.py --recalcular  # recalcula desde los CSV publicados

Lee los archivos locales (ignorados por Git) de ``eval/sql/results/modelo_r_100_nuevas/<corrida>/`` y escribe en
``eval/sql/results/publicado/modelo_r_100_nuevas/``:

- ``por_caso_y_corrida.csv``: una fila por caso y corrida (6 × 100): pregunta, ruta, estado, EX, TS, aportes a VES y
  R-VES, causa del fallo (comparador o validador), SQL generado y validado, respuesta del asistente y latencias.
- ``matriz_ex.csv`` y ``matriz_ts.csv``: una fila por caso con el resultado 1/0 de cada corrida.
- ``resumen.json``: métricas por corrida, media ± DE de las 5 corridas con adaptador, estabilidad por pregunta,
  comparación pareada corrida_1 frente a sin_adaptador (McNemar exacto), causas de fallo, configuración, semillas,
  costo del intérprete, validación de la réplica y SHA-256 de las fuentes.
- ``Reporte_Modelo_R_100_nuevas.pdf``.

A diferencia de las exportaciones del benchmark de 350, aquí sí se publica la respuesta del asistente: las 100 preguntas
devuelven un único valor y ``eval/modelo_r_100_nuevas/referencias.json`` ya publica esas cifras. No se publican filas
de la base completas, trazas, grabaciones de OpenAI ni rutas locales.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import statistics
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exportar_modelo_r_por_caso import a_csv, categoria, leer_json, leer_jsonl  # noqa: E402
from exportar_modelo_r_sin_adaptador import CSS, EDGE, _e, _marca, _tabla, mcnemar_exacto  # noqa: E402

RAIZ = Path(__file__).resolve().parents[3]
FUENTE = RAIZ / "eval/sql/results/modelo_r_100_nuevas"
# Versión sellada que se evaluó: la primera (commit 7c4bc0a). El commit 3cde833 de develop la sustituyó por otras
# 100 preguntas, así que el conjunto se lee siempre de ese commit y no del árbol de trabajo.
CONJUNTO_COMMIT = "7c4bc0a"
CONJUNTO_RUTA = "eval/modelo_r_100_nuevas"
CONJUNTO_SHA = {"entrada.json": "c38063e25c48", "referencias.json": "455310de123a"}
DESTINO = RAIZ / "eval/sql/results/publicado/modelo_r_100_nuevas"
PDF = "Reporte_Modelo_R_100_nuevas.pdf"
CON = [f"corrida_{i}" for i in range(1, 6)]
TODAS = CON + ["sin_adaptador"]
ARCHIVOS = ("comparacion_100.json", "resultados_100.jsonl", "metricas_ves.json", "metricas_ts.json",
            "configuracion_ejecucion.json")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def conjunto_bytes(nombre: str) -> bytes:
    """Archivo del conjunto tal como estaba sellado en CONJUNTO_COMMIT."""
    datos = subprocess.run(["git", "-C", str(RAIZ), "show", f"{CONJUNTO_COMMIT}:{CONJUNTO_RUTA}/{nombre}"],
                           check=True, capture_output=True).stdout
    esperado = CONJUNTO_SHA.get(nombre)
    if esperado and not hashlib.sha256(datos).hexdigest().startswith(esperado):
        raise SystemExit(f"{nombre} de {CONJUNTO_COMMIT} no coincide con la versión evaluada")
    return datos


def conjunto_json(nombre: str):
    return json.loads(conjunto_bytes(nombre).decode("utf-8"))


def _dec(v):
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError):
        return None


def solo_redondeo(gold_filas, filas) -> bool:
    """Diagnóstico (no cambia EX): un valor único que coincide con el Gold al redondear a 2 decimales."""
    if not (len(gold_filas) == len(filas) == 1 and len(gold_filas[0]) == len(filas[0]) == 1):
        return False
    a, b = _dec(gold_filas[0][0]), _dec(filas[0][0])
    return a is not None and b is not None and a != b and a.quantize(Decimal("0.01")) == b.quantize(Decimal("0.01"))


def estadisticas(v):
    return {"media": round(statistics.mean(v), 3), "de_muestral": round(statistics.stdev(v), 3), "min": min(v), "max": max(v)}


def construir() -> dict[str, str]:
    gold = {g["id"]: g for g in leer_json(FUENTE / "datos" / "gold_100.json")["casos"]}
    validacion = leer_json(FUENTE / "datos" / "validacion_gold.json")
    ledger = leer_jsonl(FUENTE / "presupuesto.jsonl")
    filas, fuentes, metricas, conf, por = [], {}, {}, {}, {}
    ts_param = None
    for corrida in TODAS:
        d = FUENTE / corrida
        faltan = [n for n in ARCHIVOS if not (d / n).exists()]
        if faltan:
            raise SystemExit(f"{corrida}: faltan {faltan} (archivos locales de la evaluación)")
        comp, ves, ts = (leer_json(d / n) for n in ("comparacion_100.json", "metricas_ves.json", "metricas_ts.json"))
        res = {r["id"]: r for r in leer_jsonl(d / "resultados_100.jsonl")}
        tsc, vesc = {c["id"]: c for c in ts["casos"]}, {c["id"]: c for c in ves["casos"]}
        assert len(comp["casos"]) == len(res) == len(tsc) == len(vesc) == 100, corrida
        fuentes.update({f"{corrida}/{n}": sha256(d / n) for n in ARCHIVOS})
        ts_param = ts_param or {"parametros": ts["parametros"], "suite_sha256": ts["suite_sha256"]}
        c = leer_json(d / "configuracion_ejecucion.json")
        llamadas = [x for x in ledger if x["corrida"] == corrida]
        conf[corrida] = {
            "adaptador": c.get("adaptador_configurado"), "interprete": c.get("llm"), "rag": c.get("rag_mode"),
            "interpretaciones": "grabadas (corrida_1)" if corrida == "corrida_1" else (
                "reproducción estricta de corrida_1" if corrida == "sin_adaptador" else "en vivo"),
            "base_de_datos": {k: (c.get("bd_inicio") or {}).get(k) for k in ("database", "transaction_read_only", "server_version")},
            "inicio": (c.get("bd_inicio") or {}).get("now"), "fin": (c.get("bd_fin") or {}).get("now"),
            "llamadas_openai": len(llamadas), "tokens_entrada": sum(x["tokens_entrada"] for x in llamadas),
            "tokens_salida": sum(x["tokens_salida"] for x in llamadas),
            "costo_usd": str(sum((Decimal(x["costo"]) for x in llamadas), Decimal("0"))),
        }
        por[corrida] = {}
        for caso in comp["casos"]:
            cid = caso["id"]
            r, t, v = res[cid], tsc[cid], vesc[cid]
            ej = (r.get("ejecuciones_pg") or [])
            fila = {
                "corrida": corrida, "id": cid, "modulo": caso["modulo"], "dificultad": caso["dificultad"],
                "pregunta": caso["pregunta"], "ruta": r.get("ruta") or "", "estado_modelo_r": r.get("estado") or "",
                "http": r.get("http"), "estado_comparacion": caso["estado_comparacion"],
                "ex": int(caso["estado_comparacion"] == "CORRECTO"), "ts": int(t["estado"] == "PASA"),
                "ts_estado": t["estado"], "ts_instancias": f"{t.get('instancias_superadas', 0)}/{t.get('instancias_validas', 0)}",
                "ves_aporte": round(v.get("aporte_ves", 0.0), 6), "rves_aporte": round(v.get("aporte_rves", 0.0), 6),
                "categoria": categoria(caso.get("explicacion"), caso["estado_comparacion"]),
                "motivos_rechazo": "|".join(m if isinstance(m, str) else json.dumps(m, ensure_ascii=False)
                                            for m in r.get("motivos_rechazo") or []),
                "difiere_solo_por_redondeo": int(caso["estado_comparacion"] == "INCORRECTO" and bool(ej)
                                                 and solo_redondeo(gold[cid]["filas"], ej[-1]["filas"])),
                "reintento": int(bool(r.get("reintento"))), "consultas_ejecutadas": len(ej),
                "sql_generado": r.get("sql_generado") or "", "sql_validado": r.get("sql_validado") or "",
                "respuesta": r.get("respuesta_texto") or "",
                "duracion_servidor_ms": r.get("duracion_servidor_ms"), "latencia_modelo_ms": r.get("latencia_modelo_ms"),
            }
            filas.append(fila)
            por[corrida][cid] = fila
        estados = {k: v for k, v in comp["resumen"].items() if k in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")}
        metricas[corrida] = {"EX": round(100 * sum(f["ex"] for f in por[corrida].values()) / 100, 2), "VES": ves["VES"],
                             "R_VES": ves["R_VES"], "TS": round(100 * ts["TS_sobre_total"], 2), "estados_comparacion": estados,
                             "http_distinto_de_200": sum(f["http"] != 200 for f in por[corrida].values()),
                             "incorrectos_solo_por_redondeo": sum(f["difiere_solo_por_redondeo"] for f in por[corrida].values())}
    ids = sorted(por["corrida_1"])
    matrices = {}
    for m in ("ex", "ts"):
        matrices[m] = [{"id": i, "modulo": por["corrida_1"][i]["modulo"], **{c: por[c][i][m] for c in TODAS},
                        "aciertos_5": sum(por[c][i][m] for c in CON)} for i in ids]
    estabilidad = {}
    for m in ("ex", "ts"):
        n = [f["aciertos_5"] for f in matrices[m]]
        estabilidad[m.upper()] = {"siempre_correctas": n.count(5), "siempre_incorrectas": n.count(0),
                                  "variables": sum(0 < x < 5 for x in n)}
    a, b = por["corrida_1"], por["sin_adaptador"]
    pareada = {}
    for m in ("ex", "ts"):
        n10 = sum(a[i][m] and not b[i][m] for i in ids)
        n01 = sum(b[i][m] and not a[i][m] for i in ids)
        pareada[m.upper()] = {"corrida_1": sum(a[i][m] for i in ids), "sin_adaptador": sum(b[i][m] for i in ids),
                              "solo_qlora_v17": n10, "solo_sin_adaptador": n01,
                              "mcnemar_p_exacto": float(f"{mcnemar_exacto(n10, n01):.3g}")}
    causas = {}
    for corrida in ("corrida_1", "sin_adaptador"):
        x = {}
        for f in por[corrida].values():
            if f["ex"]:
                continue
            k = f"{f['estado_comparacion']}: {f['categoria']}"
            x[k] = x.get(k, 0) + 1
        causas[corrida] = dict(sorted(x.items(), key=lambda kv: -kv[1]))
    por_modulo = {}
    for i in ids:
        mod = a[i]["modulo"]
        x = por_modulo.setdefault(mod, {"casos": 0, **{f"EX_{c}": 0 for c in TODAS}})
        x["casos"] += 1
        for c in TODAS:
            x[f"EX_{c}"] += por[c][i]["ex"]
    rutas = {}
    for i in ids:
        x = rutas.setdefault(a[i]["ruta"] or "(sin ruta)", {"casos": 0, "EX_corrida_1": 0, "EX_sin_adaptador": 0})
        x["casos"] += 1; x["EX_corrida_1"] += a[i]["ex"]; x["EX_sin_adaptador"] += b[i]["ex"]
    resumen = {
        "descripcion": "Modelo R (asistente híbrido) en las 100 preguntas nuevas selladas (eval/modelo_r_100_nuevas): "
                       "5 corridas con XiYanSQL + QLoRA v1.7 y 1 con XiYanSQL sin adaptador.",
        "conjunto": {"commit_sellado": CONJUNTO_COMMIT,
                     "nota_version": "primera versión sellada; develop la sustituyó en 3cde833 por otras 100 preguntas "
                                     "(entrada 138e593d…, referencias 922f3ed9…) que no se evaluaron",
                     "entrada_sha256": hashlib.sha256(conjunto_bytes("entrada.json")).hexdigest(),
                     "referencias_sha256": hashlib.sha256(conjunto_bytes("referencias.json")).hexdigest(),
                     "semilla": conjunto_json("meta.json")["semilla"],
                     "instantanea_sellada": conjunto_json("meta.json")["instantanea"]["fecha_utc_bd"],
                     "forma_del_gold": "las 100 consultas Gold devuelven una fila y una columna (sin GROUP BY ni ORDER BY); "
                                       "dificultad 'medio'; 20 por módulo"},
        "base_de_datos": {"descripcion": "réplica local congelada de Neon (solo lectura, columnas de la allowlist), "
                                         "PostgreSQL 16, erp_100 en 127.0.0.1:5456",
                          "replica_sha256": validacion["replica_sha256"], "exportada": validacion["replica_exportada"],
                          "gold_sellado_identico": f"{validacion['identicos']}/{validacion['casos']}",
                          "filas_por_tabla_iguales_al_sello": validacion["conteos_iguales"]},
        "metricas": {"EX": "filas de Modelo R frente a las filas SELLADAS de referencias.json (mismo comparador estricto "
                           "que el benchmark de 350)",
                     "VES_R_VES": "ves_erp.py (BIRD / mini_dev adaptados a PostgreSQL)",
                     "TS": "ts_erp.py con una suite propia de estas 100 preguntas (semilla 20261215)"},
        "corridas": metricas,
        "estadisticas_5_corridas_con_adaptador": {m: estadisticas([metricas[c][m] for c in CON]) for m in ("EX", "VES", "R_VES", "TS")},
        "estabilidad_por_pregunta_5_corridas": estabilidad,
        "comparacion_corrida_1_vs_sin_adaptador": {**pareada, "nota": "mismas interpretaciones (sin_adaptador reproduce en modo "
                                                   "estricto las de corrida_1): solo cambia el generador SQL"},
        "causas_de_no_acierto": causas,
        "ex_por_modulo": por_modulo,
        "ex_por_ruta": rutas,
        "configuracion_por_corrida": conf,
        "decodificacion_y_semillas": {
            "semilla_del_conjunto": 20261215,
            "PYTHONHASHSEED": "20261215 en el proceso de evaluación",
            "xiyansql": "voraz: do_sample=False, num_beams=1, max_new_tokens=256; sin muestreo, no hay semilla que fijar",
            "interprete_openai": "gpt-6-luna (Responses API), reasoning effort 'low'; no se envía temperatura ni semilla, "
                                 "por eso hay 5 corridas con interpretaciones en vivo",
            "explicacion": "sustituida por texto determinista con las cifras verificadas (como en el benchmark de 350)",
            "TS": ts_param,
        },
        "versiones_pipeline": next(iter(leer_jsonl(FUENTE / "corrida_1" / "resultados_100.jsonl")))["versiones"],
        "fuentes_sha256": fuentes,
    }
    campos_m = ["id", "modulo", *TODAS, "aciertos_5"]
    return {"por_caso_y_corrida.csv": a_csv(filas, list(filas[0])),
            "matriz_ex.csv": a_csv(matrices["ex"], campos_m), "matriz_ts.csv": a_csv(matrices["ts"], campos_m),
            "resumen.json": json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"}


def generar_pdf(resumen: dict, filas: list[dict]) -> Path:
    gold = {c["id"]: c for c in conjunto_json("referencias.json")["casos"]}
    por = {c: {f["id"]: f for f in filas if f["corrida"] == c} for c in TODAS}
    ids = sorted(por["corrida_1"])
    m, est, par = resumen["corridas"], resumen["estadisticas_5_corridas_con_adaptador"], resumen["comparacion_corrida_1_vs_sin_adaptador"]
    p = [f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Modelo R en 100 preguntas nuevas</title>"
         f"<style>{CSS}</style></head><body>"]
    p.append("<h1>Modelo R en las 100 preguntas nuevas selladas: 5 corridas con QLoRA v1.7 y 1 sin adaptador</h1>")
    p.append("<p>Evalúa el asistente híbrido completo con preguntas que no estaban en el benchmark de 350 ni en los "
             "conjuntos anteriores (ninguna supera similitud 0,85 ni Jaccard 0,70 con ellos). Las referencias se sellaron "
             "antes de ejecutar ningún modelo.</p>")
    p.append("<p style='border-left:4px solid #b45309;padding:6px 10px;background:#fff7ed'><b>Versión del conjunto:</b> este reporte corresponde a la <b>primera versión sellada</b> "
             f"(commit {CONJUNTO_COMMIT}). Después de estas corridas, el commit 3cde833 de develop la sustituyó por otras "
             "100 preguntas diversificadas por módulo, que no se evaluaron aquí.</p>")
    cj, bd = resumen["conjunto"], resumen["base_de_datos"]
    p.append("<h2>1. Diseño</h2><ul>"
             f"<li><b>Conjunto:</b> 100 preguntas, 20 por módulo, dificultad media; {_e(cj['forma_del_gold'])}. "
             f"Semilla {cj['semilla']}. Sello: entrada {cj['entrada_sha256'][:12]}…, referencias {cj['referencias_sha256'][:12]}… "
             f"(commit {cj['commit_sellado']}).</li>"
             f"<li><b>Base de datos:</b> {_e(bd['descripcion'])}. El SQL Gold sellado da en ella los mismos resultados en "
             f"{bd['gold_sellado_identico']} casos y los recuentos de filas coinciden con el sello.</li>"
             "<li><b>Corridas 1 a 5:</b> pipeline completo con XiYanSQL + QLoRA v1.7, intérprete OpenAI en vivo; la 1 graba "
             "las interpretaciones.</li>"
             "<li><b>sin_adaptador:</b> el mismo pipeline con XiYanSQL sin QLoRA, reproduciendo en modo estricto las "
             "interpretaciones de la corrida 1 (ninguna llamada a OpenAI). Su pareja justa es la corrida 1.</li>"
             "<li><b>Métricas:</b> EX estricto frente a las filas selladas, VES/R-VES y TS (suite propia, semilla 20261215).</li></ul>")
    filas_m = [[c, f"{m[c]['EX']:.0f} %", m[c]["VES"], m[c]["R_VES"], f"{m[c]['TS']:.0f} %",
                *(m[c]["estados_comparacion"].get(e, 0) for e in ("INCORRECTO", "ERROR", "NO_COMPARABLE")),
                resumen["configuracion_por_corrida"][c]["costo_usd"]] for c in TODAS]
    filas_m.insert(5, ["<b>Media ± DE (1–5)</b>", *(f"<b>{est[k]['media']} ± {est[k]['de_muestral']}</b>" for k in ("EX", "VES", "R_VES", "TS")),
                       "", "", "", ""])
    p.append("<h2>2. Resultados</h2>" + _tabla(["Corrida", "EX", "VES", "R-VES", "TS", "Incorrecto", "Error", "No comparable",
                                                 "Costo OpenAI US$"], filas_m))
    e5 = resumen["estabilidad_por_pregunta_5_corridas"]
    p.append(f"<p>Estabilidad por pregunta en las 5 corridas (EX): {e5['EX']['siempre_correctas']} siempre correctas, "
             f"{e5['EX']['siempre_incorrectas']} siempre incorrectas y {e5['EX']['variables']} variables.</p>")
    p.append("<h3>Con QLoRA v1.7 frente a sin adaptador (mismas interpretaciones)</h3>" + _tabla(
        ["Métrica", "Corrida 1 (v1.7)", "Sin adaptador", "Solo acierta v1.7", "Solo acierta base", "McNemar p exacto"],
        [[k, par[k]["corrida_1"], par[k]["sin_adaptador"], par[k]["solo_qlora_v17"], par[k]["solo_sin_adaptador"],
          f"{par[k]['mcnemar_p_exacto']:.2g}"] for k in ("EX", "TS")]))
    mods = resumen["ex_por_modulo"]
    p.append("<div style='page-break-inside:avoid'><h3>EX por módulo (aciertos de 20)</h3>" + _tabla(
        ["Módulo", *TODAS], [[_e(k), *(x[f"EX_{c}"] for c in TODAS)] for k, x in mods.items()]) + "</div>")
    causas = resumen["causas_de_no_acierto"]
    p.append("<div style='page-break-inside:avoid'><h3>Por qué no acierta (corrida 1 y sin adaptador)</h3>" + _tabla(
        ["Causa (comparador o validador)", "Corrida 1", "Sin adaptador"],
        [[_e(k), causas["corrida_1"].get(k, 0), causas["sin_adaptador"].get(k, 0)]
         for k in dict.fromkeys([*causas["corrida_1"], *causas["sin_adaptador"]])]) + "</div>")
    red = m["corrida_1"]["incorrectos_solo_por_redondeo"]
    p.append("<h2>3. Lectura</h2><ul>"
             f"<li>Con QLoRA v1.7, EX es {est['EX']['media']} ± {est['EX']['de_muestral']} % en 5 corridas, bastante menos "
             "que en el benchmark de 350 (81,88 ± 0,99 %): son preguntas que el sistema no había visto.</li>"
             f"<li>Sin adaptador, EX es {par['EX']['sin_adaptador']} frente a {par['EX']['corrida_1']} de la corrida 1 "
             f"(p = {par['EX']['mcnemar_p_exacto']:.2g}) y TS {par['TS']['sin_adaptador']} frente a {par['TS']['corrida_1']} "
             f"(p = {par['TS']['mcnemar_p_exacto']:.2g}): en este conjunto el adaptador no cambia el resultado de forma "
             "significativa. En el benchmark de 350 sí (EX 82,00 frente a 70,57 %), pero allí la mayor parte de la "
             "diferencia era el orden de las filas y los filtros registrados del ERP; aquí todas las respuestas son un "
             "único valor, sin agrupación ni orden.</li>"
             "<li>Casi todos los fallos son «mismas claves, cifras distintas» en las dos configuraciones: el SQL calcula "
             "otra cosa porque la pregunta se interpretó distinto (por ejemplo, «cajas abiertas en agosto» como estado "
             "OPEN en lugar de fecha de apertura, o «factura» sin filtrar el tipo de comprobante). Como fallan igual con y "
             "sin adaptador, la causa está en la interpretación de la pregunta (o en su ambigüedad frente al Gold), no "
             "en el generador SQL.</li>"
             f"<li>{red} de los incorrectos de la corrida 1 coinciden con el Gold al redondear a 2 decimales (el Gold usa "
             "ROUND). EX es estricto y los cuenta como fallo; se informa solo como diagnóstico.</li>"
             "<li>Los no comparables son casos que el pipeline resolvió con el motor determinista y varias consultas, "
             "o sin ruta SQL; cuentan como no acierto.</li></ul>")
    sd = resumen["decodificacion_y_semillas"]
    p.append("<h2>4. Configuración y semillas</h2><ul>" + "".join(
        f"<li><b>{_e(k)}:</b> {_e(v if isinstance(v, (str, int)) else json.dumps(v, ensure_ascii=False))}</li>"
        for k, v in sd.items()) + "</ul>")
    p.append("<p class='small muted'>Datos: eval/sql/results/publicado/modelo_r_100_nuevas/ (por_caso_y_corrida.csv, "
             "matriz_ex.csv, matriz_ts.csv, resumen.json).</p>")
    p.append("<h2 style='page-break-before:always'>Anexo. Detalle por pregunta</h2>")
    for i in ids:
        g, a, b = gold[i], por["corrida_1"][i], por["sin_adaptador"][i]
        marcas = " ".join(_marca(por[c][i]["ex"]) for c in CON)
        p.append(f"<div class='case'><h3>{_e(i)} · {_e(g['pregunta'])}</h3><div class='meta'>Módulo {_e(g['modulo'])} · "
                 f"categoría {_e(g['categoria'])} · ruta {_e(a['ruta'] or '-')} · EX en las 5 corridas: {marcas} · "
                 f"sin adaptador: {_marca(b['ex'])} · TS corrida 1: {_marca(a['ts'])}</div>"
                 f"<p><b>Gold:</b> {_e(', '.join(str(x) for x in g['filas'][0]) if g['filas'] else '(sin filas)')}</p>"
                 f"<pre>{_e(g['sql_referencia'])}</pre><div class='cols'>")
        for etiqueta, f in (("Corrida 1 (QLoRA v1.7)", a), ("Sin adaptador", b)):
            motivo = f["categoria"] + (" · rechazo: " + f["motivos_rechazo"] if f["motivos_rechazo"] else "")
            p.append(f"<div><b>{etiqueta}</b>: {_e(f['estado_comparacion'])}" + (f" · {_e(motivo)}" if motivo else "")
                     + (" · <i>coincide al redondear</i>" if int(f["difiere_solo_por_redondeo"]) else "")
                     + f"<br><b>Respuesta:</b> {_e(f['respuesta'] or '-')}"
                     + f"<pre>{_e(f['sql_validado'] or f['sql_generado'] or '(sin SQL)')}</pre></div>")
        p.append("</div></div>")
    p.append("</body></html>")
    edge = next((x for x in EDGE if Path(x).exists()), None)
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
    resumen = json.loads((DESTINO / "resumen.json").read_text(encoding="utf-8"))
    filas = list(csv.DictReader((DESTINO / "por_caso_y_corrida.csv").open(encoding="utf-8")))
    errores = []
    for c in TODAS:
        fs = [f for f in filas if f["corrida"] == c]
        calc = {"EX": round(sum(int(f["ex"]) for f in fs) * 100 / len(fs), 2), "TS": round(sum(int(f["ts"]) for f in fs) * 100 / len(fs), 2),
                "VES": round(100 * sum(float(f["ves_aporte"]) for f in fs) / len(fs), 2),
                "R_VES": round(100 * sum(float(f["rves_aporte"]) for f in fs) / len(fs), 2)}
        for k, v in calc.items():
            if abs(v - resumen["corridas"][c][k]) > 0.011:
                errores.append(f"{c} {k}: {v} != {resumen['corridas'][c][k]}")
        print(c, calc)
    for k in ("EX", "VES", "R_VES", "TS"):
        print(k, estadisticas([resumen["corridas"][c][k] for c in CON]))
    print("Coincide con resumen.json" if not errores else "\n".join(errores))
    return 1 if errores else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true")
    ap.add_argument("--recalcular", action="store_true")
    ap.add_argument("--sin-pdf", action="store_true")
    a = ap.parse_args()
    if a.recalcular:
        return recalcular_publicado()
    archivos = construir()
    if a.verificar:
        distintos = [n for n, t in archivos.items() if not (DESTINO / n).exists() or (DESTINO / n).read_text(encoding="utf-8") != t]
        print("Coincide" if not distintos else f"Distintos: {distintos}")
        return 1 if distintos else 0
    DESTINO.mkdir(parents=True, exist_ok=True)
    for n, t in archivos.items():
        (DESTINO / n).write_text(t, encoding="utf-8", newline="\n")
    r = json.loads(archivos["resumen.json"])
    if not a.sin_pdf:
        print("PDF:", generar_pdf(r, list(csv.DictReader(io.StringIO(archivos["por_caso_y_corrida.csv"])))).relative_to(RAIZ))
    print(json.dumps({k: r[k] for k in ("estadisticas_5_corridas_con_adaptador", "estabilidad_por_pregunta_5_corridas",
                                        "comparacion_corrida_1_vs_sin_adaptador")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
