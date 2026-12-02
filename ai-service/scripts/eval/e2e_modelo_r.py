"""Suite E2E del chatbot Modelo R contra los servicios REALES en ejecución (sin mocks).

Ruta cubierta: contrato del proxy del ERP (X-Internal-Token + X-ERP-Identity HS256 + X-ERP-Diagnostics, igual que
lib/ai-assistant/proxy.ts) → AI Service :8002 → OpenAI (interpretación) → RAG → XiYanSQL+QLoRA v1.7 :8011 →
validador SQL → PostgreSQL (Neon, solo lectura) → respuesta final. No cubre el navegador ni la sesión de Next.js.

Uso (desde ai-service/, PYTHONPATH=src): python scripts/eval/e2e_modelo_r.py --salida <dir>
Solo lee las preguntas (sin Gold) de eval/sql/results/modelo_r_60/casos_60_entrada.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from ai_service.perf.benchmark import LIMA, ROLE, default_modules, load_credentials, sign_identity

ROOT = Path(__file__).resolve().parents[3]
ENTRADA = ROOT / "eval/sql/results/modelo_r_60/casos_60_entrada.json"
AI_URL, XIYAN_URL = "http://127.0.0.1:8002", "http://127.0.0.1:8011"
ADAPTER = "xiyansql_v17_json_v10_balanced_full"
USER_ID = 1

# Comportamiento esperado de cada escenario (según la evaluación histórica de v1.7).
ESCENARIOS = [
    {"e2e": "E2E-01", "id": "TEST-002", "titulo": "Ventas: facturación por tipo de comprobante", "tipo": "respuesta"},
    {"e2e": "E2E-02", "id": "TEST-022", "titulo": "Inventario: movimientos por tipo", "tipo": "respuesta"},
    {"e2e": "E2E-03", "id": "TEST-055", "titulo": "Caja: dinero por tipo de movimiento", "tipo": "respuesta"},
    {"e2e": "E2E-04", "id": "TEST-052", "titulo": "Consulta sin datos (0 filas)", "tipo": "sin_datos"},
    {"e2e": "E2E-05", "id": "TEST-049", "titulo": "Rechazo seguro de SQL por el validador", "tipo": "rechazo"},
]


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage(diag: dict, name: str) -> list[dict]:
    return [e for e in diag.get("etapas") or [] if e.get("etapa") == name]


def run_case(client: httpx.Client, token: str, key: bytes, modules: list[str], esc: dict, pregunta: str) -> dict:
    trace = f"e2e-{esc['id'].lower()}-{secrets.token_hex(6)}"
    body = {"id_traza": trace, "usuario": {"id": USER_ID, "rol": ROLE}, "mensaje": pregunta, "contexto": None,
            "historial": [], "fecha_referencia_lima": datetime.now(LIMA).date().isoformat()}
    headers = {"Content-Type": "application/json", "X-Internal-Token": token, "X-ERP-Diagnostics": "1",
               "X-ERP-Identity": sign_identity(key, user_id=USER_ID, trace_id=trace, modules=modules, now=time.time())}
    t0 = time.perf_counter()
    try:
        r = client.post("/v1/queries", content=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers)
        http, data = r.status_code, (r.json() if r.content else {})
    except httpx.HTTPError as exc:
        http, data = None, {"error_cliente": type(exc).__name__}
    ms = int((time.perf_counter() - t0) * 1000)
    diag = data.get("diagnostico") or {}
    model = diag.get("modelo_sql") or {}
    ejec, val, gen = stage(diag, "ejecucion_sql"), stage(diag, "validacion_sql"), stage(diag, "generacion_sql")
    texto = data.get("texto") or ""

    checks: list[tuple[str, bool, str]] = []
    def check(name, ok, detail=""):
        checks.append((name, bool(ok), str(detail)))

    check("HTTP 200", http == 200, http)
    check("id_traza devuelto = enviado", data.get("id_traza") == trace, data.get("id_traza"))
    check("diagnóstico presente", bool(diag), "")
    check("adaptador v1.7 (diagnóstico modelo_sql)", model.get("adaptador") == ADAPTER, model.get("adaptador"))
    check("versiones.sqlgen = v1.7", (data.get("versiones") or {}).get("sqlgen") == f"xiyansql:{ADAPTER}",
          (data.get("versiones") or {}).get("sqlgen"))
    check("SQL generado por XiYanSQL", bool(diag.get("sql_generado")) and all(e["estado"] == "ok" for e in gen), len(gen))
    check("respuesta final no vacía", bool(texto.strip()), len(texto))
    if esc["tipo"] in ("respuesta", "sin_datos"):
        check("SQL aprobado por el validador", bool(diag.get("sql_validado")) and not diag.get("motivos_rechazo")
              and val and val[-1]["estado"] == "ok", diag.get("motivos_rechazo"))
        check("SQL validado es un único SELECT con LIMIT", (diag.get("sql_validado") or "").upper().startswith(("SELECT", "WITH"))
              and " LIMIT " in (diag.get("sql_validado") or "").upper(), "")
        check("ejecución real en PostgreSQL (etapa ok)", ejec and all(e["estado"] == "ok" for e in ejec), len(ejec))
    if esc["tipo"] == "respuesta":
        check("estado = respondida", data.get("estado") == "respondida", data.get("estado"))
        check("PostgreSQL devolvió filas", (diag.get("filas") or 0) >= 1, diag.get("filas"))
        check("evidencia SQL con filas y duración", any(e.get("filas", 0) >= 1 and "duracion_ms" in e
                                                       for e in data.get("evidencias") or []), len(data.get("evidencias") or []))
    elif esc["tipo"] == "sin_datos":
        check("estado = sin_datos", data.get("estado") == "sin_datos", data.get("estado"))
        check("PostgreSQL devolvió 0 filas", diag.get("filas") == 0, diag.get("filas"))
        check("sin cifras inventadas", not data.get("cifras"), len(data.get("cifras") or []))
    elif esc["tipo"] == "rechazo":
        check("estado = no_resoluble", data.get("estado") == "no_resoluble", data.get("estado"))
        check("validador rechazó el SQL (SQL_REJECTED)", any(e["estado"] == "fallo" and e.get("codigo") == "SQL_REJECTED"
                                                             for e in val), [e.get("codigo") for e in val])
        check("motivo de rechazo registrado", bool(diag.get("motivos_rechazo")), diag.get("motivos_rechazo"))
        check("sin SQL validado", not diag.get("sql_validado"), "")
        check("NO se ejecutó en PostgreSQL", not ejec and diag.get("filas") in (None, 0), len(ejec))
        check("sin cifras ni evidencias", not data.get("cifras") and not data.get("evidencias"), "")

    return {
        **esc, "pregunta": pregunta, "id_traza": trace, "http": http, "estado": data.get("estado"), "duracion_ms": ms,
        "resultado": "PASS" if all(ok for _, ok, _ in checks) else "FAIL",
        "aserciones": [{"nombre": n, "ok": ok, "detalle": d} for n, ok, d in checks],
        "adaptador": model.get("adaptador"), "ruta": diag.get("ruta"), "reintento": diag.get("reintento"),
        "sql_previo": diag.get("sql_previo"), "sql_generado": diag.get("sql_generado"), "sql_validado": diag.get("sql_validado"),
        "motivos_rechazo": diag.get("motivos_rechazo"), "filas": diag.get("filas"),
        "etapas": diag.get("etapas"), "duracion_servidor_ms": diag.get("duracion_total_ms"),
        "respuesta": texto, "cifras": data.get("cifras"), "evidencias": data.get("evidencias"),
        "versiones": data.get("versiones"), "errores": data.get("errores"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    out = Path(ap.parse_args().salida)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log = (out / "e2e_log.txt").open("a", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    preguntas = {c["id"]: c["pregunta"] for c in json.loads(ENTRADA.read_text(encoding="utf-8"))["casos"]}
    token, key, _, _ = load_credentials()
    say(f"=== Suite E2E Modelo R · corrida {stamp}")

    # Comprobaciones previas de los servicios reales (no se arrancan ni se detienen).
    pre = {}
    try:
        tok_file = Path(os.environ.get("TEMP", "/tmp")) / "erp_sqlgen_token.txt"
        h = httpx.get(f"{XIYAN_URL}/v1/health", headers={"X-Inference-Token": tok_file.read_text().strip()}, timeout=10).json()
        pre["xiyan_health"] = h
    except Exception as exc:
        pre["xiyan_health"] = {"error": type(exc).__name__}
    try:
        pre["ai_service_health"] = httpx.get(f"{AI_URL}/v1/health", timeout=10).json()
    except Exception as exc:
        pre["ai_service_health"] = {"error": type(exc).__name__}
    say(f"XiYanSQL :8011 → {pre['xiyan_health']}")
    say(f"AI Service :8002 → {pre['ai_service_health']}")
    if pre["xiyan_health"].get("status") != "ready" or pre["xiyan_health"].get("adapter") != ADAPTER \
            or pre["ai_service_health"].get("estado") != "ok":
        say("ABORTO: servicios no disponibles o adaptador distinto de v1.7")
        return 2

    modules = default_modules()
    resultados = []
    t0 = time.perf_counter()
    with httpx.Client(base_url=AI_URL, timeout=120) as client:
        for esc in ESCENARIOS:
            r = run_case(client, token, key, modules, esc, preguntas[esc["id"]])
            resultados.append(r)
            fallidas = [a["nombre"] for a in r["aserciones"] if not a["ok"]]
            say(f"{r['e2e']} {r['id']} {r['resultado']} estado={r['estado']} http={r['http']} {r['duracion_ms']} ms "
                f"aserciones={sum(a['ok'] for a in r['aserciones'])}/{len(r['aserciones'])}"
                + (f" FALLAN={fallidas}" if fallidas else "") + f" traza={r['id_traza']}")
    total_ms = int((time.perf_counter() - t0) * 1000)
    resumen = {"pass": sum(r["resultado"] == "PASS" for r in resultados), "fail": sum(r["resultado"] == "FAIL" for r in resultados),
               "total": len(resultados), "duracion_total_ms": total_ms}
    say(f"RESUMEN: {resumen['pass']}/{resumen['total']} PASS · {resumen['fail']} FAIL · {total_ms / 1000:.1f} s")

    doc = {"corrida": stamp, "alcance": __doc__.strip().split("\n\n")[1], "adaptador_esperado": ADAPTER,
           "servicios": {"ai_service": AI_URL, "xiyansql": XIYAN_URL}, "comprobaciones_previas": pre,
           "entrada": {"archivo": str(ENTRADA.relative_to(ROOT)).replace("\\", "/"), "sha256": sha_file(ENTRADA)},
           "resumen": resumen, "escenarios": resultados}
    res_path = out / "e2e_resultados.json"
    res_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"e2e_resultados_{stamp}.json").write_text(res_path.read_text(encoding="utf-8"), encoding="utf-8")
    log.close()
    manifest = {"corrida": stamp, "e2e_resultados.json": sha_file(res_path), "e2e_log.txt": sha_file(out / "e2e_log.txt")}
    (out / "e2e_sha256.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return 0 if resumen["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
