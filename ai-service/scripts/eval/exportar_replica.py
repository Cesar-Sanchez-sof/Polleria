"""Exporta (SOLO LECTURA) el esquema y los datos de las tablas/columnas de la allowlist de contador_demo desde Neon,
para construir una réplica aislada y desechable del benchmark (VES y TS). Nunca escribe en Neon.

Solo se exportan las columnas permitidas por la allowlist (sin datos sensibles por construcción): son las únicas que
pueden usar las SQL Gold (validadas contra esa allowlist) y las predicciones (validador del pipeline).

    python exportar_replica.py --salida <dir>/replica_neon.json
"""
import argparse
import json
import sys
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

import psycopg

SERVICE_ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST = SERVICE_ROOT / "knowledge" / "allowlist.readonly_erp.json"


def dsn() -> str:
    for line in (SERVICE_ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("DATABASE_URL_READONLY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("Falta DATABASE_URL_READONLY")


def enc(v):
    if isinstance(v, Decimal):
        return {"$dec": str(v)}
    if isinstance(v, datetime):
        return {"$ts": v.isoformat()}
    if isinstance(v, date):
        return {"$date": v.isoformat()}
    if isinstance(v, time):
        return {"$time": v.isoformat()}
    return v


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    allow = json.loads(ALLOWLIST.read_text(encoding="utf-8"))["roles"]["contador_demo"]
    out = {"origen": "Neon (DATABASE_URL_READONLY, transacción READ ONLY)", "allowlist": str(ALLOWLIST.name),
           "tablas": {}, "enums": {}, "fks": []}
    with psycopg.connect(dsn(), connect_timeout=15) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
            out["exportado"] = conn.execute("SELECT now()::text").fetchone()[0]
            out["wal_lsn"] = conn.execute("SELECT pg_current_wal_lsn()::text").fetchone()[0]
            for t, cols in sorted(allow.items()):
                info = {r[0]: {"tipo": r[1], "udt": r[2], "nullable": r[3] == "YES", "orden": r[4]} for r in conn.execute(
                    """SELECT column_name, format_type(a.atttypid, a.atttypmod), t.typname, c.is_nullable, c.ordinal_position
                       FROM information_schema.columns c
                       JOIN pg_attribute a ON a.attrelid = ('public.' || quote_ident(c.table_name))::regclass
                                          AND a.attname = c.column_name
                       JOIN pg_type t ON t.oid = a.atttypid
                       WHERE c.table_schema = 'public' AND c.table_name = %s""", (t,)).fetchall()}
                missing = [c for c in cols if c not in info]
                if missing:
                    sys.exit(f"{t}: columnas de la allowlist ausentes en Neon: {missing}")
                cols = sorted(cols, key=lambda c: info[c]["orden"])
                pk = [r[0] for r in conn.execute(
                    """SELECT a.attname FROM pg_constraint k JOIN pg_attribute a
                       ON a.attrelid = k.conrelid AND a.attnum = ANY (k.conkey)
                       WHERE k.conrelid = ('public.' || quote_ident(%s))::regclass AND k.contype = 'p'""", (t,)).fetchall()]
                rows = conn.execute(f'SELECT {", ".join(chr(34) + c + chr(34) for c in cols)} FROM public."{t}"').fetchall()
                out["tablas"][t] = {"columnas": [{"nombre": c, **info[c]} for c in cols], "pk": pk,
                                    "filas": [[enc(v) for v in r] for r in rows]}
            for r in conn.execute(
                    """SELECT c1.relname, a1.attname, c2.relname, a2.attname
                       FROM pg_constraint k
                       JOIN pg_class c1 ON c1.oid = k.conrelid JOIN pg_class c2 ON c2.oid = k.confrelid
                       JOIN pg_namespace n ON n.oid = c1.relnamespace AND n.nspname = 'public'
                       JOIN pg_attribute a1 ON a1.attrelid = k.conrelid AND a1.attnum = k.conkey[1]
                       JOIN pg_attribute a2 ON a2.attrelid = k.confrelid AND a2.attnum = k.confkey[1]
                       WHERE k.contype = 'f' AND array_length(k.conkey, 1) = 1""").fetchall():
                if r[0] in allow and r[2] in allow and r[1] in allow[r[0]] and r[3] in allow[r[2]]:
                    out["fks"].append({"tabla": r[0], "columna": r[1], "ref_tabla": r[2], "ref_columna": r[3]})
            udts = {c["udt"] for t in out["tablas"].values() for c in t["columnas"]}
            for name, label in conn.execute(
                    """SELECT t.typname, e.enumlabel FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid
                       WHERE t.typname = ANY(%s) ORDER BY t.typname, e.enumsortorder""", (list(udts),)).fetchall():
                out["enums"].setdefault(name, []).append(label)
    a.salida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[REPLICA] {len(out['tablas'])} tablas, {sum(len(t['filas']) for t in out['tablas'].values())} filas, "
          f"{len(out['fks'])} FK, {len(out['enums'])} enums | exportado {out['exportado'][:19]} LSN {out['wal_lsn']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
