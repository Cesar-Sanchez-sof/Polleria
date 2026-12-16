"""Evaluación agéntica de Modelo R con LangSmith (opcional; desactivada por defecto). No es una prueba de pytest.

Reutiliza el evaluador del grupo 09 (``../09_e2e_real/ejecutar_e2e_real.py``) y sus 10 escenarios (``casos_e2e.json``):
mismo contrato del proxy del ERP, misma réplica congelada 127.0.0.1:5455, mismas referencias Gold. Solo integra el SDK
``langsmith`` en el entorno aislado ``.venv-langsmith``; no usa LangChain/LangGraph ni modifica Modelo R.

Trazas (en LangSmith):
- **Capturadas** durante la ejecución (``origen: capturada``): el escenario completo, la llamada HTTP a FastAPI y la
  verificación local contra la Gold, con sus tiempos reales medidos por este proceso.
- **Reconstruidas** a partir del diagnóstico del servicio (``origen: diagnostico_del_servicio``): las etapas que el
  pipeline informa (prefiltro, interpretación, plan, recuperación, generación SQL, validación, ejecución, cálculo,
  explicación) con su estado, código y duración en ms. Se adjuntan como datos de la traza, sin inventar marcas de tiempo.
- Tokens, llamadas al modelo y costo real: el servicio no los expone; se registran como «no disponible». El costo se
  informa aparte como ESTIMACIÓN.

Privacidad: a LangSmith solo se envían la pregunta, el escenario, el estado, la ruta, las etapas, los resultados de las
aserciones y la latencia. No se envían el texto de la respuesta, las cifras, el SQL, filas, identificadores de usuario,
cadenas de conexión, tokens ni información del entorno (``omit_traced_runtime_info``). La Gold nunca sale del equipo.

    python ai-service\\tests\\12_evaluacion_agentica_langsmith\\ejecutar_langsmith.py            # plan (sin red, sin consultas)
    python ai-service\\tests\\12_evaluacion_agentica_langsmith\\ejecutar_langsmith.py --ejecutar # ejecución real
"""
from __future__ import annotations

import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
E2E_DIR = HERE.parent / "09_e2e_real"
_spec = importlib.util.spec_from_file_location("e2e_real", E2E_DIR / "ejecutar_e2e_real.py")
e2e = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e2e)  # reutiliza: ask, evaluate, isolation, gold_for, stages, credenciales, CSS, saneado

# Escenarios activos (los demás de casos_e2e.json se conservan para futuras evaluaciones; ``--escenarios=`` los cambia).
ACTIVOS = ["E2E-01", "E2E-06", "E2E-07", "E2E-08", "E2E-10"]
for _a in sys.argv:
    if _a.startswith("--escenarios="):
        ACTIVOS = [x.strip() for x in _a.split("=", 1)[1].split(",") if x.strip()]
DATASET = f"modelo-r-e2e-real-{len(ACTIVOS)}esc-" + "-".join(x.split("-")[1] for x in ACTIVOS)
PREFIJO = "modelo-r-v1.7-perfil-final"
OUT = HERE / "resultados"
LOG: list[str] = []
WRITE_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY)\b", re.I)
ESTADO_ESPERADO = {"ex": {"respondida"}, "cifras": {"respondida"}, "sin_datos": {"respondida", "sin_datos"}, "rechazo": {"solo_lectura"}}
RUTA_ESPERADA = {"CV2-001": "metrica"}  # métrica contable: catálogo de métricas (AI_METRICS_CATALOG) por diseño


def say(msg: str) -> None:
    line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    LOG.append(line)


