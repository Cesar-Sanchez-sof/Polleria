"""Control de datos cambiantes (solo lectura): por cada caso, ejecuta en UNA misma transacción READ ONLY
REPEATABLE READ (misma instantánea) el SQL que realmente ejecutó el pipeline y el sql_gold, y los compara con el
mismo compare() de EX. No regenera SQL, no reemplaza el primer intento y no modifica el EX principal: solo señala
los casos cuyo veredicto depende del momento en que se leyeron los datos.

    python recomprobar_instantanea.py --dir <dir>   (lee comparacion_350.json y gold_350.json; escribe control_instantanea.json)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_modelo_r_60 import canon, compare, gold_dicts  # noqa: E402  (criterio EX idéntico)
from ejecutar_gold import readonly_dsn  # noqa: E402

MAX_ROWS = 1000


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray, memoryview)):
        return bytes(v).hex()
    return v


def multiset(rows):
    return Counter(tuple(canon(x) for x in r) for r in rows)


def run(conn, sql):
    cur = conn.execute(sql)
    return [d.name for d in cur.description or ()], [[jsonable(v) for v in r] for r in cur.fetchmany(MAX_ROWS)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    d = ap.parse_args().dir
    comp = json.loads((d / "comparacion_350.json").read_text(encoding="utf-8"))
    gold = {g["id"]: g for g in json.loads((d / "gold_350.json").read_text(encoding="utf-8"))["casos"]}
    out = {"ejecutado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "metodo": "pred (SQL ejecutado por el pipeline) y Gold en la misma transacción READ ONLY REPEATABLE READ",
           "casos": []}
    with psycopg.connect(readonly_dsn(), connect_timeout=15, autocommit=True) as conn:
        out["usuario"] = conn.execute("SELECT current_user").fetchone()[0]
        for c in comp["casos"]:
            mr = c.get("modelo_r")
            g = gold.get(c["id"])
            rec = {"id": c["id"], "estado_principal": c["estado_comparacion"]}
            if not mr or not g or g.get("error"):
                rec["estado_instantanea"] = None
                rec["nota"] = "sin SQL ejecutado por el pipeline o sin Gold válido"
                out["casos"].append(rec)
                continue
            try:
                with conn.transaction():
                    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                    conn.execute("SET LOCAL statement_timeout = '15s'")
                    if conn.execute("SHOW transaction_read_only").fetchone()[0] != "on":
                        sys.exit("ABORTO: la transacción no es de solo lectura")
                    pc, pr = run(conn, mr["sql_ejecutado"])
                    gc, gr = run(conn, g["sql_gold"])
                status, notes, _ = compare(gold_dicts(gc, gr), pc, pr, g["sql_gold"])
                rec.update(estado_instantanea=status, notas=notes,
                           pred_igual_a_corrida=multiset(pr) == multiset(mr["filas"]),
                           gold_igual_a_gold_350=multiset(gr) == multiset(g.get("filas") or []))
            except Exception as exc:  # se registra sin mensaje del controlador
                rec["estado_instantanea"] = "ERROR_CONTROL"
                rec["nota"] = type(exc).__name__
            rec["cambia_veredicto"] = rec["estado_instantanea"] not in (None, "ERROR_CONTROL") and (
                (rec["estado_instantanea"] == "CORRECTO") != (rec["estado_principal"] == "CORRECTO"))
            out["casos"].append(rec)
    cs = out["casos"]
    out["resumen"] = {
        "recomprobados": sum(1 for r in cs if r["estado_instantanea"] not in (None, "ERROR_CONTROL")),
        "errores_control": [r["id"] for r in cs if r["estado_instantanea"] == "ERROR_CONTROL"],
        "pred_distinta_a_corrida": [r["id"] for r in cs if r.get("pred_igual_a_corrida") is False],
        "gold_distinto_a_gold_350": [r["id"] for r in cs if r.get("gold_igual_a_gold_350") is False],
        "cambian_veredicto": [r["id"] for r in cs if r.get("cambia_veredicto")],
        "correctos_en_instantanea": sum(1 for r in cs if r["estado_instantanea"] == "CORRECTO"),
    }
    (d / "control_instantanea.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["resumen"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
