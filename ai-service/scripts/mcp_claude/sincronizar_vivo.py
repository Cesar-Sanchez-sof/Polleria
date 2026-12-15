"""Copia RESTRINGIDA y ACTUALIZADA de Neon para ERP Claude remoto (Claude.ai), sin exponer xiyansql_readonly.

Cada ``--intervalo`` segundos:
1. ``scripts/eval/exportar_replica.py`` lee de Neon (DATABASE_URL_READONLY, transacción READ ONLY) SOLO las tablas y
   columnas de la allowlist. La credencial de Modelo R se usa únicamente en este proceso local; nunca llega al MCP remoto.
2. La carga en ``erp_mcp_claude_vivo`` (instancia aislada 127.0.0.1:5466) se hace en UNA transacción
   (TRUNCATE + INSERT): las consultas ven la versión anterior completa hasta el COMMIT, nunca una mezcla.
3. El MCP remoto lee con ``ai_readonly``: GRANT SELECT por columna de la allowlist (aislamiento efectivo en la BD).

    .venv-mcp-claude\\Scripts\\python.exe scripts\\mcp_claude\\sincronizar_vivo.py [--intervalo 60] [--una-vez]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql as S

SERVICE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SERVICE / "scripts" / "eval"), str(SERVICE / "src")]
import replica_pg  # noqa: E402
from ai_service.execution.readonly_role import DEFAULT_ALLOWLIST, build_role_sql  # noqa: E402
from ai_service.validation.allowlist import load_allowlist  # noqa: E402

PORT, DB = 5466, "erp_mcp_claude_vivo"
WSL_USER = subprocess.run(["wsl", "-e", "whoami"], capture_output=True, text=True).stdout.strip() or "ronaldo"
ADMIN = f"postgresql://{WSL_USER}@127.0.0.1:{PORT}/postgres"  # instancia local aislada (trust solo en loopback)
WORK = Path(os.environ["LOCALAPPDATA"]) / "erp-mcp" / "vivo"   # fuera del repositorio
ESTADO = WORK / "estado.json"


def exportar() -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    out = WORK / "replica_vivo.json"
    subprocess.run([sys.executable, str(SERVICE / "scripts/eval/exportar_replica.py"), "--salida", str(out)],
                   check=True, capture_output=True, timeout=120)
    return json.loads(out.read_text(encoding="utf-8"))


def crear(schema: dict) -> None:
    replica_pg.server_uri = lambda: ADMIN  # SIEMPRE la instancia 5466 (create_db hace DROP DATABASE)
    # Sin FK: la recarga atómica (TRUNCATE + INSERT) no depende del orden; Claude ve las relaciones desde Prisma.
    replica_pg.create_db(DB, schema, {t: s["filas"] for t, s in schema["tablas"].items()}, with_fk=False)
    grants = "\n".join(l for l in build_role_sql(load_allowlist(DEFAULT_ALLOWLIST)).splitlines()
                       if l.startswith(("REVOKE", "GRANT")))
    with psycopg.connect(ADMIN.rsplit("/", 1)[0] + f"/{DB}", autocommit=True) as c:
        c.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        c.execute(grants)
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute(f"REVOKE ALL ON DATABASE {DB} FROM PUBLIC")
        c.execute(f"GRANT CONNECT ON DATABASE {DB} TO ai_readonly")


def actualizar(schema: dict) -> None:
    with psycopg.connect(ADMIN.rsplit("/", 1)[0] + f"/{DB}") as c:  # una transacción: atómica para los lectores
        tables = list(schema["tablas"])
        c.execute(S.SQL("TRUNCATE {} CASCADE").format(S.SQL(", ").join(map(S.Identifier, tables))))
        for t, spec in schema["tablas"].items():
            names = [col["nombre"] for col in spec["columnas"]]
            if spec["filas"]:
                with c.cursor() as cur:
                    cur.executemany(S.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                        S.Identifier(t), S.SQL(", ").join(map(S.Identifier, names)),
                        S.SQL(", ").join(S.Placeholder() * len(names))), [[replica_pg.dec(v) for v in r] for r in spec["filas"]])
        c.execute("ANALYZE")


def firma(schema: dict) -> str:
    return json.dumps({t: [c["nombre"] + c["tipo"] for c in s["columnas"]] for t, s in schema["tablas"].items()},
                      sort_keys=True)


def ciclo(previa: str | None) -> str:
    started = time.perf_counter()
    schema = exportar()
    actual = firma(schema)
    with psycopg.connect(ADMIN, autocommit=True) as c:
        exists = c.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB,)).fetchone()
    (actualizar if exists and actual == previa else crear)(schema)  # estructura nueva o cambiada → recrear
    filas = sum(len(s["filas"]) for s in schema["tablas"].values())
    estado = {"bd": DB, "neon_exportado": schema.get("exportado"), "cargado": datetime.now().isoformat(timespec="seconds"),
              "tablas": len(schema["tablas"]), "filas": filas, "segundos": round(time.perf_counter() - started, 1)}
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    print(f"[VIVO] {estado['cargado']} | Neon {estado['neon_exportado']} | {filas} filas | {estado['segundos']} s", flush=True)
    return actual


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intervalo", type=int, default=60)
    ap.add_argument("--una-vez", action="store_true")
    a = ap.parse_args()
    previa = None
    while True:
        try:
            previa = ciclo(previa)
        except Exception as exc:  # noqa: BLE001 - se conserva la última copia buena; sin mensajes con credenciales
            print(f"[VIVO] ciclo fallido ({type(exc).__name__}); se mantiene la copia anterior", flush=True)
        if a.una_vez:
            return 0
        time.sleep(max(a.intervalo, 15))


if __name__ == "__main__":
    sys.exit(main())
