"""SOLO EVALUACIÓN (WSL). Base congelada para las 100 preguntas nuevas (eval/modelo_r_100_nuevas/).

Las referencias selladas se calcularon en Neon (16-12-2026 02:54 UTC) sin guardar una copia física de la base. Para que
todas las corridas usen exactamente los mismos datos se congela una réplica local y se comprueba que el SQL Gold sellado
devuelve en ella los MISMOS resultados que referencias.json (sin recalcular ni modificar las referencias):

1. datos/replica_neon.json: exportación de solo lectura de Neon (scripts/eval/exportar_replica.py, columnas de la
   allowlist); local, no se versiona.
2. Instancia PostgreSQL dedicada (binarios de pgserver): ~/erp_eval_pg/nuevas100_pgdata, solo 127.0.0.1:5456.
3. Base ``erp_100`` y rol ``xiyansql_readonly`` (LOGIN, solo CONNECT/USAGE/SELECT, default_transaction_read_only = on).
4. ``validar``: ejecuta las 100 SQL de referencias.json con ese rol y compara filas con las selladas → validacion_gold.json
   y gold_100.json (formato de ejecutar_gold.py con las filas SELLADAS, para el comparador EX).

    ~/erp_eval_pg/venv/bin/python preparar_replica_100.py iniciar|cargar|validar|detener
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import time

import psycopg

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "ai-service" / "scripts" / "eval"))
import replica_pg  # noqa: E402

CONJUNTO = ROOT / "eval" / "modelo_r_100_nuevas"
REPLICA = HERE / "datos" / "replica_neon.json"
BIN = pathlib.Path.home() / "erp_eval_pg/venv/lib/python3.12/site-packages/pgserver/pginstall/bin"
DATA = pathlib.Path.home() / "erp_eval_pg" / "nuevas100_pgdata"
PORT = 5456
ADMIN = f"postgresql://{pathlib.Path.home().name}@127.0.0.1:{PORT}/postgres"
RO = f"postgresql://xiyansql_readonly@127.0.0.1:{PORT}/erp_100"


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verificar_sello() -> None:
    for linea in (CONJUNTO / "SELLO.sha256").read_text(encoding="utf-8").splitlines():
        h, nombre = linea.split("  ", 1)
        if sha(CONJUNTO / nombre) != h:
            raise SystemExit(f"Sello inválido: {nombre}")


def iniciar() -> None:
    if not (DATA / "PG_VERSION").exists():
        subprocess.run([str(BIN / "initdb"), "-D", str(DATA), "-A", "trust", "-E", "UTF8", "--no-instructions"], check=True,
                       capture_output=True)
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-w", "-t", "60", "-l", str(DATA / "log"), "-o",
                    f"-c listen_addresses=127.0.0.1 -p {PORT} -k {DATA}", "start"], check=True)
    print(f"[100] PostgreSQL dedicado en 127.0.0.1:{PORT}")


def detener() -> None:
    subprocess.run([str(BIN / "pg_ctl"), "-D", str(DATA), "-m", "fast", "stop"], check=True)


def cargar() -> None:
    replica_pg.server_uri = lambda: ADMIN  # misma create_db, otra instancia
    schema = json.loads(REPLICA.read_text(encoding="utf-8"))
    replica_pg.create_db("erp_100", schema, {t: s["filas"] for t, s in schema["tablas"].items()})
    with psycopg.connect(ADMIN, autocommit=True) as c:
        if not c.execute("SELECT 1 FROM pg_roles WHERE rolname = 'xiyansql_readonly'").fetchone():
            c.execute("CREATE ROLE xiyansql_readonly LOGIN")
        c.execute("ALTER ROLE xiyansql_readonly SET default_transaction_read_only = on")
        c.execute("REVOKE ALL ON DATABASE erp_100 FROM PUBLIC")
        c.execute("GRANT CONNECT ON DATABASE erp_100 TO xiyansql_readonly")
    with psycopg.connect(ADMIN.rsplit("/", 1)[0] + "/erp_100", autocommit=True) as c:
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
    print(f"[100] erp_100 cargada desde la réplica {sha(REPLICA)[:12]}… | transaction_read_only={ro} | escritura {escritura}")
    if ro != "on" or escritura != "rechazada":
        raise SystemExit("la réplica no es de solo lectura")


def validar() -> None:
    verificar_sello()
    refs = json.loads((CONJUNTO / "referencias.json").read_text(encoding="utf-8"))["casos"]
    out, res = [], []
    with psycopg.connect(RO, autocommit=False) as c:
        for r in refs:
            try:
                t0 = time.perf_counter()
                cols, filas = replica_pg.run_ro(c, r["sql_referencia"])
                seg = round(time.perf_counter() - t0, 4)
                err = None
            except Exception as exc:  # noqa: BLE001 - se registra
                c.rollback()
                cols, filas, seg, err = [], [], None, type(exc).__name__
            igual = err is None and cols == r["columnas"] and replica_pg.multiset(filas) == replica_pg.multiset(r["filas"])
            res.append({"id": r["id"], "igual_a_sellado": igual, "mismo_orden": igual and filas == r["filas"], "error": err})
            # El comparador usa las filas SELLADAS (no las recalculadas); el tiempo sirve para VES.
            out.append({"id": r["id"], "sql_gold": r["sql_referencia"], "error": None, "columnas": r["columnas"],
                        "truncado": False, "filas": r["filas"], "segundos": seg if seg is not None else 0.0})
    distintos = [x["id"] for x in res if not x["igual_a_sellado"]]
    meta = json.loads((CONJUNTO / "meta.json").read_text(encoding="utf-8"))
    replica = json.loads(REPLICA.read_text(encoding="utf-8"))
    conteos = {t: (n, len(replica["tablas"][t]["filas"])) for t, n in meta["instantanea"]["filas_por_tabla"].items()}
    doc = {"replica_sha256": sha(REPLICA), "replica_exportada": replica["exportado"], "replica_wal_lsn": replica["wal_lsn"],
           "instantanea_sellada": meta["instantanea"]["fecha_utc_bd"],
           "filas_por_tabla_sellado_vs_replica": conteos, "conteos_iguales": all(a == b for a, b in conteos.values()),
           "casos": len(res), "identicos": len(res) - len(distintos), "distintos": distintos, "detalle": res}
    (HERE / "datos" / "validacion_gold.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    gold = {"conjunto": "eval/modelo_r_100_nuevas/referencias.json", "sha256_referencias": sha(CONJUNTO / "referencias.json"),
            "ejecutado": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "bd": f"erp_100 (réplica {sha(REPLICA)[:12]}…)", "casos": out}
    (HERE / "datos" / "gold_100.json").write_text(json.dumps(gold, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[100] Gold sellado en erp_100: idéntico en {doc['identicos']}/{len(res)} | distintos {distintos[:10]} | "
          f"conteos iguales {doc['conteos_iguales']}")
    if distintos or not doc["conteos_iguales"]:
        raise SystemExit(3)


if __name__ == "__main__":
    {"iniciar": iniciar, "cargar": cargar, "validar": validar, "detener": detener}[sys.argv[1]]()
