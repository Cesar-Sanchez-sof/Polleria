"""SOLO EVALUACIÓN (WSL). Estado congelado de PostgreSQL para que A′ y B ejecuten el pipeline sobre los MISMOS datos.

1. Instancia PostgreSQL dedicada (binarios de pgserver), separada de la que usa ts_erp.py: datos en
   ~/erp_eval_pg/congelada_pgdata, escucha SOLO en 127.0.0.1:5455 (Windows la alcanza por el reenvío de localhost de WSL2).
2. Base ``erp_congelada`` cargada con ``replica_pg.create_db`` desde la réplica de la suite TS congelada
   (ts/replica_neon.json, sha 0ab3f2b2…): el mismo estado que la instancia ``replica_benchmark`` de la TS.
3. Rol ``xiyansql_readonly`` (como en Neon): LOGIN, solo CONNECT/USAGE/SELECT, ``default_transaction_read_only = on``.
4. Referencias de ese estado: ejecuta las 350 SQL Gold (sin cambiarlas) con el rol de solo lectura → gold_congelada.json
   (mismo formato que ejecutar_gold.py) y las compara con el Gold de la corrida consolidada (Neon, 26-11, antes de los datos nuevos).

    ~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py iniciar|cargar|gold|detener
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import time

import psycopg
from psycopg import sql as S

HERE = pathlib.Path(__file__).resolve().parent
EVAL = HERE.parents[3] / "ai-service" / "scripts" / "eval"
sys.path.insert(0, str(EVAL))
import replica_pg  # noqa: E402

BIN = pathlib.Path.home() / "erp_eval_pg/venv/lib/python3.12/site-packages/pgserver/pginstall/bin"
DATA = pathlib.Path.home() / "erp_eval_pg" / "congelada_pgdata"
PORT = 5455
ADMIN = f"postgresql://{pathlib.Path.home().name}@127.0.0.1:{PORT}/postgres"
RO = f"postgresql://xiyansql_readonly@127.0.0.1:{PORT}/erp_congelada"
REPLICA = HERE / "A" / "ts" / "replica_neon.json"
EXPECTED_REPLICA = "0ab3f2b2caf8809ba1864b81548352a3ed21062a8656c8f333e8121d21fe966d"


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def iniciar() -> None:
    if not (DATA / "PG_VERSION").exists():
        subprocess.run([str(BIN / "initdb"), "-D", str(DATA), "-A", "trust", "-E", "UTF8", "--no-instructions"], check=True,
                       capture_output=True)
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-w", "-t", "60", "-l", str(DATA / "log"), "-o",
                    f"-c listen_addresses=127.0.0.1 -p {PORT} -k {DATA}", "start"], check=True)
    print(f"[CONGELADA] PostgreSQL dedicado en 127.0.0.1:{PORT} (datos {DATA})")


def detener() -> None:
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-m", "fast", "stop"], check=True)


def cargar() -> None:
    assert sha(REPLICA) == EXPECTED_REPLICA, "la réplica no es la de la suite TS congelada"
    replica_pg.server_uri = lambda: ADMIN  # misma create_db, otra instancia
    schema = json.loads(REPLICA.read_text(encoding="utf-8"))
    replica_pg.create_db("erp_congelada", schema, {t: s["filas"] for t, s in schema["tablas"].items()})
    with psycopg.connect(ADMIN, autocommit=True) as c:
        if not c.execute("SELECT 1 FROM pg_roles WHERE rolname = 'xiyansql_readonly'").fetchone():
            c.execute("CREATE ROLE xiyansql_readonly LOGIN")
        c.execute("ALTER ROLE xiyansql_readonly SET default_transaction_read_only = on")
        c.execute("REVOKE ALL ON DATABASE erp_congelada FROM PUBLIC")
        c.execute("GRANT CONNECT ON DATABASE erp_congelada TO xiyansql_readonly")
    with psycopg.connect(ADMIN.rsplit("/", 1)[0] + "/erp_congelada", autocommit=True) as c:
        c.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        c.execute("GRANT USAGE ON SCHEMA public TO xiyansql_readonly")
        c.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO xiyansql_readonly")
    with psycopg.connect(RO, autocommit=True) as c:
        ro = c.execute("SHOW transaction_read_only").fetchone()[0]
        try:
            c.execute("CREATE TABLE prueba_escritura (x int)")
            escritura = "PERMITIDA"
        except psycopg.Error:
            escritura = "rechazada"
    print(f"[CONGELADA] erp_congelada cargada desde la réplica {EXPECTED_REPLICA[:8]}… | transaction_read_only={ro} | escritura {escritura}")


def gold() -> None:
    bench = json.loads((HERE / "A" / "benchmark_congelado.json").read_text(encoding="utf-8"))["casos"]
    out, errors = [], []
    with psycopg.connect(RO, autocommit=False) as c:
        for case in bench:
            try:
                started = time.perf_counter()
                cols, rows = replica_pg.run_ro(c, case["sql_gold"])
                out.append({"id": case["id"], "sql_gold": case["sql_gold"], "error": None, "columnas": cols, "truncado": False,
                            "filas": rows, "segundos": round(time.perf_counter() - started, 4)})
            except Exception as exc:  # noqa: BLE001 - se registra
                c.rollback()
                errors.append(case["id"])
                out.append({"id": case["id"], "sql_gold": case["sql_gold"], "error": type(exc).__name__, "columnas": [],
                            "truncado": False, "filas": [], "segundos": None})
    ref = json.loads((HERE.parent / "modelo_r_350_consolidado" / "gold_350.json").read_text(encoding="utf-8"))
    doc = {**{k: v for k, v in ref.items() if k != "casos"}, "commit": "245c50ad4d84309999d17687b724a6b58f4bf292",
           "benchmark": "benchmark_congelado.json", "ejecutado": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "estado": f"erp_congelada (réplica de la suite TS {EXPECTED_REPLICA[:8]}…)", "casos": out}
    for d in ("A", "B"):
        (HERE / d / "gold_350.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    neon = {g["id"]: g for g in json.loads((HERE.parent / "modelo_r_350_consolidado" / "gold_350.json").read_text(encoding="utf-8"))["casos"]}
    same = [g["id"] for g in out if replica_pg.multiset(g["filas"]) == replica_pg.multiset(neon[g["id"]]["filas"])]
    diff = [g["id"] for g in out if g["id"] not in same]
    (HERE / "gold_congelada_vs_consolidada.json").write_text(json.dumps({"identicos": len(same), "distintos": diff, "errores": errors},
                                                                       ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[CONGELADA] Gold ejecutado en erp_congelada: {len(out)} casos, errores {len(errors)} | idéntico al de la corrida "
          f"consolidada (Neon 26-11) en {len(same)}/{len(out)} | distintos {diff[:10]}")


if __name__ == "__main__":
    {"iniciar": iniciar, "cargar": cargar, "gold": gold, "detener": detener}[sys.argv[1]]()
