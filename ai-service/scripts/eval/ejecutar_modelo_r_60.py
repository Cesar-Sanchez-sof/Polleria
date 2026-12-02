"""Ejecuta TEST-001..060 por el pipeline real del chatbot Modelo R (misma app FastAPI y POST /v1/queries).

Lanzar con ``ejecutar_modelo_r_60.ps1`` (mismo entorno que ``iniciar_ai_service.ps1 -Modo optimizado``).
Solo lee la entrada derivada sin Gold. Único añadido: un grabador de solo paso en ``executor._query`` para
conservar columnas y filas (el endpoint no las devuelve). Nunca imprime secretos.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from ai_service.assembly import PerfComponents, build_dev_orchestrator
from ai_service.config.settings import load_service_settings
from ai_service.http.app import create_app
from ai_service.perf.benchmark import LIMA, ROLE, default_modules, load_credentials, sign_identity
from ai_service.perf.console import run_warm_up

SERVICE_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_ADAPTER = os.environ.get("AI_SQLGEN_ADAPTER", "xiyansql_v17_json_v10_balanced_full")
USER_ID = 1


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray, memoryview)):
        return bytes(v).hex()
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    if isinstance(v, dict):
        return {k: jsonable(x) for k, x in v.items()}
    return v


def db_identity(dsn: str) -> dict:
    import psycopg

    with psycopg.connect(dsn, connect_timeout=15) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION READ ONLY")
            row = conn.execute(
                "SELECT current_database(), current_user, now()::text, current_setting('transaction_read_only'),"
                " current_setting('server_version')"
            ).fetchone()
            ident = dict(zip(("database", "user", "now", "transaction_read_only", "server_version"), row))
        try:
            ident["wal_lsn"] = str(conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0])
        except Exception as exc:  # rol sin permiso o réplica
            ident["wal_lsn"] = f"N/D ({type(exc).__name__})"
    return ident


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--solo", help="ID único (prueba operativa)")
    ap.add_argument("--resultados", default="resultados_60.jsonl", help="archivo JSONL dentro de --salida")
    args = ap.parse_args()
    out = Path(args.salida)
    out.mkdir(parents=True, exist_ok=True)
    jsonl, log = out / args.resultados, (out / "registro_ejecucion.txt").open("a", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    casos = json.loads(Path(args.entrada).read_text(encoding="utf-8"))["casos"]
    if args.solo:
        casos = [c for c in casos if c["id"] == args.solo]
    done = set()
    if jsonl.exists():
        done = {json.loads(l)["id"] for l in jsonl.read_text(encoding="utf-8").splitlines() if l.strip()}

    settings = load_service_settings(os.environ, dotenv_path=SERVICE_ROOT / ".env")
    assert settings.sqlgen is not None and settings.sqlgen.adapter == EXPECTED_ADAPTER, "adaptador inesperado"
    perf = PerfComponents()
    orchestrator, _audit = build_dev_orchestrator(settings, perf=perf)
    if settings.perf_opt:
        run_warm_up(perf)
    executor = perf.executor
    assert executor is not None, "sin ejecutor PostgreSQL de solo lectura"

    captured: list[dict] = []
    original_query = executor._query

    def recording_query(connection, sql):  # solo paso: mismo resultado, mismas excepciones
        names, batch = original_query(connection, sql)
        captured.append({"sql": sql, "columnas": list(names), "filas": [list(r) for r in batch]})
        return names, batch

    executor._query = recording_query

    config_path = out / "configuracion_ejecucion.json"
    if not config_path.exists():
        cfg = {
            "adaptador_configurado": settings.sqlgen.adapter,
            "llm": f"{settings.llm.model} (interpretar={settings.llm.reasoning_effort}, explicar={settings.llm.explain_reasoning_effort})"
            if settings.llm else None,
            "rag_mode": settings.rag.mode,
            "perf_opt": settings.perf_opt,
            "perf_cache": settings.perf_cache,
            "usuario_evaluador": USER_ID,
            "rol": ROLE,
            "bd_inicio": db_identity(settings.readonly_dsn),
        }
        config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")

    token, key, _, _ = load_credentials()
    modules = default_modules()
    client = TestClient(create_app(settings, orchestrator), base_url="http://127.0.0.1")
    consecutive_503 = 0
    with jsonl.open("a", encoding="utf-8") as fh:
        for caso in casos:
            if caso["id"] in done:
                continue
            captured.clear()
            trace_id = f"mr60-{caso['id'].lower()}-{secrets.token_hex(6)}"
            body = {"id_traza": trace_id, "usuario": {"id": USER_ID, "rol": ROLE}, "mensaje": caso["pregunta"],
                    "contexto": None, "fecha_referencia_lima": datetime.now(LIMA).date().isoformat(),
                    # Preguntas de seguimiento: turnos anteriores del usuario (contrato CT-B, sin cifras del asistente).
                    "historial": [{"rol": "usuario", "texto": t} for t in caso.get("historial") or []]}
            headers = {"Content-Type": "application/json", "X-Internal-Token": token,
                       "X-ERP-Identity": sign_identity(key, user_id=USER_ID, trace_id=trace_id, modules=modules, now=time.time()),
                       "X-ERP-Diagnostics": "1"}
            t0 = time.perf_counter()
            rec = {"id": caso["id"], "modulo": caso["modulo"], "dificultad": caso["dificultad"], "pregunta": caso["pregunta"],
                   "id_traza": trace_id, "fecha_referencia_lima": body["fecha_referencia_lima"]}
            try:
                resp = client.post("/v1/queries", content=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers)
                data = resp.json() if resp.content else {}
                rec["http"] = resp.status_code
            except Exception as exc:
                data, rec["http"] = {}, None
                rec["error"] = f"{type(exc).__name__}"
            rec["duracion_cliente_ms"] = int((time.perf_counter() - t0) * 1000)
            diag = data.get("diagnostico") or {}
            model = diag.get("modelo_sql") or {}
            rec.update({
                "estado": data.get("estado"),
                "errores": data.get("errores"),
                "adaptador": model.get("adaptador"),
                "ruta": diag.get("ruta"),
                "sql_generado": diag.get("sql_generado"),
                "sql_previo_reintento": diag.get("sql_previo"),
                "reintento": diag.get("reintento"),
                "sql_validado": diag.get("sql_validado"),
                "motivos_rechazo": diag.get("motivos_rechazo"),
                "ejecuciones_pg": jsonable(captured),
                "filas_total": diag.get("filas"),
                "respuesta_texto": data.get("texto"),
                "cifras": data.get("cifras"),
                "etapas": diag.get("etapas"),
                "duracion_servidor_ms": diag.get("duracion_total_ms"),
                "latencia_modelo_ms": model.get("latencia_ms"),
                "versiones": data.get("versiones"),
            })
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            codes = [s.get("codigo") for s in (diag.get("etapas") or []) if s.get("codigo")]
            say(f"{caso['id']} http={rec['http']} estado={rec['estado']} pg={len(captured)} codigos={codes} ms={rec['duracion_cliente_ms']}")

            # Paradas globales: adaptador distinto, seguridad o servicio caído.
            if rec["adaptador"] and rec["adaptador"] != EXPECTED_ADAPTER:
                say("ABORTO: adaptador distinto del esperado"); return 3
            if rec["http"] in (401, 403) or "READ_ONLY_NOT_ENFORCED" in json.dumps(data):
                say("ABORTO: fallo de identidad o de solo lectura"); return 3
            consecutive_503 = consecutive_503 + 1 if rec["http"] in (503, None) else 0
            if consecutive_503 >= 3:
                say("ABORTO: 3 fallos transitorios consecutivos (servicio/conexión)"); return 4

    try:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        cfg["bd_fin"] = db_identity(settings.readonly_dsn)
        config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as exc:
        say(f"identidad BD final no disponible: {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