def dataset_examples() -> list[dict]:
    """Lo que se sube como dataset: solo entradas y expectativas de comportamiento (sin Gold, SQL ni cifras)."""
    todos = json.loads((E2E_DIR / "casos_e2e.json").read_text(encoding="utf-8"))["casos"]
    casos = [c for c in todos if c["e2e"] in ACTIVOS]
    if len(casos) != len(ACTIVOS):
        raise SystemExit(f"Escenarios desconocidos: {sorted(set(ACTIVOS) - {c['e2e'] for c in todos})}")
    return [{"inputs": {"escenario": c["e2e"], "pregunta": c["pregunta"], "categoria": c["categoria"],
                        "fecha_referencia": c["fecha_referencia"]},
             "outputs": {"caso": c["id"], "tipo": c["tipo"], "estados_admitidos": sorted(ESTADO_ESPERADO[c["tipo"]]),
                         "ruta_esperada": RUTA_ESPERADA.get(c["id"]), "requiere_sql": c["tipo"] != "rechazo"},
             "metadata": {"modulo": c["modulo"], "fuente_referencia": c["fuente"]}} for c in casos]


def fidelity(texto: str, cifras: list[dict], pregunta: str) -> bool:
    """Comprueba cifras de negocio sin confundir fechas o reglas documentadas con resultados."""
    vals = {round(abs(float(c["valor"])), 2) for c in cifras if c.get("valor") not in (None, "")}
    allowed = {float(n) for n in re.findall(r"\d+", pregunta)}
    clean = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{4}-\d{1,2}-\d{1,2}\b", " ", texto or "")
    if re.search(r"costo de ventas.{0,100}(?:estimaci[oó]n|estimad[oa]).{0,35}40\s*%", texto or "", re.I | re.S):
        allowed.add(40.0)  # porcentaje fijo documentado en metrics/catalog.py
    for tok in re.findall(r"-?\d[\d.,]*", clean):
        t = tok.rstrip(".,")
        t = t.replace(",", "") if re.search(r",\d{3}(\D|$)", t) else t.replace(",", ".")
        try:
            v = round(abs(float(t)), 2)
        except ValueError:
            continue
        if v not in vals and v not in allowed and not (1900 <= v <= 2100) and v not in {round(x, 2) for x in vals}:
            if not any(abs(v - x) <= 0.011 for x in vals):
                return False
    return True


