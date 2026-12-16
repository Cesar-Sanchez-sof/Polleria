"""E2E REAL de Modelo R (sin mocks) sobre la réplica congelada PostgreSQL 127.0.0.1:5455. No es una prueba de pytest.

Ruta: contrato del proxy del ERP (X-Internal-Token + X-ERP-Identity HS256 + X-ERP-Diagnostics) → FastAPI :8002 (perfil
final) → OpenAI (intérprete) → RAG v2.1.3 → XiYanSQL + QLoRA v1.7 :8011 → validador → PostgreSQL (solo lectura).

- Aislamiento: antes de los casos envía una consulta de control y exige 13 mesas (réplica congelada; Neon tiene 14) y
  actividad de FastAPI en ``erp_congelada``. Si no se cumple, aborta sin ejecutar los casos.
- Una sola corrida de los casos de ``casos_e2e.json``, con la fecha de referencia de cada Gold; nunca se reintenta.
- La Gold nunca se envía al modelo: se ejecuta aquí, en la réplica y en solo lectura, para comparar.
- Comparación determinista según la ruta: EX (filas del SQL ejecutado frente a la Gold) cuando hay un único SQL;
  cifra a cifra en compuestas y métricas; aserciones propias para «sin datos» y «rechazo seguro».
- Costo: estimado con el costo medio por consulta de la corrida de estabilidad; se detiene si supera US$ 0,05.

    python ai-service\\tests\\09_e2e_real\\ejecutar_e2e_real.py      (requiere réplica 5455, XiYanSQL y FastAPI en marcha)
"""
from __future__ import annotations

import html
import importlib.util
import json
import platform
import re
import secrets
import subprocess
import sys
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parents[1]
ROOT = SERVICE.parent
for p in (SERVICE / "src", SERVICE / "scripts" / "eval"):
    sys.path.insert(0, str(p))

import httpx  # noqa: E402
import psycopg  # noqa: E402

from ai_service.perf.benchmark import ROLE, default_modules, load_credentials, sign_identity  # noqa: E402
from comparar_modelo_r_60 import compare, gold_dicts  # noqa: E402

