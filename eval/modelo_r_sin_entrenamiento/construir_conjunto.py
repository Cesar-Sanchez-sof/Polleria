"""Conjunto de evaluación de la optimización sin entrenamiento (2026-11-26), independiente del benchmark de 350 y de los
conjuntos anteriores (especializado y RAG v2, cuyos reservados no se reutilizan).

Tipos de caso:
- ``familia``: preguntas que el intérprete suele resolver con una familia entrenada (facturación, cobros, compras,
  pagos, platos, pedidos, debe/haber), formuladas con otra proyección (total, solo nombres, otra agrupación, foco).
- ``libre``: consultas de la ruta ampliada (JOIN, conteos, rankings, filtros de estado).
- ``compuesta``: dos métricas, dos períodos, diferencia, variación, participación (se evalúan las cifras ``claves``).
- ``conversacional``: pregunta de seguimiento con ``historial`` (turno anterior del usuario).

Referencias: SQL propio de solo lectura con las reglas del ERP (filas completas). Las preguntas se redactaron a partir
del esquema y las reglas, sin leer preguntas ni SQL del benchmark; el control de contaminación se aplica después
(SequenceMatcher > 0,85 o Jaccard > 0,7 frente a las 350 del benchmark y los dos conjuntos anteriores → excluida).
Partición estratificada por tipo con semilla: desarrollo / reservado (sellado con SHA-256).

Uso (desde ai-service):  .venv/Scripts/python.exe ../eval/modelo_r_sin_entrenamiento/construir_conjunto.py
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SERVICE = ROOT / "ai-service"
SEED = 20261127
SIM_MAX, JACCARD_MAX = 0.85, 0.7
NOV, OCT, SEP = ("2026-11-01", "2026-12-01"), ("2026-10-01", "2026-11-01"), ("2026-09-01", "2026-10-01")
Y26 = ("2026-01-01", "2027-01-01")


def per(col: str, p: tuple[str, str]) -> str:
    return f"{col} >= '{p[0]}' AND {col} < '{p[1]}'"


SI = lambda p: f"SELECT COALESCE(SUM(total_amount), 0) FROM sales_invoice WHERE {per('issued_at', p)}"  # noqa: E731
PI = lambda p: f"SELECT COALESCE(SUM(total_amount), 0) FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', p)}"  # noqa: E731
SP = lambda p: f"SELECT COALESCE(SUM(amount), 0) FROM sales_payment WHERE {per('paid_at', p)}"  # noqa: E731
PP = lambda p: f"SELECT COALESCE(SUM(amount), 0) FROM purchase_payment WHERE {per('paid_at', p)}"  # noqa: E731

# (tipo, modulo, pregunta, sql_referencia, claves (columnas cuyas cifras deben aparecer), historial)
CASOS: list[tuple[str, str, str, str, list[str], list[str]]] = [
    # ------------------------------------------------------------------ familia: proyección distinta a la entrenada
    ("familia", "ventas", "¿Cuánto facturamos en total durante noviembre de 2026, sumando boletas y facturas?",
     f"SELECT ({SI(NOV)}) AS facturado", ["facturado"], []),
    ("familia", "ventas", "Dame solo el monto total facturado en octubre de 2026.",
     f"SELECT ({SI(OCT)}) AS facturado", ["facturado"], []),
    ("familia", "ventas", "¿Cuánto se facturó con boletas en noviembre de 2026?",
     f"SELECT COALESCE(SUM(total_amount), 0) AS boletas FROM sales_invoice WHERE voucher_type = 'Boleta' AND {per('issued_at', NOV)}", ["boletas"], []),
    ("familia", "ventas", "¿Cuál fue el total cobrado a clientes en octubre de 2026?",
     f"SELECT ({SP(OCT)}) AS cobrado", ["cobrado"], []),
    ("familia", "ventas", "Muéstrame los medios de pago y lo cobrado con cada uno en noviembre de 2026.",
     f"SELECT pt.name, SUM(sp.amount) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', NOV)} GROUP BY pt.name", ["cobrado"], []),
    ("familia", "ventas", "¿Cuántos cobros se hicieron con cada medio de pago en octubre de 2026? Dame el medio y la cantidad.",
     f"SELECT pt.name, COUNT(*) AS cobros FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', OCT)} GROUP BY pt.name", ["cobros"], []),
    ("familia", "ventas", "¿Cuánto entró en efectivo en noviembre de 2026?",
     f"SELECT COALESCE(SUM(sp.amount), 0) AS efectivo FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Efectivo' AND {per('sp.paid_at', NOV)}", ["efectivo"], []),
    ("familia", "compras", "¿Cuál fue el gasto total en compras con comprobante durante noviembre de 2026?",
     f"SELECT ({PI(NOV)}) AS compras", ["compras"], []),
    ("familia", "compras", "Lista los proveedores y el monto que les compramos en noviembre de 2026.",
     f"SELECT s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', NOV)} GROUP BY s.business_name", ["comprado"], []),
    ("familia", "compras", "¿A qué proveedores les compramos en octubre de 2026 y por cuánto?",
     f"SELECT s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', OCT)} GROUP BY s.business_name", ["comprado"], []),
    ("familia", "compras", "¿Cuántos comprobantes de compra activos registramos en noviembre de 2026?",
     f"SELECT COUNT(*) AS comprobantes FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', NOV)}", ["comprobantes"], []),
    ("familia", "compras", "¿Cuánto les pagamos a los proveedores en octubre de 2026?",
     f"SELECT ({PP(OCT)}) AS pagado", ["pagado"], []),
    ("familia", "pedidos", "¿Cuál fue el plato con más unidades vendidas en noviembre de 2026? Solo el nombre y las unidades.",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name ORDER BY unidades DESC LIMIT 1", ["unidades"], []),
    ("familia", "pedidos", "¿Qué platos generaron más dinero en noviembre de 2026? Dame los tres primeros con su importe.",
     f"SELECT p.name, SUM(oi.subtotal) AS importe FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name ORDER BY importe DESC LIMIT 3", ["importe"], []),
    ("familia", "pedidos", "¿Cuántos pedidos hubo en total en octubre de 2026, sin importar el tipo?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE {per('ordered_at', OCT)}", ["pedidos"], []),
    ("familia", "pedidos", "¿Cuántos pedidos para llevar se tomaron en octubre de 2026?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Llevar' AND {per('ordered_at', OCT)}", ["pedidos"], []),
    ("familia", "contabilidad", "¿Cuánto sumó el debe de todos los asientos registrados en noviembre de 2026?",
     f"SELECT COALESCE(SUM(d.debit), 0) AS debe FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', NOV)}", ["debe"], []),
    ("familia", "contabilidad", "Dame el debe y el haber agrupados por tipo de cuenta en octubre de 2026.",
     f"SELECT a.type, SUM(d.debit) AS debe, SUM(d.credit) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)} GROUP BY a.type", ["debe", "haber"], []),
    ("familia", "contabilidad", "Muestra el código y el nombre de cada cuenta con su debe y su haber en octubre de 2026.",
     f"SELECT a.code, a.name, SUM(d.debit) AS debe, SUM(d.credit) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)} GROUP BY a.code, a.name", ["debe"], []),
    ("familia", "ventas", "¿Cuántos comprobantes de venta de cada tipo se emitieron en noviembre de 2026? Tipo y cantidad.",
     f"SELECT voucher_type, COUNT(*) AS comprobantes FROM sales_invoice WHERE {per('issued_at', NOV)} GROUP BY voucher_type", ["comprobantes"], []),
    ("familia", "ventas", "¿Cuánto vendimos por día durante la primera semana de noviembre de 2026? Día y monto cobrado.",
     "SELECT DATE_TRUNC('day', paid_at) AS dia, SUM(amount) AS cobrado FROM sales_payment WHERE paid_at >= '2026-11-01' AND paid_at < '2026-11-08' GROUP BY 1", ["cobrado"], []),
    ("familia", "pedidos", "¿Cuántas unidades se vendieron de cada plato en octubre de 2026? Nombre y unidades.",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', OCT)} GROUP BY p.name", ["unidades"], []),
    # ------------------------------------------------------------------ libre
    ("libre", "inventario", "¿Qué productos tienen stock actual cero? Solo el nombre.",
     "SELECT name FROM product WHERE current_stock = 0", [], []),
    ("libre", "inventario", "¿Cuál es el costo promedio registrado de cada insumo activo? Nombre y costo promedio.",
     "SELECT name, average_cost FROM product WHERE type = 'RawMaterial' AND active = TRUE", [], []),
    ("libre", "inventario", "¿Cuántas unidades entraron al inventario por compras en octubre de 2026?",
     f"SELECT COALESCE(SUM(quantity), 0) AS unidades FROM inventory_movement WHERE movement_type = 'Purchase' AND {per('moved_at', OCT)}", ["unidades"], []),
    ("libre", "compras", "¿Qué órdenes de compra siguen pendientes de recibir? Número de orden y total.",
     "SELECT order_number, total FROM purchase_order WHERE status = 'Pending'", [], []),
    ("libre", "compras", "¿Cuántas órdenes de compra recibió completas cada proveedor en noviembre de 2026? Proveedor y cantidad.",
     f"SELECT s.business_name, COUNT(*) AS ordenes FROM purchase_order po JOIN supplier s ON s.id = po.supplier_id WHERE po.status = 'FullyReceived' AND {per('po.issued_at', NOV)} GROUP BY s.business_name", [], []),
    ("libre", "caja", "¿Cuál fue la mayor diferencia negativa de caja en noviembre de 2026? Indica la diferencia.",
     f"SELECT MIN(difference) AS diferencia FROM cash_session WHERE status = 'CLOSED' AND difference < 0 AND {per('opened_at', NOV)}", ["diferencia"], []),
    ("libre", "caja", "¿Cuántas sesiones de caja siguen abiertas?",
     "SELECT COUNT(*) AS abiertas FROM cash_session WHERE status = 'OPEN'", ["abiertas"], []),
    ("libre", "caja", "¿Cuánto se vendió con medios distintos al efectivo según las sesiones de caja de octubre de 2026?",
     f"SELECT COALESCE(SUM(sales_other), 0) AS otros FROM cash_session WHERE {per('opened_at', OCT)}", ["otros"], []),
    ("libre", "pedidos", "¿Cuántos ítems de pedido ya fueron servidos o entregados?",
     "SELECT COUNT(*) AS items FROM order_item WHERE dish_status IN ('Served', 'Delivered')", ["items"], []),
    ("libre", "pedidos", "¿Cuántas mesas distintas se usaron en noviembre de 2026?",
     f"SELECT COUNT(DISTINCT ot.table_id) AS mesas FROM order_table ot JOIN sales_order so ON so.id = ot.order_id WHERE {per('so.ordered_at', NOV)}", ["mesas"], []),
    ("libre", "ventas", "¿Cuál es el ticket promedio de los comprobantes de venta de octubre de 2026?",
     f"SELECT AVG(total_amount) AS promedio FROM sales_invoice WHERE {per('issued_at', OCT)}", ["promedio"], []),
    ("libre", "contabilidad", "¿Cuántas cuentas contables de tipo Activo están activas?",
     "SELECT COUNT(*) AS cuentas FROM accounting_account WHERE type = 'Activo' AND active = TRUE", ["cuentas"], []),
    ("libre", "contabilidad", "¿Cuántos asientos registrados hubo en octubre de 2026?",
     f"SELECT COUNT(*) AS asientos FROM journal_entry WHERE status = TRUE AND {per('entry_date', OCT)}", ["asientos"], []),
    ("libre", "inventario", "¿Cuál es el valor en inventario de cada insumo activo al costo promedio? Nombre y valor.",
     "SELECT name, current_stock * average_cost AS valor FROM product WHERE type = 'RawMaterial' AND active = TRUE", [], []),
    ("libre", "compras", "¿Cuántos gastos sin comprobante se registraron en 2026 y por cuánto en total? Cantidad y monto.",
     f"SELECT COUNT(*) AS gastos, COALESCE(SUM(amount_paid), 0) AS monto FROM informal_purchase WHERE annulled = FALSE AND {per('date', Y26)}", ["gastos", "monto"], []),
    # ------------------------------------------------------------------ compuestas y cálculos
    ("compuesta", "ventas", "¿Cuánto se facturó en octubre y en noviembre de 2026, y cuánto creció?",
     f"SELECT o, n, n - o AS diferencia FROM ({SI(OCT)}) AS a(o), ({SI(NOV)}) AS b(n)", ["o", "n", "diferencia"], []),
    ("compuesta", "ventas", "¿En qué porcentaje varió lo cobrado entre octubre y noviembre de 2026?",
     f"SELECT ROUND((n - o) * 100.0 / NULLIF(o, 0), 2) AS variacion FROM ({SP(OCT)}) AS a(o), ({SP(NOV)}) AS b(n)", ["variacion"], []),
    ("compuesta", "ventas", "¿Cuánto se facturó y cuánto se cobró en octubre de 2026, y cuál es la diferencia?",
     f"SELECT f, c, f - c AS diferencia FROM ({SI(OCT)}) AS a(f), ({SP(OCT)}) AS b(c)", ["f", "c"], []),
    ("compuesta", "compras", "¿Cuánto compramos y cuánto pagamos a proveedores en noviembre de 2026?",
     f"SELECT c, p FROM ({PI(NOV)}) AS a(c), ({PP(NOV)}) AS b(p)", ["c", "p"], []),
    ("compuesta", "compras", "Compara las compras facturadas de septiembre y octubre de 2026.",
     f"SELECT s, o FROM ({PI(SEP)}) AS a(s), ({PI(OCT)}) AS b(o)", ["s", "o"], []),
    ("compuesta", "ventas", "¿Qué porcentaje de lo cobrado en noviembre de 2026 fue con Yape?",
     f"SELECT ROUND(y * 100.0 / NULLIF(t, 0), 2) AS pct FROM (SELECT COALESCE(SUM(sp.amount), 0) FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Yape' AND {per('sp.paid_at', NOV)}) AS a(y), ({SP(NOV)}) AS b(t)", ["pct"], []),
    ("compuesta", "ventas", "¿Qué parte de la facturación de noviembre de 2026 correspondió a facturas, en porcentaje?",
     f"SELECT ROUND(f * 100.0 / NULLIF(t, 0), 2) AS pct FROM (SELECT COALESCE(SUM(total_amount), 0) FROM sales_invoice WHERE voucher_type = 'Factura' AND {per('issued_at', NOV)}) AS a(f), ({SI(NOV)}) AS b(t)", ["pct"], []),
    ("compuesta", "contabilidad", "¿Cuál fue la diferencia entre el debe y el haber de los asientos registrados de noviembre de 2026?",
     f"SELECT COALESCE(SUM(d.debit), 0) - COALESCE(SUM(d.credit), 0) AS diferencia FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', NOV)}", ["diferencia"], []),
    ("compuesta", "contabilidad", "Compara los ingresos operativos de septiembre y octubre de 2026.",
     "SELECT 1", [], []),  # referencia calculada abajo con la fórmula del Estado de Resultados
    ("compuesta", "contabilidad", "¿Cuánto fue el costo de ventas de noviembre de 2026 frente al de octubre de 2026?",
     "SELECT 1", [], []),
    ("compuesta", "ventas", "¿Cuál fue el importe promedio por cobro en noviembre de 2026?",
     f"SELECT AVG(amount) AS promedio FROM sales_payment WHERE {per('paid_at', NOV)}", ["promedio"], []),
    ("compuesta", "pedidos", "¿Qué porcentaje de los pedidos de noviembre de 2026 fueron para llevar?",
     f"SELECT ROUND(SUM(CASE WHEN order_type = 'Llevar' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS pct FROM sales_order WHERE {per('ordered_at', NOV)}", ["pct"], []),
    # ------------------------------------------------------------------ conversacionales (seguimiento)
    ("conversacional", "ventas", "¿Y en octubre de 2026?",
     f"SELECT ({SI(OCT)}) AS facturado", ["facturado"], ["¿Cuánto facturamos en noviembre de 2026?"]),
    ("conversacional", "compras", "Ahora desglosado por proveedor.",
     f"SELECT s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', OCT)} GROUP BY s.business_name", ["comprado"], ["¿Cuánto compramos con comprobante en octubre de 2026?"]),
    ("conversacional", "ventas", "¿Y cuánto fue con tarjeta?",
     f"SELECT COALESCE(SUM(sp.amount), 0) AS tarjeta FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Tarjeta / POS' AND {per('sp.paid_at', NOV)}", ["tarjeta"], ["¿Cuánto se cobró en noviembre de 2026?"]),
    ("conversacional", "pedidos", "¿Y en noviembre?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Llevar' AND {per('ordered_at', NOV)}", ["pedidos"], ["¿Cuántos pedidos para llevar hubo en octubre de 2026?"]),
    ("conversacional", "caja", "¿Y cuántas en octubre de 2026?",
     f"SELECT COUNT(*) AS sesiones FROM cash_session WHERE {per('opened_at', OCT)}", ["sesiones"], ["¿Cuántas sesiones de caja se abrieron en noviembre de 2026?"]),
    ("conversacional", "contabilidad", "¿Y el haber?",
     f"SELECT COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)}", ["haber"], ["¿Cuánto sumó el debe de los asientos registrados en octubre de 2026?"]),
    ("conversacional", "compras", "¿Y a proveedores, cuánto les pagamos ese mes?",
     f"SELECT ({PP(NOV)}) AS pagado", ["pagado"], ["¿Cuánto cobramos a clientes en noviembre de 2026?"]),
    ("conversacional", "pedidos", "¿Y cuál fue el segundo?",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name ORDER BY unidades DESC OFFSET 1 LIMIT 1", ["unidades"], ["¿Cuál fue el plato más vendido en unidades en noviembre de 2026?"]),
]
ER = """WITH m AS (SELECT a.code, COALESCE(SUM(d.debit),0) deb, COALESCE(SUM(d.credit),0) cre FROM journal_entry_detail d
 JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id
 WHERE e.status = TRUE AND a.active = TRUE AND length(a.code) >= 2 AND e.entry_date >= '{d}' AND e.entry_date < '{h}' GROUP BY a.code)
 SELECT COALESCE(SUM(CASE WHEN code LIKE '70%' AND code NOT LIKE '709%' THEN cre-deb END),0)
      - COALESCE(SUM(CASE WHEN code LIKE '709%' THEN deb-cre END),0) - COALESCE(SUM(CASE WHEN code LIKE '74%' THEN deb-cre END),0) AS ingresos,
        COALESCE(SUM(CASE WHEN code LIKE '69%' THEN deb-cre END),0) AS costo FROM m"""
SPECIAL = {
    "Compara los ingresos operativos de septiembre y octubre de 2026.":
        (f"SELECT a.ingresos AS septiembre, b.ingresos AS octubre FROM ({ER.format(d=SEP[0], h=SEP[1])}) a, ({ER.format(d=OCT[0], h=OCT[1])}) b",
         ["septiembre", "octubre"]),
    "¿Cuánto fue el costo de ventas de noviembre de 2026 frente al de octubre de 2026?":
        (f"SELECT a.costo AS noviembre, b.costo AS octubre FROM ({ER.format(d=NOV[0], h=NOV[1])}) a, ({ER.format(d=OCT[0], h=OCT[1])}) b",
         ["noviembre", "octubre"]),
}
RESERVED_SHARE = 0.45


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", fold(text))) - {"de", "la", "el", "en", "los", "las", "y", "que", "del", "por", "se", "a", "con", "su"}


def jsonable(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def main() -> int:
    from dotenv import dotenv_values
    import psycopg

    bench = json.loads(subprocess.run(["git", "show", "245c50ad:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                                      capture_output=True, check=True).stdout)["casos"]
    others = [("BENCH", c["id"], c["pregunta"]) for c in bench]
    for name in ("modelo_r_especializado", "modelo_r_rag_v2"):
        others += [(name, c["id"], c["pregunta"]) for c in
                   json.loads((ROOT / "eval" / name / "conjunto_completo.json").read_text(encoding="utf-8"))["casos"]]
    dsn = dotenv_values(SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (tipo, modulo, pregunta, sql, claves, historial) in enumerate(CASOS, start=1):
            cid = f"SE-{i:03d}"
            if pregunta in SPECIAL:
                sql, claves = SPECIAL[pregunta]
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            rows = [[jsonable(v) for v in r] for r in cur.fetchall()]
            if "LIMIT" in sql and "ORDER BY" in sql:
                m = re.search(r"ORDER BY (\w+) DESC (?:OFFSET (\d+) )?LIMIT (\d+)$", sql)
                if m:
                    off, lim = int(m.group(2) or 0), int(m.group(3))
                    probe = conn.execute(re.sub(r"(OFFSET \d+ )?LIMIT \d+$", f"LIMIT {off + lim + 1}", sql)).fetchall()
                    idx = names.index(m.group(1))
                    edge = off + lim
                    if len(probe) > edge and probe[edge][idx] == probe[edge - 1][idx] or off and probe[off][idx] == probe[off - 1][idx]:
                        descartes.append((cid, "empate en la clave del LIMIT"))
                        continue
            if not rows or all(v in (None, 0, "0", "0.00") for r in rows for v in r):
                descartes.append((cid, "sin filas o solo ceros"))
                continue
            text = " ".join([*historial, pregunta])
            best = max(others, key=lambda o: SequenceMatcher(None, fold(text), fold(o[2])).ratio())
            sim = SequenceMatcher(None, fold(text), fold(best[2])).ratio()
            jac = max(len(words(text) & words(o[2])) / max(1, len(words(text) | words(o[2]))) for o in others)
            control.append(f"{cid}\tsim={sim:.2f}\tjaccard={jac:.2f}\tmas_parecida={best[0]}:{best[1]}")
            if sim > SIM_MAX or jac > JACCARD_MAX:
                descartes.append((cid, f"contaminación (sim {sim:.2f}, jaccard {jac:.2f}, {best[0]}:{best[1]})"))
                continue
            refvals = {k: rows[0][names.index(k)] for k in claves if k in names and len(rows) == 1}
            casos.append({"id": cid, "tipo": tipo, "modulo": modulo, "pregunta": pregunta, "historial": historial,
                          "sql_referencia": sql, "columnas": names, "filas": rows, "claves": refvals})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    rng = random.Random(SEED)
    for tipo in sorted({c["tipo"] for c in casos}):
        ids = [c["id"] for c in casos if c["tipo"] == tipo]
        for cid in rng.sample(ids, round(len(ids) * RESERVED_SHARE)):
            next(c for c in casos if c["id"] == cid)["particion"] = "reservado"
    for c in casos:
        c.setdefault("particion", "desarrollo")
    meta = {"semilla": SEED, "bd": {"now": ident[0], "read_only": ident[1]}, "total": len(casos), "descartes": descartes,
            "fecha_referencia_lima": "2026-11-26", "umbral_contaminacion": {"similitud": SIM_MAX, "jaccard": JACCARD_MAX}}
    (HERE / "conjunto_completo.json").write_text(json.dumps({"meta": meta, "casos": casos}, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "control_contaminacion.txt").write_text(
        "Similitud de cada pregunta (con su historial) frente al benchmark de 350 y los conjuntos especializado y RAG v2.\n"
        + "\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n", encoding="utf-8")
    seals = []
    for part in ("desarrollo", "reservado"):
        sel = [c for c in casos if c["particion"] == part]
        entrada = {"descripcion": f"Conjunto sin entrenamiento ({part}); sin referencias.",
                   "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["tipo"], "pregunta": c["pregunta"],
                              "historial": c["historial"]} for c in sel]}
        (HERE / f"entrada_{part}.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
        refs = HERE / f"referencias_{part}.json"
        refs.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
        seals.append(f"{hashlib.sha256(refs.read_bytes()).hexdigest()}  referencias_{part}.json")
        print(part, len(sel), dict(__import__('collections').Counter(c["tipo"] for c in sel)))
    (HERE / "SELLO.sha256").write_text("\n".join(seals) + "\n", encoding="utf-8")
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
