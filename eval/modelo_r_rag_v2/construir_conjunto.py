"""Conjunto de evaluación de la ruta libre (optimización RAG v2, 2026-11-25), independiente del benchmark de 350.

- Preguntas redactadas a partir del esquema autorizado (erp_modules_v1.json), de prisma/schema.prisma y de las reglas
  verificadas del ERP (business_rules_v2.json), pensadas para la ruta libre de XiYanSQL (JOIN, CTE, HAVING, rankings,
  conteos, series, NOT EXISTS). Indican de forma explícita qué columnas se esperan. No se leyeron preguntas ni SQL
  Gold del benchmark para redactarlas; el control de contaminación se aplica después.
- Referencias: SQL propio de solo lectura con las reglas del ERP. Se guardan columnas y filas completas para medir
  ejecución (EX) y selección de columnas. El SQL de referencia nunca llega al pipeline.
- Se descartan casos sin filas y rankings con empates en la clave del LIMIT (orden no determinado).
- Partición estratificada por módulo con semilla: desarrollo / reservado (sellado con SHA-256).

Uso (desde ai-service, con DATABASE_URL_READONLY en .env):  .venv/Scripts/python.exe ../eval/modelo_r_rag_v2/construir_conjunto.py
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
SEED = 20261126
BENCH_REF = "245c50ad"
SIM_MAX, JACCARD_MAX = 0.85, 0.7

NOV = ("2026-11-01", "2026-12-01")
OCT = ("2026-10-01", "2026-11-01")
Y26 = ("2026-01-01", "2027-01-01")


def per(col: str, p: tuple[str, str]) -> str:
    return f"{col} >= '{p[0]}' AND {col} < '{p[1]}'"


# (modulo, pregunta, sql_referencia)
CASOS: list[tuple[str, str, str]] = [
    # ------------------------------------------------------------------ ventas (comprobantes y cobros)
    ("ventas", "¿Cuántas boletas de venta se emitieron en octubre de 2026?",
     f"SELECT COUNT(*) AS boletas FROM sales_invoice WHERE voucher_type = 'Boleta' AND {per('issued_at', OCT)}"),
    ("ventas", "¿Cuál fue el IGV total de los comprobantes de venta emitidos en noviembre de 2026?",
     f"SELECT COALESCE(SUM(igv), 0) AS igv FROM sales_invoice WHERE {per('issued_at', NOV)}"),
    ("ventas", "Lista los comprobantes de venta emitidos el 20 de noviembre de 2026 con su serie, número y total.",
     "SELECT series, number, total_amount FROM sales_invoice WHERE issued_at >= '2026-11-20' AND issued_at < '2026-11-21'"),
    ("ventas", "¿Cuál fue el comprobante de venta de mayor importe en noviembre de 2026? Indica su serie, número y total.",
     f"SELECT series, number, total_amount FROM sales_invoice WHERE {per('issued_at', NOV)} ORDER BY total_amount DESC LIMIT 1"),
    ("ventas", "¿Cuánto se cobró con Yape en noviembre de 2026?",
     f"SELECT COALESCE(SUM(sp.amount), 0) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Yape' AND {per('sp.paid_at', NOV)}"),
    ("ventas", "¿Cuánto se cobró por cada medio de pago en octubre de 2026? Muestra el medio de pago y el total cobrado.",
     f"SELECT pt.name, SUM(sp.amount) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', OCT)} GROUP BY pt.name"),
    ("ventas", "¿Cuántos cobros de clientes se registraron en noviembre de 2026?",
     f"SELECT COUNT(*) AS cobros FROM sales_payment WHERE {per('paid_at', NOV)}"),
    ("ventas", "¿Cuál es el importe promedio de los comprobantes de venta de noviembre de 2026?",
     f"SELECT AVG(total_amount) AS promedio FROM sales_invoice WHERE {per('issued_at', NOV)}"),
    ("ventas", "¿Cuánto se facturó en noviembre de 2026 por tipo de pedido? Muestra el tipo de pedido (Mesa o Llevar) y el total facturado.",
     f"SELECT so.order_type, SUM(si.total_amount) AS facturado FROM sales_invoice si JOIN sales_order so ON so.id = si.order_id WHERE {per('si.issued_at', NOV)} GROUP BY so.order_type"),
    ("ventas", "¿Cuántas facturas, sin contar boletas, se emitieron en noviembre de 2026?",
     f"SELECT COUNT(*) AS facturas FROM sales_invoice WHERE voucher_type = 'Factura' AND {per('issued_at', NOV)}"),
    ("ventas", "¿Cuál fue el total facturado sin IGV en octubre de 2026?",
     f"SELECT COALESCE(SUM(subtotal), 0) AS sin_igv FROM sales_invoice WHERE {per('issued_at', OCT)}"),
    ("ventas", "¿Cuántos comprobantes de venta de noviembre de 2026 se pagaron con más de un cobro?",
     f"SELECT COUNT(*) AS comprobantes FROM (SELECT si.id FROM sales_invoice si JOIN sales_payment sp ON sp.sales_invoice_id = si.id WHERE {per('si.issued_at', NOV)} GROUP BY si.id HAVING COUNT(sp.id) > 1) x"),
    # ------------------------------------------------------------------ pedidos y cocina
    ("pedidos", "¿Cuántos pedidos para llevar se registraron en noviembre de 2026?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Llevar' AND {per('ordered_at', NOV)}"),
    ("pedidos", "¿Cuáles fueron los 3 productos con más unidades vendidas en noviembre de 2026, sin contar pedidos cancelados? Indica el producto y las unidades.",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name ORDER BY unidades DESC LIMIT 3"),
    ("pedidos", "¿Cuál es el importe total de los pedidos cerrados de noviembre de 2026?",
     f"SELECT COALESCE(SUM(oi.subtotal), 0) AS importe FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status = 'Closed' AND {per('so.ordered_at', NOV)}"),
    ("pedidos", "¿Cuántos pedidos atendió cada mesa en noviembre de 2026? Muestra el número de mesa y la cantidad de pedidos.",
     f"SELECT dt.number, COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_table ot ON ot.order_id = so.id JOIN dining_table dt ON dt.id = ot.table_id WHERE {per('so.ordered_at', NOV)} GROUP BY dt.number"),
    ("pedidos", "¿Cuántos ítems de pedido siguen pendientes en cocina?",
     "SELECT COUNT(*) AS pendientes FROM order_item WHERE dish_status = 'Pending'"),
    ("pedidos", "¿Cuántos pedidos están abiertos ahora, es decir, recibidos, en preparación, listos o servidos?",
     "SELECT COUNT(*) AS abiertos FROM sales_order WHERE status IN ('Received', 'Preparing', 'Ready', 'Served')"),
    ("pedidos", "¿Cuál fue el importe promedio por pedido en noviembre de 2026, sin contar pedidos cancelados?",
     f"SELECT AVG(importe) AS promedio FROM (SELECT so.id, SUM(oi.subtotal) AS importe FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY so.id) x"),
    ("pedidos", "¿Cuántos pedidos se cancelaron durante 2026?",
     f"SELECT COUNT(*) AS cancelados FROM sales_order WHERE status = 'Cancelled' AND {per('ordered_at', Y26)}"),
    ("pedidos", "¿Qué productos de la carta no se vendieron en ningún pedido de noviembre de 2026? Indica solo el nombre.",
     f"SELECT p.name FROM product p WHERE p.sellable = TRUE AND NOT EXISTS (SELECT 1 FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE oi.product_id = p.id AND so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)})"),
    ("pedidos", "¿Cuántas unidades de cada producto se vendieron en pedidos de Mesa en noviembre de 2026? Indica el producto y las unidades.",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.order_type = 'Mesa' AND so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name"),
    ("pedidos", "¿Cuántos pedidos de Mesa y cuántos para Llevar hubo en octubre de 2026? Muestra el tipo de pedido y la cantidad.",
     f"SELECT order_type, COUNT(*) AS pedidos FROM sales_order WHERE {per('ordered_at', OCT)} GROUP BY order_type"),
    ("pedidos", "¿Cuántas mesas activas tiene el restaurante y cuál es su capacidad total? Indica la cantidad de mesas y la capacidad total.",
     "SELECT COUNT(*) AS mesas, SUM(capacity) AS capacidad FROM dining_table WHERE active = TRUE"),
    # ------------------------------------------------------------------ compras y proveedores
    ("compras", "¿Cuánto se compró a cada proveedor en noviembre de 2026 según las facturas de compra activas? Muestra el proveedor y el total.",
     f"SELECT s.business_name, SUM(pi.total_amount) AS total FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', NOV)} GROUP BY s.business_name"),
    ("compras", "¿Cuál fue el IGV de las compras facturadas en octubre de 2026?",
     f"SELECT COALESCE(SUM(igv), 0) AS igv FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', OCT)}"),
    ("compras", "¿Cuántas órdenes de compra están pendientes de recepción?",
     "SELECT COUNT(*) AS pendientes FROM purchase_order WHERE status = 'Pending'"),
    ("compras", "¿Cuál es el monto total de las órdenes de compra emitidas en noviembre de 2026?",
     f"SELECT COALESCE(SUM(total), 0) AS monto FROM purchase_order WHERE {per('issued_at', NOV)}"),
    ("compras", "¿Cuánto dinero se pagó a proveedores en noviembre de 2026?",
     f"SELECT COALESCE(SUM(amount), 0) AS pagado FROM purchase_payment WHERE {per('paid_at', NOV)}"),
    ("compras", "¿Qué proveedor tuvo el mayor monto en órdenes de compra durante noviembre de 2026? Indica el proveedor y el monto.",
     f"SELECT s.business_name, SUM(po.total) AS monto FROM purchase_order po JOIN supplier s ON s.id = po.supplier_id WHERE {per('po.issued_at', NOV)} GROUP BY s.business_name ORDER BY monto DESC LIMIT 1"),
    ("compras", "¿Cuánto se gastó en artículos de limpieza registrados como compras sin comprobante durante 2026?",
     f"SELECT COALESCE(SUM(amount_paid), 0) AS gasto FROM informal_purchase WHERE expense_category = 'CleaningSupplies' AND annulled = FALSE AND {per('date', Y26)}"),
    ("compras", "En las órdenes de compra de octubre de 2026, ¿cuántas unidades de cada insumo se pidieron y cuántas se recibieron? Muestra el insumo, la cantidad pedida y la recibida.",
     f"SELECT p.name, SUM(poi.quantity_ordered) AS pedida, SUM(poi.quantity_received) AS recibida FROM purchase_order_item poi JOIN purchase_order po ON po.id = poi.purchase_order_id JOIN product p ON p.id = poi.product_id WHERE {per('po.issued_at', OCT)} GROUP BY p.name"),
    ("compras", "¿Cuántos proveedores distintos emitieron facturas de compra en noviembre de 2026?",
     f"SELECT COUNT(DISTINCT supplier_id) AS proveedores FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', NOV)}"),
    ("compras", "¿Cuál fue el gasto operativo total registrado como compras sin comprobante en 2026?",
     f"SELECT COALESCE(SUM(amount_paid), 0) AS gasto FROM informal_purchase WHERE purchase_type = 'OperatingExpense' AND annulled = FALSE AND {per('date', Y26)}"),
    ("compras", "¿Cuántos pagos a proveedores se hicieron por cada medio de pago en noviembre de 2026? Muestra el medio de pago y la cantidad de pagos.",
     f"SELECT pt.name, COUNT(*) AS pagos FROM purchase_payment pp JOIN payment_type pt ON pt.id = pp.payment_type_id WHERE {per('pp.paid_at', NOV)} GROUP BY pt.name"),
    ("compras", "¿Cuál es el subtotal sin IGV de las facturas de compra activas de noviembre de 2026?",
     f"SELECT COALESCE(SUM(subtotal), 0) AS subtotal FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', NOV)}"),
    # ------------------------------------------------------------------ inventario y productos
    ("inventario", "¿Qué insumos activos están en su stock mínimo o por debajo? Indica el nombre, el stock actual y el stock mínimo.",
     "SELECT name, current_stock, minimum_stock FROM product WHERE type = 'RawMaterial' AND active = TRUE AND current_stock <= minimum_stock"),
    ("inventario", "¿Cuál es el valor total del inventario de todos los productos al costo promedio?",
     "SELECT COALESCE(SUM(current_stock * average_cost), 0) AS valor FROM product"),
    ("inventario", "¿Cuántas unidades de merma se registraron por producto durante 2026? Indica el producto y la cantidad.",
     f"SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Shrinkage' AND {per('im.moved_at', Y26)} GROUP BY p.name"),
    ("inventario", "¿Cuántos movimientos de entrada por compra se registraron en el kardex en noviembre de 2026?",
     f"SELECT COUNT(*) AS movimientos FROM inventory_movement WHERE movement_type = 'Purchase' AND {per('moved_at', NOV)}"),
    ("inventario", "¿Qué insumos lleva la receta de cada producto? Muestra el producto, el insumo y la cantidad requerida.",
     "SELECT p.name AS producto, i.name AS insumo, pr.quantity_required FROM product_recipe pr JOIN product p ON p.id = pr.product_id JOIN product i ON i.id = pr.ingredient_id WHERE pr.active = TRUE"),
    ("inventario", "¿Cuántos productos de la carta tienen un precio mayor a 20 soles?",
     "SELECT COUNT(*) AS productos FROM product WHERE sellable = TRUE AND price > 20"),
    ("inventario", "¿Cuál es el insumo con mayor valor en inventario al costo promedio? Indica el nombre y el valor.",
     "SELECT name, current_stock * average_cost AS valor FROM product WHERE type = 'RawMaterial' ORDER BY valor DESC LIMIT 1"),
    ("inventario", "¿Cuántas transformaciones válidas, no anuladas, se hicieron en octubre de 2026?",
     f"SELECT COUNT(*) AS transformaciones FROM transformation WHERE annulled = FALSE AND {per('date', OCT)}"),
    ("inventario", "Según el kardex, ¿cuántas unidades de cada producto salieron por ventas en octubre de 2026? Indica el producto y la cantidad.",
     f"SELECT p.name, SUM(im.quantity) AS cantidad FROM inventory_movement im JOIN product p ON p.id = im.product_id WHERE im.movement_type = 'Sale' AND {per('im.moved_at', OCT)} GROUP BY p.name"),
    ("inventario", "¿Cuál es el precio promedio de los productos de la carta que tienen precio?",
     "SELECT AVG(price) AS precio_promedio FROM product WHERE sellable = TRUE AND price IS NOT NULL"),
    ("inventario", "¿Cuántos insumos hay registrados por unidad de medida? Muestra la unidad y la cantidad de insumos.",
     "SELECT unit_of_measure, COUNT(*) AS insumos FROM product WHERE type = 'RawMaterial' GROUP BY unit_of_measure"),
    ("inventario", "¿Cuántos ajustes de inventario se registraron en 2026?",
     f"SELECT COUNT(*) AS ajustes FROM inventory_movement WHERE movement_type = 'Adjustment' AND {per('moved_at', Y26)}"),
    # ------------------------------------------------------------------ caja
    ("caja", "¿Cuál fue la diferencia total de caja de las sesiones cerradas que se abrieron en noviembre de 2026?",
     f"SELECT COALESCE(SUM(difference), 0) AS diferencia FROM cash_session WHERE status = 'CLOSED' AND {per('opened_at', NOV)}"),
    ("caja", "¿Cuántas sesiones de caja se abrieron en noviembre de 2026?",
     f"SELECT COUNT(*) AS sesiones FROM cash_session WHERE {per('opened_at', NOV)}"),
    ("caja", "¿Qué sesiones de caja abiertas en noviembre de 2026 cerraron con faltante? Indica la fecha de apertura y la diferencia.",
     f"SELECT opened_at, difference FROM cash_session WHERE status = 'CLOSED' AND difference < 0 AND {per('opened_at', NOV)}"),
    ("caja", "¿Cuánto sumaron los egresos manuales de caja durante 2026?",
     f"SELECT COALESCE(SUM(amount), 0) AS egresos FROM cash_movement WHERE type = 'EXPENSE' AND {per('created_at', Y26)}"),
    ("caja", "¿Cuánto se vendió en efectivo según las sesiones de caja abiertas en noviembre de 2026?",
     f"SELECT COALESCE(SUM(sales_cash), 0) AS efectivo FROM cash_session WHERE {per('opened_at', NOV)}"),
    ("caja", "¿Cuál fue el monto inicial promedio de las sesiones de caja de 2026?",
     f"SELECT AVG(initial_amount) AS inicial_promedio FROM cash_session WHERE {per('opened_at', Y26)}"),
    ("caja", "¿Cuántos ingresos y cuántos egresos manuales de caja hubo en 2026? Muestra el tipo de movimiento y la cantidad.",
     f"SELECT type, COUNT(*) AS movimientos FROM cash_movement WHERE {per('created_at', Y26)} GROUP BY type"),
    ("caja", "¿Cuánto vendió cada caja registradora en las sesiones abiertas en noviembre de 2026? Muestra el nombre de la caja y el total de ventas.",
     f"SELECT cr.name, SUM(cs.total_sales) AS ventas FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE {per('cs.opened_at', NOV)} GROUP BY cr.name"),
    ("caja", "¿Cuál fue la sesión de caja con mayor monto contado al cierre en noviembre de 2026? Indica la fecha de apertura y el monto contado.",
     f"SELECT opened_at, counted_amount FROM cash_session WHERE status = 'CLOSED' AND {per('opened_at', NOV)} ORDER BY counted_amount DESC LIMIT 1"),
    ("caja", "¿Cuál fue el monto esperado de la última sesión de caja cerrada?",
     "SELECT expected_amount FROM cash_session WHERE status = 'CLOSED' ORDER BY closed_at DESC LIMIT 1"),
    ("caja", "¿Cuántos comprobantes de venta se emitieron en sesiones de caja abiertas en octubre de 2026?",
     f"SELECT COUNT(*) AS comprobantes FROM sales_invoice si JOIN cash_session cs ON cs.id = si.cash_session_id WHERE {per('cs.opened_at', OCT)}"),
    # ------------------------------------------------------------------ contabilidad (sin indicadores del catálogo)
    ("contabilidad", "¿Cuántas líneas de asientos registrados hay en noviembre de 2026?",
     f"SELECT COUNT(*) AS lineas FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', NOV)}"),
    ("contabilidad", "¿Cuál fue el total del debe y el total del haber de los asientos registrados en octubre de 2026?",
     f"SELECT COALESCE(SUM(d.debit), 0) AS debe, COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)}"),
    ("contabilidad", "¿Cuántos asientos registrados hay por libro contable en noviembre de 2026? Muestra el libro y la cantidad.",
     f"SELECT book, COUNT(*) AS asientos FROM journal_entry WHERE status = TRUE AND {per('entry_date', NOV)} GROUP BY book"),
    ("contabilidad", "¿Cuántas cuentas contables activas son de tipo Gasto?",
     "SELECT COUNT(*) AS cuentas FROM accounting_account WHERE type = 'Gasto' AND active = TRUE"),
    ("contabilidad", "¿Qué cuentas contables tuvieron cargos en el debe en octubre de 2026? Indica el código, el nombre y el total del debe.",
     f"SELECT a.code, a.name, SUM(d.debit) AS debe FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)} GROUP BY a.code, a.name HAVING SUM(d.debit) > 0"),
    ("contabilidad", "¿Cuántos asientos registrados de noviembre de 2026 se generaron a partir de comprobantes de venta?",
     f"SELECT COUNT(*) AS asientos FROM journal_entry WHERE status = TRUE AND sales_invoice_id IS NOT NULL AND {per('entry_date', NOV)}"),
    ("contabilidad", "¿Cuál fue el total abonado en el haber de las cuentas cuyo código empieza por 40 en noviembre de 2026?",
     f"SELECT COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND a.code LIKE '40%' AND {per('e.entry_date', NOV)}"),
    ("contabilidad", "¿Cuántas cuentas tiene el plan contable por tipo de cuenta? Muestra el tipo y la cantidad.",
     "SELECT type, COUNT(*) AS cuentas FROM accounting_account GROUP BY type"),
    ("contabilidad", "¿Cuál es el total cargado al debe por mes en los asientos registrados de 2026? Muestra el mes y el total.",
     f"SELECT DATE_TRUNC('month', e.entry_date) AS mes, SUM(d.debit) AS debe FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', Y26)} GROUP BY 1"),
    ("contabilidad", "¿Cuántos asientos registrados de noviembre de 2026 provienen de facturas de compra?",
     f"SELECT COUNT(*) AS asientos FROM journal_entry WHERE status = TRUE AND purchase_invoice_id IS NOT NULL AND {per('entry_date', NOV)}"),
    ("contabilidad", "¿Cuántos periodos contables están abiertos?",
     "SELECT COUNT(*) AS abiertos FROM accounting_period WHERE status = 'OPEN'"),
    ("contabilidad", "¿Cuál es la cuenta con mayor total abonado en el haber en noviembre de 2026? Indica el código, el nombre y el total del haber.",
     f"SELECT a.code, a.name, SUM(d.credit) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', NOV)} GROUP BY a.code, a.name ORDER BY haber DESC LIMIT 1"),
]
RESERVED_PER_MODULE = {"ventas": 6, "pedidos": 6, "compras": 6, "inventario": 6, "caja": 5, "contabilidad": 6}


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


def tie_at_limit(sql: str, names: list[str], rows: list) -> bool:
    """Ranking con LIMIT: hay empate si la fila siguiente tiene el mismo valor en la clave de orden."""
    m = re.search(r"ORDER BY (\w+) DESC LIMIT (\d+)$", sql)
    return bool(m) and m.group(1) in names and len(rows) > int(m.group(2))


def main() -> int:
    from dotenv import dotenv_values
    import psycopg

    bench = json.loads(subprocess.run(["git", "show", f"{BENCH_REF}:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                                      capture_output=True, check=True).stdout)["casos"]
    esp = json.loads((ROOT / "eval" / "modelo_r_especializado" / "conjunto_completo.json").read_text(encoding="utf-8"))["casos"]
    others = [("BENCH", c["id"], c["pregunta"]) for c in bench] + [("ESP", c["id"], c["pregunta"]) for c in esp]
    dsn = dotenv_values(SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (modulo, pregunta, sql) in enumerate(CASOS, start=1):
            cid = f"RAG-{i:03d}"
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            rows = [[jsonable(v) for v in r] for r in cur.fetchall()]
            if "LIMIT" in sql:  # empate: se vuelve a consultar una fila más
                probe = conn.execute(re.sub(r"LIMIT (\d+)$", lambda m: f"LIMIT {int(m.group(1)) + 1}", sql)).fetchall()
                idx = names.index(re.search(r"ORDER BY (\w+)", sql).group(1)) if re.search(r"ORDER BY (\w+)", sql).group(1) in names else None
                limit = int(re.search(r"LIMIT (\d+)$", sql).group(1))
                if idx is not None and len(probe) > limit and probe[limit][idx] == probe[limit - 1][idx]:
                    descartes.append((cid, "empate en la clave del LIMIT"))
                    continue
            if not rows or all(v in (None, 0, "0", "0.00") for r in rows for v in r):
                descartes.append((cid, "sin filas o solo ceros"))
                continue
            best = max(others, key=lambda o: SequenceMatcher(None, fold(pregunta), fold(o[2])).ratio())
            sim = SequenceMatcher(None, fold(pregunta), fold(best[2])).ratio()
            jac = max(len(words(pregunta) & words(o[2])) / max(1, len(words(pregunta) | words(o[2]))) for o in others)
            control.append(f"{cid}\tsim={sim:.2f}\tjaccard={jac:.2f}\tmas_parecida={best[0]}:{best[1]}")
            if sim > SIM_MAX or jac > JACCARD_MAX:
                descartes.append((cid, f"contaminación (sim {sim:.2f}, jaccard {jac:.2f}, {best[1]})"))
                continue
            casos.append({"id": cid, "modulo": modulo, "pregunta": pregunta, "sql_referencia": sql,
                          "columnas": names, "filas": rows})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    rng = random.Random(SEED)
    for modulo, n in RESERVED_PER_MODULE.items():
        ids = [c["id"] for c in casos if c["modulo"] == modulo]
        for cid in rng.sample(ids, min(n, len(ids) // 2)):
            next(c for c in casos if c["id"] == cid)["particion"] = "reservado"
    for c in casos:
        c.setdefault("particion", "desarrollo")
    meta = {"semilla": SEED, "bd": {"now": ident[0], "read_only": ident[1]}, "total": len(casos), "descartes": descartes,
            "fecha_referencia_lima": "2026-11-25", "umbral_contaminacion": {"similitud": SIM_MAX, "jaccard": JACCARD_MAX}}
    (HERE / "conjunto_completo.json").write_text(json.dumps({"meta": meta, "casos": casos}, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "control_contaminacion.txt").write_text(
        "Similitud de cada pregunta con las 350 del benchmark y las 110 del conjunto especializado.\n"
        f"Umbral: SequenceMatcher > {SIM_MAX} o Jaccard de palabras > {JACCARD_MAX} → excluida.\n"
        + "\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n", encoding="utf-8")
    seals = []
    for part in ("desarrollo", "reservado"):
        sel = [c for c in casos if c["particion"] == part]
        entrada = {"descripcion": f"Conjunto RAG v2 ({part}); sin referencias.",
                   "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": "ruta_libre", "pregunta": c["pregunta"]} for c in sel]}
        (HERE / f"entrada_{part}.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
        refs = HERE / f"referencias_{part}.json"
        refs.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
        seals.append(f"{hashlib.sha256(refs.read_bytes()).hexdigest()}  referencias_{part}.json")
        print(part, len(sel))
    (HERE / "SELLO.sha256").write_text("\n".join(seals) + "\n", encoding="utf-8")
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
