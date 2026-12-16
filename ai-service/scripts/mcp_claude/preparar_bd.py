"""BD de pruebas AISLADA para el MCP Claude (WSL). No toca Neon, la réplica congelada (5455) ni sus datos.

1. Instancia PostgreSQL propia (binarios de pgserver): datos en ~/erp_mcp_claude_pg, SOLO 127.0.0.1:5466.
2. Base ``erp_mcp_claude`` cargada con ``replica_pg.create_db`` desde el archivo congelado ``replica_neon.json``
   (solo se lee el archivo; la instancia 5455 no se consulta).
3. Rol ``ai_readonly`` generado con ``build_role_sql``: SELECT solo sobre las columnas de la allowlist,
   ``default_transaction_read_only = on``, timeouts.

    ~/erp_eval_pg/venv/bin/python preparar_bd.py iniciar|cargar|detener
"""

from __future__ import annotations

import pathlib
import json
import subprocess
import sys

import psycopg

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "ai-service" / "scripts" / "eval"), str(ROOT / "ai-service" / "src")]
import replica_pg  # noqa: E402
from ai_service.execution.readonly_role import DEFAULT_ALLOWLIST, build_role_sql  # noqa: E402
from ai_service.validation.allowlist import load_allowlist  # noqa: E402

BIN = pathlib.Path.home() / "erp_eval_pg/venv/lib/python3.12/site-packages/pgserver/pginstall/bin"
DATA = pathlib.Path.home() / "erp_mcp_claude_pg"
PORT = 5466
DB = "erp_mcp_claude"
ADMIN = f"postgresql://{pathlib.Path.home().name}@127.0.0.1:{PORT}/postgres"
REPLICA = ROOT / "eval/sql/results/modelo_r_comparacion_robust/A/ts/replica_neon.json"
RO_PASSWORD = "mcp_claude_local"  # instancia local con -A trust, solo loopback; no es un secreto

assert PORT != 5455 and "erp_eval_pg/congelada" not in str(DATA)


def iniciar() -> None:
    if not (DATA / "PG_VERSION").exists():
        subprocess.run([str(BIN / "initdb"), "-D", str(DATA), "-A", "trust", "-E", "UTF8", "--no-instructions"],
                       check=True, capture_output=True)
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-w", "-t", "60", "-l", str(DATA / "log"), "-o",
                    f"-c listen_addresses=127.0.0.1 -p {PORT} -k {DATA}", "start"], check=True)
    print(f"[MCP-CLAUDE] PostgreSQL aislado en 127.0.0.1:{PORT}")


def detener() -> None:
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-m", "fast", "stop"], check=True)


def cargar() -> None:
    replica_pg.server_uri = lambda: ADMIN  # SIEMPRE esta instancia (create_db hace DROP DATABASE)
    schema = json.loads(REPLICA.read_text(encoding="utf-8"))
    replica_pg.create_db(DB, schema, {t: s["filas"] for t, s in schema["tablas"].items()})
    role_sql = build_role_sql(load_allowlist(DEFAULT_ALLOWLIST)).replace(":'ai_password'", f"'{RO_PASSWORD}'")
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute("DROP ROLE IF EXISTS ai_readonly")
        c.execute(f"REVOKE ALL ON DATABASE {DB} FROM PUBLIC")
    with psycopg.connect(ADMIN.rsplit("/", 1)[0] + f"/{DB}", autocommit=True) as c:
        c.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        c.execute(role_sql.replace("BEGIN;", "").replace("COMMIT;", ""))
        c.execute(f"GRANT CONNECT ON DATABASE {DB} TO ai_readonly")
    ro = f"postgresql://ai_readonly:{RO_PASSWORD}@127.0.0.1:{PORT}/{DB}"
    with psycopg.connect(ro, autocommit=True) as c:
        flag = c.execute("SHOW transaction_read_only").fetchone()[0]
        try:
            c.execute("CREATE TABLE prueba_escritura (x int)")
            escritura = "PERMITIDA"
        except psycopg.Error:
            escritura = "rechazada"
    print(f"[MCP-CLAUDE] {DB} cargada | tablas={len(schema['tablas'])} | read_only={flag} | escritura {escritura}")


ANON_DB = "erp_mcp_claude_anon"  # endpoint REMOTO de ERP Claude (Claude.ai): nunca Neon


def anonimizar() -> None:
    """Copia anonimizada para el acceso remoto: misma réplica congelada, sin texto de columnas fuera de la allowlist,
    proveedores renombrados y texto libre autorizado redactado; ai_readonly con GRANT por columna."""
    from ai_service.mcp_claude.redaction import redact_text

    replica_pg.server_uri = lambda: ADMIN  # SIEMPRE esta instancia
    schema = json.loads(REPLICA.read_text(encoding="utf-8"))
    replica_pg.create_db(ANON_DB, schema, {t: s["filas"] for t, s in schema["tablas"].items()})
    allow = load_allowlist(DEFAULT_ALLOWLIST)
    role_sql = build_role_sql(allow).replace(":'ai_password'", f"'{RO_PASSWORD}'")
    grants = "\n".join(l for l in role_sql.splitlines() if l.startswith(("REVOKE", "GRANT")))
    anon = ADMIN.rsplit("/", 1)[0] + f"/{ANON_DB}"
    with psycopg.connect(anon, autocommit=True) as c:
        cols = c.execute("""SELECT table_name, column_name, is_nullable FROM information_schema.columns
                            WHERE table_schema = 'public' AND data_type IN ('character varying', 'text')""").fetchall()
        hidden = 0
        for table, column, nullable in cols:
            if column not in allow.tables.get(table, {}):
                value = "NULL" if nullable == "YES" else "'anonimizado'"
                c.execute(f'UPDATE "{table}" SET "{column}" = {value} WHERE "{column}" IS NOT NULL')
                hidden += 1
        c.execute("UPDATE supplier SET business_name = 'Proveedor ' || id")
        redacted = 0
        for table, column, _ in cols:
            if column in allow.tables.get(table, {}):
                for pk, text in c.execute(f'SELECT id, "{column}" FROM "{table}" WHERE "{column}" IS NOT NULL').fetchall():
                    clean = redact_text(text)
                    if clean != text:
                        c.execute(f'UPDATE "{table}" SET "{column}" = %s WHERE id = %s', (clean, pk))
                        redacted += 1
        c.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        c.execute(grants)
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute(f"REVOKE ALL ON DATABASE {ANON_DB} FROM PUBLIC")
        c.execute(f"GRANT CONNECT ON DATABASE {ANON_DB} TO ai_readonly")
    print(f"[MCP-CLAUDE] {ANON_DB}: columnas de texto fuera de la allowlist vaciadas={hidden} | "
          f"proveedores renombrados | textos redactados={redacted}")


if __name__ == "__main__":
    {"iniciar": iniciar, "cargar": cargar, "detener": detener, "anonimizar": anonimizar}[sys.argv[1]]()