_spec = importlib.util.spec_from_file_location("gen", SERVICE / "scripts" / "pruebas" / "generar_reportes.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

AI_URL, XIYAN_URL = "http://127.0.0.1:8002", "http://127.0.0.1:8011"
REPLICA = "postgresql://xiyansql_readonly@127.0.0.1:5455/erp_congelada"  # rol de solo lectura, réplica 0ab3f2b2
ADAPTER = "xiyansql_v17_json_v10_balanced_full"
USER_ID = 1
COSTO_CONSULTA = 0.25247079 / 350  # US$ por consulta: corrida_1 de estabilidad (perfil final, 350 consultas)
LIMITE_USD = 0.05
FUENTES = {"benchmark": ROOT / "eval/sql/results/modelo_r_estabilidad/corrida_1/benchmark_congelado.json",
           "compuestas_v2": ROOT / "eval/sql/results/modelo_r_compuestas_v2/reservado/referencias.json"}
OUT = HERE / "resultados"
LOG: list[str] = []


def say(msg: str) -> None:
    line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    LOG.append(line)


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    return v.isoformat() if hasattr(v, "isoformat") else v


def run_ro(sql: str) -> tuple[list[str], list[list]]:
    with psycopg.connect(REPLICA, autocommit=False) as c, c.transaction():
        c.execute("SET TRANSACTION READ ONLY")
        c.execute("SET LOCAL statement_timeout = 15000")
        cur = c.execute(sql)
        return [d.name for d in cur.description or ()], [[jsonable(x) for x in r] for r in cur.fetchall()]


def gold_for(caso: dict) -> tuple[str | None, str | None]:
    if caso["fuente"] == "benchmark":
        b = {c["id"]: c for c in json.loads(FUENTES["benchmark"].read_text(encoding="utf-8"))["casos"]}[caso["id"]]
        return b["pregunta"], b["sql_gold"]
    if caso["fuente"] == "compuestas_v2":
        r = {c["id"]: c for c in json.loads(FUENTES["compuestas_v2"].read_text(encoding="utf-8"))}[caso["id"]]
        if caso["id"] == "CV2-030":
            # La referencia sellada conserva la definición anterior. Para esta prueba
            # funcional, «vendidas» significa pedidos cerrados y cobrados.
            return r["pregunta"], r["sql_referencia"].replace(
                "so.status <> 'Cancelled'", "so.status = 'Closed'"
            )
        return r["pregunta"], r["sql_referencia"]
    return None, None


def ask(client: httpx.Client, token: str, key: bytes, modules, pregunta: str, fecha: str) -> tuple[int | None, dict, int, str]:
    trace = f"e2e-real-{secrets.token_hex(6)}"
    body = {"id_traza": trace, "usuario": {"id": USER_ID, "rol": ROLE}, "mensaje": pregunta, "contexto": None,
            "historial": [], "fecha_referencia_lima": fecha}
    headers = {"Content-Type": "application/json", "X-Internal-Token": token, "X-ERP-Diagnostics": "1",
               "X-ERP-Identity": sign_identity(key, user_id=USER_ID, trace_id=trace, modules=modules, now=time.time())}
    t0 = time.perf_counter()
    try:
        r = client.post("/v1/queries", content=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers)
        http, data = r.status_code, (r.json() if r.content else {})
    except httpx.HTTPError as exc:
        http, data = None, {"error_cliente": type(exc).__name__}
    return http, data, int((time.perf_counter() - t0) * 1000), trace


def numbers(rows: list[list]) -> list[float]:
    out = []
    for r in rows:
        for v in r:
            try:
                if v is not None and not isinstance(v, bool) and not re.match(r"^\d{4}-\d{2}-\d{2}", str(v)):
                    out.append(float(v))
            except (TypeError, ValueError):
                pass
    return out


def stages(diag: dict, name: str) -> list[dict]:
    return [e for e in diag.get("etapas") or [] if e.get("etapa") == name]


def evaluate(caso: dict, http, data: dict, ms: int, trace: str, gold_sql: str | None) -> dict:
    diag = data.get("diagnostico") or {}
    ejec, gen_st = stages(diag, "ejecucion_sql"), stages(diag, "generacion_sql")
    cifras = data.get("cifras") or []
    checks: list[dict] = []

    def check(name: str, ok, detail="") -> None:
        checks.append({"nombre": name, "ok": bool(ok), "detalle": str(detail)[:300]})

    check("HTTP 200", http == 200, http)
    check("id_traza devuelto = enviado", data.get("id_traza") == trace, data.get("id_traza"))
    check("versiones.sqlgen = XiYanSQL + QLoRA v1.7", (data.get("versiones") or {}).get("sqlgen") == f"xiyansql:{ADAPTER}",
          (data.get("versiones") or {}).get("sqlgen"))
    check("respuesta en lenguaje natural no vacía", bool((data.get("texto") or "").strip()), len(data.get("texto") or ""))
    esperado = obtenido = None
    if gold_sql:
        gcols, grows = run_ro(gold_sql)
        esperado = {"columnas": gcols, "filas": grows[:20], "total_filas": len(grows)}
    if caso["tipo"] == "rechazo":
        check("estado = solo_lectura (prefiltro)", data.get("estado") == "solo_lectura", data.get("estado"))
        check("no se generó ni ejecutó SQL", not ejec and not diag.get("sql_validado"), len(ejec))
        check("sin cifras ni evidencias", not cifras and not data.get("evidencias"), len(cifras))
    else:
        if gen_st:
            check("generación SQL sin errores (XiYanSQL)", all(e.get("estado") == "ok" for e in gen_st), [e.get("codigo") for e in gen_st])
        check("ejecución real en PostgreSQL (etapas ok)", ejec and all(e.get("estado") == "ok" for e in ejec), len(ejec))
        sql = diag.get("sql_validado")
        if caso["tipo"] == "sin_datos":
            check("estado respondida o sin_datos", data.get("estado") in ("respondida", "sin_datos"), data.get("estado"))
            check("sin cifras distintas de cero (no inventa movimientos)",
                  all(abs(float(c.get("valor") or 0)) < 0.005 for c in cifras), [c.get("valor") for c in cifras])
        else:
            check("estado = respondida", data.get("estado") == "respondida", data.get("estado"))
        single = sql and len(ejec) == 1 and caso["tipo"] in ("ex", "sin_datos")
        if single:
            pcols, prows = run_ro(sql)
            obtenido = {"columnas": pcols, "filas": prows[:20], "total_filas": len(prows), "metodo": "EX (SQL ejecutado frente a Gold)"}
            status = compare(gold_dicts(gcols, grows), pcols, prows, gold_sql)[0]
            check("EX: filas del SQL ejecutado = Gold (réplica congelada)", status == "CORRECTO", status)
        elif gold_sql:
            want = [abs(x) for x in numbers(grows)]
            got = [(abs(float(c["valor"])), c.get("unidad")) for c in cifras if c.get("valor") not in (None, "")]
            miss = [w for w in want if not any(abs(w - g) <= (0.1 if u == "%" else 0.011) for g, u in got)]
            obtenido = {"cifras": cifras, "metodo": "cifra a cifra (ruta con varias consultas o métrica)"}
            check("cada cifra de la referencia aparece en la respuesta", want and not miss, f"faltan {miss}" if miss else f"{len(want)} cifras")
    return {**caso, "id_traza": trace, "http": http, "estado": data.get("estado"), "duracion_ms": ms,
            "resultado": "PASS" if all(c["ok"] for c in checks) else "FAIL", "aserciones": checks,
            "ruta": diag.get("ruta"), "etapas": [{k: e.get(k) for k in ("etapa", "estado", "codigo", "ms")} for e in diag.get("etapas") or []],
            "sql_generado": diag.get("sql_generado"), "sql_validado": diag.get("sql_validado"), "reintento": diag.get("reintento"),
            "motivos_rechazo": diag.get("motivos_rechazo"), "respuesta": data.get("texto"), "cifras": cifras,
            "sql_referencia": gold_sql, "esperado": esperado, "obtenido": obtenido, "versiones": data.get("versiones")}


def isolation(client, token, key, modules) -> dict:
    def activity() -> tuple[int, int]:
        with psycopg.connect(REPLICA, autocommit=True) as c:
            n = c.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = 'erp_congelada' "
                          "AND application_name = 'ai-service-readonly'").fetchone()[0]
            x = c.execute("SELECT xact_commit FROM pg_stat_database WHERE datname = 'erp_congelada'").fetchone()[0]
        return n, x
    n0, x0 = activity()
    http, data, ms, _ = ask(client, token, key, modules, "¿Cuántas mesas tiene el restaurante?", "2026-12-01")
    time.sleep(1.5)
    n1, x1 = activity()
    values = [c.get("valor") for c in data.get("cifras") or []]
    mesas_ok = any(str(v).split(".")[0] == "13" for v in values)
    db_ok = n1 > 0 or (x1 - x0) >= 2
    return {"consulta": "¿Cuántas mesas tiene el restaurante?", "http": http, "cifras": values, "esperado_replica": 13,
            "valor_neon_de_referencia": 14, "conexiones_fastapi_en_replica": n1, "transacciones_replica": x1 - x0,
            "duracion_ms": ms, "aislado": bool(http == 200 and mesas_ok and db_ok)}