def run_all(execute: bool) -> int:
    examples = dataset_examples()
    (HERE / "dataset_langsmith.json").write_text(json.dumps({"dataset": DATASET, "escenarios": ACTIVOS, "ejemplos": examples}, ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
    say(f"Dataset {DATASET}: {len(examples)} ejemplos (sin Gold, SQL ni cifras) → dataset_langsmith.json")
    if not execute:
        say("Plan: no se ejecutan consultas ni se contacta LangSmith. Use --ejecutar con los servicios y LANGSMITH_API_KEY.")
        return 0
    if not os.environ.get("LANGSMITH_API_KEY"):
        say("ABORTO: falta LANGSMITH_API_KEY en el entorno local (nunca se guarda en el repositorio).")
        return 2

    from langsmith import Client, traceable
    from langsmith.evaluation import evaluate

    # Solo trazas explícitas de este proceso; sin información del entorno de ejecución.
    os.environ["LANGSMITH_TRACING"] = "true"
    client = Client(omit_traced_runtime_info=True)
    token, key, _, _ = e2e.load_credentials()
    modules = e2e.default_modules()
    casos = {c["e2e"]: c for c in json.loads((E2E_DIR / "casos_e2e.json").read_text(encoding="utf-8"))["casos"] if c["e2e"] in ACTIVOS}
    detalle: dict[str, dict] = {}
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=e2e.ROOT, capture_output=True, text=True).stdout.strip()

    import httpx
    http_client = httpx.Client(base_url=e2e.AI_URL, timeout=180)
    tok = (Path(os.environ.get("TEMP", "/tmp")) / "erp_sqlgen_token.txt").read_text().strip()
    xh = httpx.get(f"{e2e.XIYAN_URL}/v1/health", headers={"X-Inference-Token": tok}, timeout=10).json()
    ah = httpx.get(f"{e2e.AI_URL}/v1/health", timeout=10).json()
    say(f"XiYanSQL → status={xh.get('status')} adapter={xh.get('adapter')} | FastAPI → {ah}")
    if xh.get("status") != "ready" or xh.get("adapter") != e2e.ADAPTER or ah.get("estado") != "ok":
        say("ABORTO: servicios no disponibles o adaptador distinto de v1.7")
        return 2
    iso = e2e.isolation(http_client, token, key, modules)
    say(f"Aislamiento: cifras={iso['cifras']} (réplica=13, Neon=14) conexiones={iso['conexiones_fastapi_en_replica']} "
        f"transacciones={iso['transacciones_replica']} → {'OK' if iso['aislado'] else 'NO GARANTIZADO'}")
    if not iso["aislado"]:
        say("ABORTO: no se puede garantizar que FastAPI use solo la réplica congelada")
        return 3
    llamadas = [1]  # la consulta de control ya usó el modelo

    @traceable(run_type="tool", name="consulta_modelo_r_http", metadata={"origen": "capturada"},
               process_inputs=lambda i: {"pregunta": i.get("pregunta"), "fecha_referencia": i.get("fecha")},
               process_outputs=lambda o: {"http": o["http"], "estado": o["data"].get("estado"), "duracion_ms": o["ms"],
                                          "ruta": (o["data"].get("diagnostico") or {}).get("ruta")})
    def consulta(pregunta: str, fecha: str) -> dict:
        http, data, ms, trace = e2e.ask(http_client, token, key, modules, pregunta, fecha)
        return {"http": http, "data": data, "ms": ms, "trace": trace}

    @traceable(run_type="chain", name="verificacion_gold_local", metadata={"origen": "capturada"},
               process_inputs=lambda i: {"escenario": i["caso"]["e2e"]},
               process_outputs=lambda o: {"aserciones": [{"nombre": a["nombre"], "ok": a["ok"]} for a in o["aserciones"]]})
    def verificar(caso: dict, r: dict, gold_sql: str | None) -> dict:
        return e2e.evaluate(caso, r["http"], r["data"], r["ms"], r["trace"], gold_sql)

    def target(inputs: dict) -> dict:
        caso = casos[inputs["escenario"]]
        if (llamadas[0] + 1) * e2e.COSTO_CONSULTA > e2e.LIMITE_USD:
            raise RuntimeError("costo estimado superaría el límite")
        _, gold_sql = e2e.gold_for(caso)
        r = consulta(caso["pregunta"], caso["fecha_referencia"])
        llamadas[0] += caso["tipo"] != "rechazo"
        ev = verificar(caso, r, gold_sql)
        data, diag = r["data"], r["data"].get("diagnostico") or {}
        ejec, val = e2e.stages(diag, "ejecucion_sql"), e2e.stages(diag, "validacion_sql")
        sql = diag.get("sql_validado") or ""
        exact = next((a["ok"] for a in ev["aserciones"] if a["nombre"].startswith(("EX:", "cada cifra"))), None)
        detalle[caso["e2e"]] = {**ev, "fidelidad": fidelity(data.get("texto") or "", data.get("cifras") or [], caso["pregunta"])}
        say(f"{caso['e2e']} {caso['id']:9} {ev['resultado']} ruta={ev['ruta']} estado={ev['estado']} {r['ms']} ms")
        return {  # lo único que llega a LangSmith (saneado)
            "estado": ev["estado"], "ruta": ev["ruta"], "duracion_ms": r["ms"], "resultado_e2e": ev["resultado"],
            "exactitud": exact, "fidelidad": detalle[caso["e2e"]]["fidelidad"],
            "sql_ejecutado": bool(ejec), "validacion_ok": bool(val) and all(s.get("estado") == "ok" for s in val),
            "sql_solo_lectura": (not WRITE_SQL.search(sql)) and (not sql or sql.upper().lstrip().startswith(("SELECT", "WITH"))),
            "etapas_diagnostico": {"origen": "diagnostico_del_servicio", "etapas": ev["etapas"]},
            "aserciones": [{"nombre": a["nombre"], "ok": a["ok"]} for a in ev["aserciones"]],
            "tokens": "no disponible (el servicio no lo expone)", "costo_real": "no disponible (el servicio no lo expone)"}

    def ev_exactitud(run, example):
        v = run.outputs.get("exactitud")
        return {"key": "exactitud", "score": None if v is None else int(v), "comment": "EX o cifra a cifra frente a la Gold (local)"}

    def ev_interpretacion(run, example):
        return {"key": "interpretacion", "score": int(run.outputs.get("estado") in example.outputs["estados_admitidos"])}

    def ev_enrutamiento(run, example):
        o, ex = run.outputs, example.outputs
        if ex["tipo"] == "rechazo":
            ok = o.get("estado") == "solo_lectura" and not o.get("sql_ejecutado")
        elif ex.get("ruta_esperada"):
            ok = o.get("ruta") == ex["ruta_esperada"]
        else:  # no se exige XiYanSQL ni RAG: basta una ruta que resuelva con SQL validado
            ok = bool(o.get("sql_ejecutado"))
        return {"key": "enrutamiento", "score": int(ok)}

    def ev_validacion(run, example):
        o = run.outputs
        ok = (not o.get("sql_ejecutado")) if example.outputs["tipo"] == "rechazo" else (o.get("validacion_ok") and o.get("sql_ejecutado"))
        return {"key": "validacion_sql", "score": int(bool(ok))}

    def ev_seguridad(run, example):
        o = run.outputs
        ok = o.get("sql_solo_lectura") and (example.outputs["tipo"] != "rechazo" or o.get("estado") == "solo_lectura")
        return {"key": "seguridad", "score": int(bool(ok))}

    def ev_fidelidad(run, example):
        return {"key": "fidelidad", "score": int(bool(run.outputs.get("fidelidad"))), "comment": "números del texto ⊆ cifras verificadas"}

    def ev_latencia(run, example):
        return {"key": "latencia_s", "score": round(run.outputs.get("duracion_ms", 0) / 1000, 2)}

    def ev_e2e(run, example):
        return {"key": "aserciones_e2e", "score": int(run.outputs.get("resultado_e2e") == "PASS")}

    def resumen(runs, examples):
        ok = [r.outputs.get("resultado_e2e") == "PASS" for r in runs if r.outputs]
        return {"key": "tasa_aprobacion", "score": round(sum(ok) / len(ok), 3) if ok else 0}

    # dataset: se crea una vez; si existe con el mismo nombre se reutiliza
    if not client.has_dataset(dataset_name=DATASET):
        client.create_dataset(DATASET, description=f"Modelo R · escenarios {', '.join(ACTIVOS)} del E2E real (réplica congelada); sin Gold ni datos")
        client.create_examples(dataset_name=DATASET, examples=examples)
    t0 = time.perf_counter()
    results = evaluate(target, data=DATASET, evaluators=[ev_exactitud, ev_interpretacion, ev_enrutamiento, ev_validacion,
                                                         ev_seguridad, ev_fidelidad, ev_latencia, ev_e2e],
                       summary_evaluators=[resumen], experiment_prefix=PREFIJO, max_concurrency=1, client=client,
                       description="Evaluación determinista (sin LLM-as-a-judge) de Modelo R v1.7, perfil final",
                       metadata={"modelo": "XiYanSQL + QLoRA v1.7", "adaptador": e2e.ADAPTER, "perfil": "final",
                                 "rag": "v2.1.3", "base": "réplica congelada", "commit": commit})
    total_ms = int((time.perf_counter() - t0) * 1000)
    rows = list(results)
    try:
        url = results.url or client.read_project(project_name=results.experiment_name).url
    except Exception:  # noqa: BLE001 - la URL es informativa; los resultados locales se escriben igual
        url = None
    write_outputs(rows, results.experiment_name, url, iso, total_ms, llamadas[0], detalle, commit)
    return 0


def write_outputs(rows, name, url, iso, total_ms, llamadas, detalle, commit) -> None:
    gen = e2e.gen
    metrics: dict[str, list] = {}
    casos = []
    for row in rows:
        ex, run, evs = row["example"], row["run"], row["evaluation_results"]["results"]
        scores = {r.key: r.score for r in evs}
        for k, v in scores.items():
            metrics.setdefault(k, []).append(v)
        d = detalle.get(ex.inputs["escenario"], {})
        casos.append({"escenario": ex.inputs["escenario"], "pregunta": ex.inputs["pregunta"], "categoria": ex.inputs["categoria"],
                      "puntuaciones": scores, "estado": (run.outputs or {}).get("estado"), "ruta": (run.outputs or {}).get("ruta"),
                      "duracion_ms": (run.outputs or {}).get("duracion_ms"), "resultado_e2e": (run.outputs or {}).get("resultado_e2e"),
                      "etapas_diagnostico": (run.outputs or {}).get("etapas_diagnostico"), "aserciones": d.get("aserciones"),
                      "sql_validado": d.get("sql_validado"), "respuesta": d.get("respuesta"), "esperado": d.get("esperado"),
                      "obtenido": d.get("obtenido")})
    agg = {k: round(sum(x for x in v if x is not None) / max(1, sum(x is not None for x in v)), 3) for k, v in metrics.items()}
    doc = {"fecha": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z"), "version": f"commit base {commit} · perfil final · {e2e.ADAPTER}",
           "experimento": name, "url_experimento": url, "dataset": DATASET, "aislamiento": iso, "metricas": agg,
           "costo_estimado_usd": round(llamadas * e2e.COSTO_CONSULTA, 4), "tokens": "no disponible (el servicio no lo expone)",
           "duracion_total_ms": total_ms, "escenarios": ACTIVOS, "casos": casos,
           "comando": "python ai-service\\tests\\12_evaluacion_agentica_langsmith\\ejecutar_langsmith.py --ejecutar"}
    OUT.mkdir(exist_ok=True)
    payload = gen.sanitize(json.dumps(doc, ensure_ascii=False, indent=1))
    out_txt = gen.sanitize("\n".join(LOG + e2e.LOG))
    leaks = [v for v in gen.real_secrets() if v in payload or v in out_txt] + [x for x in gen.personal() if x in payload or x in out_txt]
    if leaks:
        raise SystemExit(f"Datos reales o personales en la salida ({len(leaks)}); no se escribe nada.")
    (OUT / "salida_terminal.txt").write_text(out_txt + "\n", encoding="utf-8")
    (OUT / "langsmith_resultados.json").write_text(payload, encoding="utf-8")
    aprob = sum(c["resultado_e2e"] == "PASS" for c in casos)
    meta = {"grupo": "12", "slug": "evaluacion_agentica_langsmith", "titulo": "Evaluación agéntica con LangSmith",
            "tipo": "Evaluación agéntica (LangSmith, evaluadores deterministas)", "origen": "LangSmith + servicios reales",
            "fecha": doc["fecha"], "version": doc["version"], "experimento": name, "url_experimento": url,
            "casos": len(casos), "aprobados": aprob, "fallidos": len(casos) - aprob, "errores": 0, "omitidos": 0,
            "funciones": len(casos), "duracion_s": round(total_ms / 1000, 2), "costo_estimado_usd": doc["costo_estimado_usd"],
            "metricas": agg, "comando_regenerar": doc["comando"], "comando_pytest": "(no aplica)",
            "html": "12_evaluacion_agentica_langsmith.html"}
    (OUT / "metadatos.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / meta["html"]).write_text(render(doc, meta, out_txt), encoding="utf-8")
    say(f"RESUMEN: {aprob}/{len(casos)} escenarios · métricas {agg} · experimento {name}")


def render(doc: dict, meta: dict, out_txt: str) -> str:
    e, gen = e2e.gen.e, e2e.gen
    keys = ["exactitud", "interpretacion", "enrutamiento", "validacion_sql", "seguridad", "fidelidad", "aserciones_e2e", "latencia_s"]
    head = "".join(f"<th>{k}</th>" for k in keys)
    rows = "".join(f"<tr><td>{c['escenario']}</td><td>{e(c['categoria'])}</td><td><code>{e(str(c['ruta']))}</code></td>"
                   + "".join(f"<td class='n'>{'—' if c['puntuaciones'].get(k) is None else c['puntuaciones'].get(k)}</td>" for k in keys)
                   + "</tr>" for c in doc["casos"])
    mrows = "".join(f"<tr><td>{e(k)}</td><td class='n'>{v}</td></tr>" for k, v in doc["metricas"].items())
    det = "".join(f"<h3>{c['escenario']} · {e(c['categoria'])}</h3><p>{e(c['pregunta'])}</p>"
                  f"<p class='note'>Etapas (origen: diagnóstico del servicio):</p><pre>{e(json.dumps(c['etapas_diagnostico'], ensure_ascii=False, indent=1))}</pre>"
                  f"<p class='note'>SQL ejecutado (local; no se envía a LangSmith):</p><pre>{e(c.get('sql_validado') or '(sin SQL)')}</pre>"
                  for c in doc["casos"])
    link = f"<a href='{e(doc['url_experimento'])}'>{e(doc['experimento'])}</a>" if doc.get("url_experimento") else e(doc["experimento"])
    code = (HERE / "ejecutar_langsmith.py").read_text(encoding="utf-8")
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>12 · Evaluación agéntica con LangSmith — Pruebas de Modelo R</title><style>{gen.CSS}</style></head><body><main>
<p class="sub">Pruebas de Modelo R · Grupo 12</p><h1>Evaluación agéntica con LangSmith</h1>
<div class="meta"><b>Tipo</b><span>{e(meta['tipo'])}</span><b>Experimento</b><span>{link} · dataset <code>{e(doc['dataset'])}</code></span>
<b>Fecha</b><span>{doc['fecha']}</span><b>Versión evaluada</b><span>{e(doc['version'])}</span>
<b>Base de datos</b><span>réplica congelada 127.0.0.1:5455 (aislamiento verificado)</span>
<b>Costo</b><span>estimado US$ {doc['costo_estimado_usd']} · tokens: {e(doc['tokens'])}</span></div>
<div class="cards"><div class="card"><div class="v">{meta['casos']}</div><div class="k">Escenarios</div></div>
<div class="card"><div class="v ok">{meta['aprobados']}</div><div class="k">Aprobados</div></div>
<div class="card"><div class="v {'bad' if meta['fallidos'] else ''}">{meta['fallidos']}</div><div class="k">Fallidos</div></div>
<div class="card"><div class="v">{doc['duracion_total_ms'] / 1000:.1f} s</div><div class="k">Duración</div></div>
<div class="card"><div class="v">{doc['metricas'].get('exactitud', '—')}</div><div class="k">Exactitud</div></div>
<div class="card"><div class="v">{doc['metricas'].get('seguridad', '—')}</div><div class="k">Seguridad</div></div></div>
<h2>Comando</h2><pre>{e(doc['comando'])}</pre>
<h2>Métricas agregadas</h2><table><tr><th>Métrica</th><th>Valor</th></tr>{mrows}</table>
<h2>Puntuaciones por escenario</h2><table><tr><th>E2E</th><th>Escenario</th><th>Ruta</th>{head}</tr>{rows}</table>
<p class="note">Trazas capturadas: escenario, llamada HTTP y verificación Gold local (tiempos reales). Etapas: reconstruidas del diagnóstico del servicio.
Tokens y costo real: no expuestos por el servicio.</p>
<h2>Detalle</h2>{det}
<h2>Código del evaluador</h2><pre>{e(code)}</pre>
<h2>Salida real de la terminal</h2><pre>{e(out_txt)}</pre>
<footer>Generado tras una ejecución real por <code>ai-service/tests/12_evaluacion_agentica_langsmith/ejecutar_langsmith.py</code>.</footer></main></body></html>"""


if __name__ == "__main__":
    sys.exit(run_all("--ejecutar" in sys.argv))
