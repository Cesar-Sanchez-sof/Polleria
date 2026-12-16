"""Verifica que las referencias selladas aún coincidan con la base de evaluación.

Ejecutar antes de cada una de las tres corridas. Solo hace consultas de lectura;
se niega a continuar si cambió el endpoint, los recuentos o alguna fila Gold.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg import sql as pgsql

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read_dsn(path: Path) -> str:
    if os.environ.get("DATABASE_URL_READONLY", "").strip():
        return os.environ["DATABASE_URL_READONLY"].strip()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("DATABASE_URL_READONLY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise ValueError(f"Falta DATABASE_URL_READONLY en {path}")


def endpoint(dsn: str) -> tuple[str | None, str]:
    parsed = urlsplit(dsn)
    return parsed.hostname, (parsed.path or "").lstrip("/")


def json_value(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def fingerprint_readable_tables(conn) -> dict[str, dict[str, str | int]]:
    tables = conn.execute(
        "SELECT c.relname FROM pg_catalog.pg_class c "
        "JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace "
        "WHERE n.nspname='public' AND c.relkind IN ('r','p') ORDER BY c.relname"
    ).fetchall()
    out = {}
    for index, (table,) in enumerate(tables):
        conn.execute("SAVEPOINT n100_table_verify")
        try:
            columns = conn.execute(
                "SELECT column_name, data_type, udt_name, is_nullable "
                "FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",
                (table,),
            ).fetchall()
            digest = hashlib.sha256()
            digest.update(json.dumps(columns, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            count = 0
            with conn.cursor(name=f"n100_verify_{index}") as cur:
                cur.execute(pgsql.SQL("SELECT row_to_json(t)::text FROM public.{} AS t ORDER BY 1").format(pgsql.Identifier(table)))
                for (row,) in cur:
                    digest.update(b"\n")
                    digest.update(row.encode("utf-8"))
                    count += 1
        except psycopg.errors.InsufficientPrivilege:
            conn.execute("ROLLBACK TO SAVEPOINT n100_table_verify")
            conn.execute("RELEASE SAVEPOINT n100_table_verify")
            continue
        else:
            conn.execute("RELEASE SAVEPOINT n100_table_verify")
            out[table] = {"filas": count, "sha256": digest.hexdigest()}
    return out


def verify_seal() -> None:
    for line in (HERE / "SELLO.sha256").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Sello inválido: {name}")


def snapshot(dsn: str, refs: list[dict], expected_meta: dict) -> list[str]:
    differences: list[str] = []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.execute("BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        if conn.execute("SHOW transaction_read_only").fetchone()[0] != "on":
            raise ValueError("La conexión no quedó en solo lectura")
        database = conn.execute("SELECT current_database()").fetchone()[0]
        if database != expected_meta["instantanea"]["base"]:
            raise ValueError("La base actual no coincide con la base registrada en el sello")
        for table, expected in expected_meta["instantanea"]["filas_por_tabla"].items():
            actual = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            if actual != expected:
                differences.append(f"recuento:{table}")
        current_fingerprints = fingerprint_readable_tables(conn)
        if current_fingerprints != expected_meta["instantanea"]["tablas_accesibles_sha256"]:
            differences.append("contenido_tablas_publicas")
        for case in refs:
            cur = conn.execute(case["sql_referencia"])
            columns = [item.name for item in cur.description or ()]
            rows = [[json_value(value) for value in row] for row in cur.fetchall()]
            if columns != case["columnas"] or rows != case["filas"]:
                differences.append(case["id"])
    return differences


def main() -> int:
    try:
        verify_seal()
        meta = json.loads((HERE / "meta.json").read_text(encoding="utf-8"))
        refs = json.loads((HERE / "referencias.json").read_text(encoding="utf-8"))["casos"]
        ai_dsn = read_dsn(ROOT / "ai-service" / ".env")
        agents_dsn = read_dsn(ROOT / "agents-service" / ".env")
        if endpoint(ai_dsn) != endpoint(agents_dsn):
            raise ValueError("Modelo R y agentes no apuntan al mismo servidor/base")
        changed = snapshot(ai_dsn, refs, meta)
        if changed:
            print(f"BASE DISTINTA: {len(changed)} diferencias; primeros IDs/tablas: {', '.join(changed[:12])}")
            return 2
        print(f"BASE OK: sello válido, {len(refs)} Gold coinciden y ambos evaluadores usan el mismo endpoint.")
        return 0
    except (OSError, ValueError, KeyError, psycopg.Error) as exc:
        print(f"No se pudo verificar la base: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
