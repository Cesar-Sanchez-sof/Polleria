"""Construye 100 preguntas inéditas y su Gold en una instantánea de solo lectura.

Ejecutar una sola vez antes de cualquier inferencia. El sello incluye entradas, Gold,
metadatos y control de contaminación. No volver a ejecutar tras publicar el sello.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path

import psycopg
from psycopg import sql as pgsql

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 20261215
MONTHS = {8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre"}
CASES: list[dict] = []


def period(col: str, month: int) -> str:
    return f"{col} >= '2026-{month:02d}-01' AND {col} < '2026-{month + 1:02d}-01'"


def add(module: str, category: str, question: str, sql: str) -> None:
    CASES.append({"id": f"N100-{len(CASES) + 1:03d}", "modulo": module,
                  "categoria": category, "dificultad": "medio", "pregunta": question,
                  "historial": [], "sql_referencia": sql})


def build_cases() -> None:
    # Cada pregunta cambia la operación, el filtro o la dimensión; el mes por sí solo
    # no define un caso nuevo. Se evita mezclar pedidos abiertos o sin cobrar.
    for m in MONTHS:
        name = MONTHS[m]
        si, sp, so = period("si.issued_at", m), period("sp.paid_at", m), period("so.ordered_at", m)
        pi, pp, ip = period("pi.issued_at", m), period("pp.paid_at", m), period("ip.date", m)
        im, cs, je = period("im.moved_at", m), period("cs.opened_at", m), period("je.entry_date", m)
        n = m - 8
        sales = [
            ("facturacion", f"¿Qué base imponible suman los comprobantes emitidos en {name} de 2026?", f"SELECT COALESCE(SUM(si.subtotal),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("impuestos", f"¿Cuánto IGV figura en los comprobantes de venta de {name} de 2026?", f"SELECT COALESCE(SUM(si.igv),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("cobros", f"¿Cuál fue el importe promedio de cada cobro registrado en {name} de 2026?", f"SELECT ROUND(AVG(sp.amount),2) AS valor FROM sales_payment sp WHERE {sp}"),
            ("pedidos", f"En {name} de 2026, ¿cuántos pedidos cerrados tienen comprobante y están totalmente cobrados?", f"SELECT COUNT(DISTINCT so.id) AS valor FROM sales_order so JOIN sales_invoice si ON si.order_id=so.id WHERE so.status='Closed' AND {so} AND si.status='Issued' AND (SELECT COALESCE(SUM(sp.amount),0) FROM sales_payment sp WHERE sp.sales_invoice_id=si.id)>=si.total_amount"),
            ("comprobantes", f"Para {name} de 2026, indica el promedio del importe total por factura de venta emitida.", f"SELECT ROUND(AVG(si.total_amount),2) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.voucher_type='Factura' AND {si}"),
        ]
        purchases = [
            ("compras", f"¿Cuál fue la base imponible de las compras con comprobante activas de {name} de 2026?", f"SELECT COALESCE(SUM(pi.subtotal),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("impuestos", f"En {name} de 2026, ¿cuál fue el IGV promedio de los comprobantes de compra vigentes?", f"SELECT ROUND(AVG(pi.igv),2) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("pagos", f"Calcula el valor medio por transacción de pago a proveedor efectuada en {name} de 2026.", f"SELECT ROUND(AVG(pp.amount),2) AS valor FROM purchase_payment pp WHERE {pp}"),
            ("informales", f"¿Cuántas compras sin comprobante no anuladas hubo en {name} de 2026?", f"SELECT COUNT(*) AS valor FROM informal_purchase ip WHERE ip.annulled=FALSE AND {ip}"),
            ("proveedores", f"¿Con cuántos proveedores distintos se registraron compras activas en {name} de 2026?", f"SELECT COUNT(DISTINCT pi.supplier_id) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
        ]
        inventory = [
            ("entradas", f"Valora al costo unitario los ingresos de mercadería por compra anotados en {name} de 2026.", f"SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Purchase' AND {im}"),
            ("salidas", f"¿Qué valor al costo representan las salidas de almacén asociadas a ventas en {name} de 2026?", f"SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("movimientos", f"Indica el número de artículos con al menos una salida por venta en el almacén durante {name} de 2026.", f"SELECT COUNT(DISTINCT im.product_id) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("costos", f"¿Cuál fue el costo unitario promedio registrado en movimientos de {name} de 2026?", f"SELECT ROUND(AVG(im.unit_cost),2) AS valor FROM inventory_movement im WHERE {im}"),
            ("ajustes", f"¿Cuál es el valor al costo de los ajustes de existencias asentados en {name} de 2026?", f"SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Adjustment' AND {im}"),
        ]
        cash = [
            ("apertura", f"¿Con cuánto efectivo inicial abrieron las cajas durante {name} de 2026, en conjunto?", f"SELECT COALESCE(SUM(cs.initial_amount),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("efectivo", f"¿Cuánto registraron como ventas en efectivo las sesiones abiertas en {name} de 2026?", f"SELECT COALESCE(SUM(cs.sales_cash),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("otros_medios", f"¿Qué monto de ventas por otros medios consta en las cajas abiertas en {name} de 2026?", f"SELECT COALESCE(SUM(cs.sales_other),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("sesiones", f"¿Cuántas sesiones de caja abiertas en {name} de 2026 terminaron cerradas?", f"SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("diferencias", f"¿Cuál es la suma de diferencias de arqueo de las cajas abiertas en {name} de 2026?", f"SELECT COALESCE(SUM(cs.difference),0) AS valor FROM cash_session cs WHERE {cs}"),
        ]
        accounting = [
            ("asientos", f"¿Cuántos asientos contables activos se fecharon en {name} de 2026?", f"SELECT COUNT(*) AS valor FROM journal_entry je WHERE je.status=TRUE AND {je}"),
            ("debe", f"¿Cuánto sumó el debe en asientos activos de {name} de 2026?", f"SELECT COALESCE(SUM(jd.debit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("haber", f"¿Cuánto sumó el haber en asientos activos de {name} de 2026?", f"SELECT COALESCE(SUM(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("cuentas", f"¿Cuántas cuentas contables distintas aparecen en asientos activos de {name} de 2026?", f"SELECT COUNT(DISTINCT jd.account_id) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("ventas_contables", f"¿Qué importe se abonó a cuentas del elemento 7 en {name} de 2026?", f"SELECT COALESCE(SUM(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '7%' AND {je}"),
        ]
        # Cinco operaciones por módulo y cuatro meses dan 100 casos. El control
        # interno informa también de las formulaciones parecidas entre meses.
        for module, group in (("ventas", sales), ("compras", purchases), ("inventario", inventory),
                              ("caja", cash), ("contabilidad", accounting)):
            for cat, q, sql in group:
                add(module, cat, q, sql)


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", fold(s))) - {"de", "la", "el", "en", "los", "las", "y", "que", "del", "por", "se", "a", "con", "su"}


def scalar(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def fingerprint_readable_tables(conn) -> dict[str, dict[str, str | int]]:
    """Hashes every public table available to the read-only evaluation role without exporting its rows."""
    tables = conn.execute(
        "SELECT c.relname FROM pg_catalog.pg_class c "
        "JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace "
        "WHERE n.nspname='public' AND c.relkind IN ('r','p') "
        "AND has_table_privilege(current_user, c.oid, 'SELECT') ORDER BY c.relname"
    ).fetchall()
    out = {}
    for index, (table,) in enumerate(tables):
        columns = conn.execute(
            "SELECT column_name, data_type, udt_name, is_nullable "
            "FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",
            (table,),
        ).fetchall()
        digest = hashlib.sha256()
        digest.update(json.dumps(columns, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        count = 0
        with conn.cursor(name=f"n100_fingerprint_{index}") as cur:
            cur.execute(pgsql.SQL("SELECT row_to_json(t)::text FROM public.{} AS t ORDER BY 1").format(pgsql.Identifier(table)))
            for (row,) in cur:
                digest.update(b"\n")
                digest.update(row.encode("utf-8"))
                count += 1
        out[table] = {"filas": count, "sha256": digest.hexdigest()}
    return out


def prior_questions() -> list[tuple[str, str]]:
    out = []
    raw = subprocess.run(["git", "show", "245c50ad:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                         capture_output=True, check=True).stdout
    out.extend((c["id"], c["pregunta"]) for c in json.loads(raw)["casos"])
    for name in ("modelo_r_especializado", "modelo_r_rag_v2", "modelo_r_sin_entrenamiento"):
        path = ROOT / "eval" / name / "conjunto_completo.json"
        out.extend((c["id"], c["pregunta"]) for c in json.loads(path.read_text(encoding="utf-8"))["casos"])
    for name in ("modelo_r_integral", "modelo_r_compuestas", "modelo_r_compuestas_v2", "modelo_r_semantica"):
        for part in ("desarrollo", "reservado"):
            path = ROOT / "eval" / name / f"entrada_{part}.json"
            if path.exists():
                out.extend((c["id"], c["pregunta"]) for c in json.loads(path.read_text(encoding="utf-8"))["casos"])
    return out


def main() -> None:
    build_cases()
    assert len(CASES) == 100 and len({c["pregunta"] for c in CASES}) == 100
    prior = prior_questions()
    contamination = []
    for c in CASES:
        best_id, best_q = max(prior, key=lambda p: SequenceMatcher(None, fold(c["pregunta"]), fold(p[1])).ratio())
        sim = SequenceMatcher(None, fold(c["pregunta"]), fold(best_q)).ratio()
        jac = max(len(words(c["pregunta"]) & words(q)) / max(1, len(words(c["pregunta"]) | words(q))) for _, q in prior)
        contamination.append({"id": c["id"], "similitud": round(sim, 3), "jaccard": round(jac, 3), "mas_parecida": best_id})
    bad = [x for x in contamination if x["similitud"] > .85 or x["jaccard"] > .7]
    if bad:
        raise ValueError(f"{len(bad)} casos exceden umbral de contaminación: {bad}")
    env = ROOT / "ai-service" / ".env"
    dsn = next(line.split("=", 1)[1].strip().strip('"').strip("'") for line in env.read_text(encoding="utf-8").splitlines()
               if line.startswith("DATABASE_URL_READONLY="))
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.execute("BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        snapshot = conn.execute("SELECT now()::text, current_database(), txid_current_snapshot()::text").fetchone()
        counts = {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in
                  ("sales_order", "sales_invoice", "sales_payment", "purchase_invoice", "purchase_payment",
                   "informal_purchase", "inventory_movement", "cash_session", "journal_entry", "journal_entry_detail")}
        fingerprints = fingerprint_readable_tables(conn)
        for c in CASES:
            cur = conn.execute(c["sql_referencia"])
            c["columnas"] = [d.name for d in cur.description]
            c["filas"] = [[scalar(v) for v in row] for row in cur.fetchall()]
            if not c["filas"] or c["filas"][0][0] is None:
                raise ValueError(f"Gold sin dato: {c['id']}")
    inputs = {"descripcion": "100 consultas nuevas; sin SQL ni resultados de referencia", "semilla": SEED,
              "casos": [{k: c[k] for k in ("id", "modulo", "dificultad", "pregunta", "historial")} for c in CASES]}
    meta = {"total": len(CASES), "semilla": SEED, "modulos": dict(Counter(c["modulo"] for c in CASES)),
            "fuente_gold": "DATABASE_URL_READONLY; transacción REPEATABLE READ READ ONLY",
            "instantanea": {"fecha_utc_bd": snapshot[0], "base": snapshot[1], "txid_snapshot": snapshot[2],
                            "filas_por_tabla": counts, "tablas_accesibles_sha256": fingerprints},
            "control": {"anteriores": len(prior), "sim_max": .85, "jaccard_max": .7, "excluidos": 0},
            "nota": "Sellado antes de ejecutar Modelo R, XiYanSQL base o agentes. No reejecutar el constructor."}
    files = {"entrada.json": inputs, "referencias.json": {"casos": CASES},
             "control_contaminacion.json": contamination, "meta.json": meta}
    for name, data in files.items():
        (HERE / name).write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    sealed = [*files, "construir_conjunto.py"]
    (HERE / "SELLO.sha256").write_bytes("".join(f"{hashlib.sha256((HERE / n).read_bytes()).hexdigest()}  {n}\n" for n in sealed).encode("utf-8"))
    print(json.dumps({"total": len(CASES), "modulos": meta["modulos"], "instantanea": snapshot[0]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
