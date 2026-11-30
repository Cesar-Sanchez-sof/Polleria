"""PostgreSQL embebido, aislado y desechable (pgserver, WSL) para VES y TS. Nunca se conecta a Neon.

Comandos (con ~/erp_eval_pg/venv/bin/python):
    replica_pg.py construir --replica <dir>/replica_neon.json            # base erp_replica con los datos de Neon
    replica_pg.py validar   --replica <dir>/replica_neon.json --gold <dir>/gold_350.json --salida <dir>/replica_validacion.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from datetime import date, datetime, time
from decimal import Decimal

import psycopg
from psycopg import sql as S

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comparar_modelo_r_60 import canon  # noqa: E402  (mismo canon que EX)

PGDATA = pathlib.Path.home() / "erp_eval_pg" / "pgdata"
_SERVER = None


def server_uri() -> str:
    global _SERVER
    if _SERVER is None:
        import pgserver
        _SERVER = pgserver.get_server(str(PGDATA), cleanup_mode=None)
    return _SERVER.get_uri()


def db_uri(name: str) -> str:
    base = server_uri()
    head, _, tail = base.partition("?")
    return head.rsplit("/", 1)[0] + "/" + name + ("?" + tail if tail else "")


def dec(v):
    if isinstance(v, dict):
        k, x = next(iter(v.items()))
        return {"$dec": Decimal, "$ts": datetime.fromisoformat, "$date": date.fromisoformat, "$time": time.fromisoformat}[k](x)
    return v


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date, time)):
        return v.isoformat()
    return v


def create_db(name: str, schema: dict, rows: dict[str, list[list]], with_fk: bool = True) -> str:
    """Crea (o recrea) la base ``name`` con el esquema de la réplica y las filas dadas. Devuelve su URI."""
    with psycopg.connect(server_uri(), autocommit=True) as c:
        c.execute(S.SQL("DROP DATABASE IF EXISTS {}").format(S.Identifier(name)))
        c.execute(S.SQL("CREATE DATABASE {}").format(S.Identifier(name)))
    uri = db_uri(name)
    with psycopg.connect(uri, autocommit=True) as c:
        for enum, labels in schema["enums"].items():
            c.execute(S.SQL("CREATE TYPE {} AS ENUM ({})").format(S.Identifier(enum), S.SQL(", ").join(map(S.Literal, labels))))
        for t, spec in schema["tablas"].items():
            cols = [S.SQL("{} {}").format(S.Identifier(col["nombre"]),
                                          S.SQL(f'"{col["udt"]}"' if col["udt"] in schema["enums"] else col["tipo"]))
                    for col in spec["columnas"]]
            c.execute(S.SQL("CREATE TABLE {} ({})").format(S.Identifier(t), S.SQL(", ").join(cols)))
            names = [col["nombre"] for col in spec["columnas"]]
            data = rows.get(t, [])
            if data:
                with c.cursor() as cur:
                    cur.executemany(S.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                        S.Identifier(t), S.SQL(", ").join(map(S.Identifier, names)),
                        S.SQL(", ").join(S.Placeholder() * len(names))), [[dec(v) for v in r] for r in data])
            if spec["pk"]:
                c.execute(S.SQL("ALTER TABLE {} ADD PRIMARY KEY ({})").format(S.Identifier(t), S.SQL(", ").join(map(S.Identifier, spec["pk"]))))
        if with_fk:
            for fk in schema["fks"]:
                c.execute(S.SQL("ALTER TABLE {} ADD FOREIGN KEY ({}) REFERENCES {} ({})").format(
                    S.Identifier(fk["tabla"]), S.Identifier(fk["columna"]), S.Identifier(fk["ref_tabla"]), S.Identifier(fk["ref_columna"])))
        c.execute("ANALYZE")
    return uri


def run_ro(conn, sql: str, timeout_ms: int = 15000):
    """Ejecuta en transacción READ ONLY; devuelve (columnas, filas jsonables)."""
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute(S.SQL("SET LOCAL statement_timeout = {}").format(S.Literal(timeout_ms)))
        cur = conn.execute(sql)
        return [d.name for d in cur.description or ()], [[jsonable(v) for v in r] for r in cur.fetchall()]


def multiset(rows):
    from collections import Counter
    return Counter(tuple(canon(v) for v in r) for r in rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=("construir", "validar"))
    ap.add_argument("--replica", type=pathlib.Path, required=True)
    ap.add_argument("--gold", type=pathlib.Path)
    ap.add_argument("--salida", type=pathlib.Path)
    a = ap.parse_args()
    schema = json.loads(a.replica.read_text(encoding="utf-8"))
    if a.accion == "construir":
        create_db("erp_replica", schema, {t: s["filas"] for t, s in schema["tablas"].items()})
        print("[REPLICA] base erp_replica creada en PostgreSQL embebido (aislado)")
        return 0
    gold = json.loads(a.gold.read_text(encoding="utf-8"))
    res, ok = [], 0
    with psycopg.connect(db_uri("erp_replica"), autocommit=False) as c:
        for g in gold["casos"]:
            try:
                _, rows = run_ro(c, g["sql_gold"])
                same = multiset(rows) == multiset(g["filas"])
            except Exception as exc:  # se registra
                rows, same = None, False
                c.rollback()
                g = {**g, "err_replica": type(exc).__name__}
            ok += same
            res.append({"id": g["id"], "igual_a_neon": same, "filas_replica": None if rows is None else len(rows),
                         "filas_neon": len(g["filas"]), "error": g.get("err_replica")})
    out = {"gold": str(a.gold.name), "casos": len(res), "identicos": ok, "distintos": [r["id"] for r in res if not r["igual_a_neon"]],
           "detalle": res}
    a.salida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[REPLICA] Gold idéntico a Neon en {ok}/{len(res)} casos | distintos: {out['distintos'][:15]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