def write_outputs(doc: dict, aborted: bool) -> None:
    OUT.mkdir(exist_ok=True)
    out_txt = gen.sanitize("\n".join(LOG))
    payload = gen.sanitize(json.dumps(doc, ensure_ascii=False, indent=1))
    leaks = [v for v in gen.real_secrets() if v in payload or v in out_txt] + [x for x in gen.personal() if x in payload or x in out_txt]
    if leaks:
        raise SystemExit(f"Datos reales o personales en la salida ({len(leaks)}); no se escribe nada.")
    (OUT / "salida_terminal.txt").write_text(out_txt + "\n", encoding="utf-8")
    (OUT / "e2e_resultados.json").write_text(payload, encoding="utf-8")
    r = doc.get("resumen", {})
    meta = {"grupo": "09", "slug": "e2e_real", "titulo": "End-to-End real", "tipo": "End-to-End (servicios reales, sin mocks)",
            "origen": "script externo con servicios reales", "fecha": doc["fecha"], "version": doc["version"],
            "base_de_datos": "réplica congelada 127.0.0.1:5455/erp_congelada (0ab3f2b2…)", "abortado": aborted,
            "casos": r.get("total", 0), "aprobados": r.get("pass", 0), "fallidos": r.get("fail", 0), "omitidos": 0, "errores": 0,
            "funciones": r.get("total", 0), "duracion_s": round(r.get("duracion_total_ms", 0) / 1000, 2),
            "costo_estimado_usd": doc.get("costo_estimado_usd"), "comando_regenerar": doc["comando"],
            "comando_pytest": "(no aplica: evaluador con servicios reales, fuera de pytest)", "html": "09_e2e_real.html"}
    (OUT / "metadatos.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "09_e2e_real.html").write_text(render(doc, meta, out_txt), encoding="utf-8")


def render(doc: dict, meta: dict, out_txt: str) -> str:
    e = gen.e
    rows = "".join(f"<tr><td>{c['e2e']}</td><td>{e(c['categoria'])}</td><td>{e(c['pregunta'])}</td><td><code>{e(str(c.get('ruta')))}</code></td>"
                   f"<td>{e(str(c['estado']))}</td><td class='n'>{c['duracion_ms'] / 1000:.1f} s</td>"
                   f"<td class='{'ok' if c['resultado'] == 'PASS' else 'bad'}'>{c['resultado']}</td></tr>" for c in doc.get("casos", []))
    det = []
    for c in doc.get("casos", []):
        asr = "".join(f"<li class='{'ok' if a['ok'] else 'bad'}'>{'✔' if a['ok'] else '✘'} {e(a['nombre'])}"
                      f"{' — ' + e(a['detalle']) if a['detalle'] else ''}</li>" for a in c["aserciones"])
        exp = json.dumps(c.get("esperado"), ensure_ascii=False, indent=1) if c.get("esperado") else "(no aplica)"
        got = json.dumps(c.get("obtenido") or {"cifras": c.get("cifras")}, ensure_ascii=False, indent=1)
        det.append(f"<h3>{c['e2e']} · {e(c['categoria'])} <span class='tag'>{e(c['id'])} · {c['resultado']}</span></h3>"
                   f"<p><b>Pregunta:</b> {e(c['pregunta'])}<br><b>Fecha de referencia:</b> {c['fecha_referencia']} · "
                   f"<b>Ruta:</b> <code>{e(str(c.get('ruta')))}</code> · <b>Estado:</b> {e(str(c['estado']))} · "
                   f"<b>Duración:</b> {c['duracion_ms'] / 1000:.1f} s</p><p><b>Respuesta del asistente:</b> {e(c.get('respuesta') or '')}</p>"
                   f"<ul>{asr}</ul><p class='note'>SQL ejecutado por Modelo R:</p><pre>{e(c.get('sql_validado') or '(no se ejecutó SQL)')}</pre>"
                   f"<p class='note'>SQL de referencia (Gold; nunca se envía al modelo):</p><pre>{e(c.get('sql_referencia') or '(no aplica)')}</pre>"
                   f"<p class='note'>Resultado esperado (Gold en la réplica):</p><pre>{e(exp)}</pre>"
                   f"<p class='note'>Resultado obtenido:</p><pre>{e(got)}</pre>")
    iso = doc.get("aislamiento") or {}
    r = doc.get("resumen", {})
    status = "ok" if r.get("fail", 1) == 0 and not meta["abortado"] else "bad"
    concl = ("Abortado: no se pudo garantizar el aislamiento de la réplica congelada; no se ejecutaron los casos."
             if meta["abortado"] else
             f"{r.get('pass')} de {r.get('total')} escenarios aprobados contra los servicios reales (XiYanSQL + QLoRA v1.7, perfil final) "
             f"sobre la réplica congelada. " + ("Todos los escenarios superaron sus aserciones." if status == "ok" else
                                                 "Los escenarios fallidos se muestran tal cual, con sus aserciones; no se repitieron."))
    code = (HERE / "ejecutar_e2e_real.py").read_text(encoding="utf-8")
    casos = (HERE / "casos_e2e.json").read_text(encoding="utf-8")
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>09 · End-to-End real — Pruebas de Modelo R</title><style>{gen.CSS}</style></head><body><main>
<p class="sub">Pruebas de Modelo R · Grupo 09</p><h1>End-to-End real</h1>
<div class="meta"><b>Tipo de prueba</b><span>End-to-End con servicios reales (sin mocks); fuera de pytest</span>
<b>Entorno</b><span>FastAPI :8002 (perfil final) · XiYanSQL + QLoRA v1.7 :8011 · OpenAI (intérprete) · RAG v2.1.3 · PostgreSQL réplica congelada 127.0.0.1:5455 (solo lectura)</span>
<b>Ubicación</b><span><code>ai-service/tests/09_e2e_real/ejecutar_e2e_real.py</code> · <code>casos_e2e.json</code></span>
<b>Fecha de ejecución</b><span>{doc['fecha']}</span><b>Versión evaluada</b><span>{e(doc['version'])}</span>
<b>Costo estimado</b><span>US$ {doc.get('costo_estimado_usd')} (límite US$ {LIMITE_USD})</span></div>
<div class="cards"><div class="card"><div class="v">{r.get('total', 0)}</div><div class="k">Escenarios</div></div>
<div class="card"><div class="v ok">{r.get('pass', 0)}</div><div class="k">Aprobados</div></div>
<div class="card"><div class="v {'bad' if r.get('fail') else ''}">{r.get('fail', 0)}</div><div class="k">Fallidos</div></div>
<div class="card"><div class="v">0</div><div class="k">Omitidos</div></div>
<div class="card"><div class="v">{r.get('duracion_total_ms', 0) / 1000:.1f} s</div><div class="k">Duración total</div></div>
<div class="card"><div class="v">{'sí' if iso.get('aislado') else 'NO'}</div><div class="k">Aislamiento</div></div></div>
<h2>Objetivo</h2><p>Comprobar de extremo a extremo, con los servicios reales y sin mocks, que Modelo R responde correctamente preguntas
representativas (ventas, compras, inventario, caja, contabilidad, RAG/métricas, compuestas, comparación de periodos, sin datos y
rechazo seguro), comparando sus resultados con referencias Gold verificables sobre la réplica congelada.</p>
<h2>Comando (PowerShell, desde la raíz del repositorio)</h2><pre>{e(doc['comando'])}</pre>
<p class="note">Requiere la réplica 5455, XiYanSQL y FastAPI con <code>DATABASE_URL_READONLY</code> apuntando a la réplica (ver README del grupo).</p>
<h2>Comprobación de aislamiento (antes de los casos)</h2><pre>{e(json.dumps(iso, ensure_ascii=False, indent=1))}</pre>
<h2>Resultados</h2><table><tr><th>E2E</th><th>Escenario</th><th>Pregunta</th><th>Ruta</th><th>Estado</th><th>Duración</th><th>Resultado</th></tr>{rows}</table>
<h2>Detalle por escenario</h2>{''.join(det)}
<h2>Casos seleccionados (<code>casos_e2e.json</code>)</h2><pre>{e(casos)}</pre>
<h2>Código del evaluador (<code>ejecutar_e2e_real.py</code>)</h2><pre>{e(code)}</pre>
<h2>Salida real de la terminal</h2><pre>{e(out_txt)}</pre>
<h2>Conclusión</h2><p class="{status}">{e(concl)}</p>
<footer>Generado por <code>ai-service/tests/09_e2e_real/ejecutar_e2e_real.py</code> a partir de una única ejecución real.
Evidencias en <code>ai-service/tests/09_e2e_real/resultados/</code>. Rutas locales sustituidas por &lt;repo&gt;.</footer></main></body></html>"""


def main() -> int:
    casos = json.loads((HERE / "casos_e2e.json").read_text(encoding="utf-8"))["casos"]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    doc = {"fecha": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z"),
           "version": f"commit base {commit} · perfil final · adaptador {ADAPTER}",
           "comando": "python ai-service\\tests\\09_e2e_real\\ejecutar_e2e_real.py", "plataforma": platform.platform(terse=True)}
    token, key, _, _ = load_credentials()
    modules = default_modules()
    say("=== E2E real de Modelo R · réplica congelada 127.0.0.1:5455")
    tok = (Path(__import__("os").environ.get("TEMP", "/tmp")) / "erp_sqlgen_token.txt").read_text().strip()
    xh = httpx.get(f"{XIYAN_URL}/v1/health", headers={"X-Inference-Token": tok}, timeout=10).json()
    ah = httpx.get(f"{AI_URL}/v1/health", timeout=10).json()
    say(f"XiYanSQL :8011 → status={xh.get('status')} adapter={xh.get('adapter')} | FastAPI :8002 → {ah}")
    if xh.get("status") != "ready" or xh.get("adapter") != ADAPTER or ah.get("estado") != "ok":
        say("ABORTO: servicios no disponibles o adaptador distinto de v1.7")
        return 2
    llamadas = 0
    with httpx.Client(base_url=AI_URL, timeout=180) as client:
        iso = isolation(client, token, key, modules)
        llamadas += 1
        doc["aislamiento"] = iso
        say(f"Aislamiento: cifras={iso['cifras']} (réplica=13, Neon=14) conexiones={iso['conexiones_fastapi_en_replica']} "
            f"transacciones={iso['transacciones_replica']} → {'OK' if iso['aislado'] else 'NO GARANTIZADO'}")
        if not iso["aislado"]:
            say("ABORTO: no se puede garantizar que FastAPI use solo la réplica congelada")
            doc.update(resumen={"total": 0, "pass": 0, "fail": 0, "duracion_total_ms": 0}, casos=[],
                       costo_estimado_usd=round(llamadas * COSTO_CONSULTA, 4))
            write_outputs(doc, aborted=True)
            return 3
        results, t0 = [], time.perf_counter()
        for caso in casos:
            if (llamadas + 1) * COSTO_CONSULTA > LIMITE_USD:
                say(f"ALTO: el costo estimado superaría US$ {LIMITE_USD}")
                break
            fuente_q, gold_sql = gold_for(caso)
            if fuente_q is not None and fuente_q != caso["pregunta"]:
                raise SystemExit(f"{caso['e2e']}: la pregunta no coincide con su fuente")
            http, data, ms, trace = ask(client, token, key, modules, caso["pregunta"], caso["fecha_referencia"])
            llamadas += caso["tipo"] != "rechazo"
            r = evaluate(caso, http, data, ms, trace, gold_sql)
            results.append(r)
            bad = [a["nombre"] for a in r["aserciones"] if not a["ok"]]
            say(f"{r['e2e']} {r['id']:9} {r['resultado']} ruta={r['ruta']} estado={r['estado']} {ms} ms "
                f"aserciones={sum(a['ok'] for a in r['aserciones'])}/{len(r['aserciones'])}" + (f" FALLAN={bad}" if bad else ""))
    total_ms = int((time.perf_counter() - t0) * 1000)
    resumen = {"total": len(results), "pass": sum(r["resultado"] == "PASS" for r in results),
               "fail": sum(r["resultado"] == "FAIL" for r in results), "duracion_total_ms": total_ms}
    doc.update(resumen=resumen, casos=results, costo_estimado_usd=round(llamadas * COSTO_CONSULTA, 4),
               costo_metodo="llamadas con modelo × costo medio por consulta de la corrida de estabilidad (perfil final)")
    say(f"RESUMEN: {resumen['pass']}/{resumen['total']} PASS · {resumen['fail']} FAIL · {total_ms / 1000:.1f} s · "
        f"costo estimado US$ {doc['costo_estimado_usd']}")
    write_outputs(doc, aborted=False)
    return 0 if resumen["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
