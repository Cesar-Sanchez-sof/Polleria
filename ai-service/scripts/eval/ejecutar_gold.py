"""Fase 2: ejecuta los sql_gold del benchmark (commit fijado) en Neon con la conexión de SOLO LECTURA.

Se niega a ejecutarse hasta que la corrida de Modelo R esté completa (el Gold nunca puede influir en ella).
Serializa los valores igual que ejecutar_modelo_r_60.py (Decimal → str, fecha → ISO) para comparar en igualdad.

    python ejecutar_gold.py --ref 32e286f --resultados <dir>/resultados_350.jsonl --salida <dir>/gold_350.json
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import psycopg

SERVICE_ROOT = Path(__file__).resolve().parents[2]
PATH = "eval/sql/benchmark_cases_350.json"
MAX_ROWS = 1000


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray, memoryview)):
        return bytes(v).hex()
    return v


def readonly_dsn() -> str:
    for line in (SERVICE_ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("DATABASE_URL_READONLY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("Falta DATABASE_URL_READONLY en ai-service/.env")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--resultados", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    commit = subprocess.run(["git", "rev-parse", a.ref], capture_output=True, text=True, check=True).stdout.strip()
    raw = subprocess.run(["git", "show", f"{commit}:{PATH}"], capture_output=True, check=True).stdout
    casos = json.loads(raw)["casos"]
    hechos = {json.loads(l)["id"] for l in a.resultados.read_text(encoding="utf-8").splitlines() if l.strip()}
    if hechos != {c["id"] for c in casos}:
        sys.exit(f"La corrida de Modelo R no está completa ({len(hechos)}/{len(casos)}): el Gold no se ejecuta todavía.")
    lf = raw.replace(b"\r\n", b"\n")
    out = {"commit": commit, "benchmark": PATH, "sha256_crlf": hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest(),
           "ejecutado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "casos": []}
    with psycopg.connect(readonly_dsn(), connect_timeout=15) as conn:
        info = conn.execute("SELECT current_database(), current_user, pg_current_wal_lsn()::text").fetchone()
        out.update(bd=info[0], usuario=info[1], wal_lsn_inicio=info[2])
        for c in casos:
            sql = c["sql_gold"]
            rec = {"id": c["id"], "sql_gold": sql, "error": None}
            t0 = time.perf_counter()
            try:
                if not sql.lstrip().upper().startswith(("SELECT", "WITH")):
                    raise ValueError("no es una consulta de lectura")
                with conn.transaction():
                    conn.execute("SET TRANSACTION READ ONLY")
                    conn.execute("SET LOCAL statement_timeout = '15s'")
                    if conn.execute("SHOW transaction_read_only").fetchone()[0] != "on":
                        sys.exit("ABORTO: la transacción no es de solo lectura")
                    cur = conn.execute(sql)
                    rec["columnas"] = [d.name for d in cur.description or ()]
                    rows = cur.fetchmany(MAX_ROWS + 1)
                rec["truncado"] = len(rows) > MAX_ROWS
                rec["filas"] = [[jsonable(v) for v in r] for r in rows[:MAX_ROWS]]
            except Exception as exc:  # se registra y se continúa (sin mensaje del controlador)
                rec["error"] = type(exc).__name__
            rec["segundos"] = round(time.perf_counter() - t0, 4)
            out["casos"].append(rec)
        out["wal_lsn_fin"] = conn.execute("SELECT pg_current_wal_lsn()::text").fetchone()[0]
    a.salida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    errores = [r["id"] for r in out["casos"] if r["error"]]
    print(f"[GOLD] {len(out['casos'])} consultas | errores {len(errores)} {errores[:10]} | "
          f"usuario {out['usuario']} | LSN {out['wal_lsn_inicio']} → {out['wal_lsn_fin']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
