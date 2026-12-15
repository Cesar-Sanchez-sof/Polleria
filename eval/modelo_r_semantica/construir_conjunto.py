"""Conjunto SEMÁNTICO independiente (2026-11-26): construido y sellado ANTES de las optimizaciones semánticas.

Objetivo: medir si las consultas de Modelo R conservan su significado en otros estados de la base (no solo con los
datos actuales). Cada pregunta tiene una referencia SQL escrita desde las reglas verificadas del ERP
(``business_rules_v2.json``) y con semántica robusta (entidades agrupadas por su clave, COALESCE en totales,
semiintervalos de fecha, LEFT JOIN cuando se piden entidades sin movimientos, sin duplicar importes en relaciones 1:N,
empates incluidos). Las preguntas no salen del benchmark de 350 (control de contaminación incluido).

Evaluación: EX sobre Neon (datos actuales) y una suite TS PROPIA construida con ``ts_erp.py build`` a partir de estas
referencias (bases sintéticas generadas desde el esquema: NULL, duplicados, tablas vacías, fechas en el borde,
estados distintos). La suite del reservado se congela antes de implementar y no se inspecciona para diseñar reglas.

Uso (desde ai-service):  .venv/Scripts/python.exe ../eval/modelo_r_semantica/construir_conjunto.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("base", ROOT / "eval" / "modelo_r_sin_entrenamiento" / "construir_conjunto.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)  # type: ignore[union-attr]
per = base.per

SEED = 20261129
OCT, NOV = ("2026-10-01", "2026-11-01"), ("2026-11-01", "2026-12-01")
Y26 = ("2026-01-01", "2027-01-01")

# (trampa, módulo, pregunta, sql_referencia)
CASOS: list[tuple[str, str, str, str]] = [
    # ------------------------------------------------------------------ entidades con nombre no único (agrupar por clave)
    ("clave_entidad", "ventas", "En noviembre de 2026, ¿cuánto se recaudó con cada forma de pago?",
     f"SELECT pt.name, SUM(sp.amount) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', NOV)} GROUP BY pt.id, pt.name"),
    ("clave_entidad", "pedidos", "Unidades pedidas de cada plato en octubre de 2026, sin contar pedidos cancelados.",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN sales_order so ON so.id = oi.order_id JOIN product p ON p.id = oi.product_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', OCT)} GROUP BY p.id, p.name"),
    ("clave_entidad", "compras", "Monto de compras con comprobante activo por cada proveedor en octubre de 2026.",
     f"SELECT s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', OCT)} GROUP BY s.id, s.business_name"),
    ("clave_entidad", "caja", "¿Cuántas sesiones abrió cada caja registradora en noviembre de 2026?",
     f"SELECT cr.name, COUNT(*) AS sesiones FROM cash_session cs JOIN cash_register cr ON cr.id = cs.cash_register_id WHERE {per('cs.opened_at', NOV)} GROUP BY cr.id, cr.name"),
    ("clave_entidad", "inventario", "Stock actual y stock mínimo de cada insumo activo.",
     "SELECT p.name, p.current_stock, p.minimum_stock FROM product p WHERE p.active = TRUE AND p.type = 'RawMaterial'"),
    ("clave_entidad", "contabilidad", "Total del debe y del haber por cuenta contable en los asientos registrados de octubre de 2026.",
     f"SELECT a.code, a.name, COALESCE(SUM(d.debit), 0) AS debe, COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)} GROUP BY a.id, a.code, a.name"),
    ("clave_entidad", "pedidos", "¿Cuántos pedidos se atendieron en cada mesa durante noviembre de 2026?",
     f"SELECT dt.number, COUNT(DISTINCT so.id) AS pedidos FROM order_table ot JOIN dining_table dt ON dt.id = ot.table_id JOIN sales_order so ON so.id = ot.order_id WHERE {per('so.ordered_at', NOV)} GROUP BY dt.id, dt.number"),
    ("clave_entidad", "ventas", "Importe vendido de cada plato en noviembre de 2026 según los pedidos no cancelados.",
     f"SELECT p.name, SUM(oi.subtotal) AS importe FROM order_item oi JOIN sales_order so ON so.id = oi.order_id JOIN product p ON p.id = oi.product_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.id, p.name"),
    # ------------------------------------------------------------------ estados según las reglas del ERP
    ("estado", "ventas", "¿Cuál fue la facturación de octubre de 2026 en comprobantes emitidos?",
     f"SELECT COALESCE(SUM(total_amount), 0) AS facturado FROM sales_invoice WHERE status = 'Issued' AND {per('issued_at', OCT)}"),
    ("estado", "ventas", "Facturación de noviembre de 2026 separada en boletas y facturas emitidas.",
     f"SELECT voucher_type, SUM(total_amount) AS facturado FROM sales_invoice WHERE status = 'Issued' AND {per('issued_at', NOV)} GROUP BY voucher_type"),
    ("estado", "compras", "Total de compras con comprobante de noviembre de 2026, considerando solo comprobantes activos.",
     f"SELECT COALESCE(SUM(total_amount), 0) AS compras FROM purchase_invoice WHERE active = TRUE AND {per('issued_at', NOV)}"),
    ("estado", "pedidos", "Importe total de los pedidos de octubre de 2026 que no fueron cancelados.",
     f"SELECT COALESCE(SUM(oi.subtotal), 0) AS importe FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', OCT)}"),
    ("estado", "compras", "Gastos operativos no anulados registrados en 2026.",
     f"SELECT COALESCE(SUM(amount_paid), 0) AS gastos FROM informal_purchase WHERE purchase_type = 'OperatingExpense' AND annulled = FALSE AND {per('date', Y26)}"),
    ("estado", "pedidos", "¿Cuántos pedidos quedaron cerrados en noviembre de 2026?",
     f"SELECT COUNT(*) AS cerrados FROM sales_order WHERE status = 'Closed' AND {per('ordered_at', NOV)}"),
    ("estado", "inventario", "¿Cuántas transformaciones vigentes (no anuladas) hubo en octubre de 2026?",
     f"SELECT COUNT(*) AS transformaciones FROM transformation WHERE annulled = FALSE AND {per('date', OCT)}"),
    ("estado", "caja", "Suma de las diferencias de caja de las sesiones cerradas en noviembre de 2026.",
     f"SELECT COALESCE(SUM(difference), 0) AS diferencia FROM cash_session WHERE status = 'CLOSED' AND {per('opened_at', NOV)}"),
    # ------------------------------------------------------------------ NULL frente a cero y entidades sin movimientos
    ("null_cero", "ventas", "¿Cuánto se cobró con Plin en octubre de 2026? Si no hubo cobros, indícalo como cero.",
     f"SELECT COALESCE(SUM(sp.amount), 0) AS plin FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Plin' AND {per('sp.paid_at', OCT)}"),
    ("null_cero", "caja", "Total de egresos manuales de caja en noviembre de 2026 (cero si no hubo).",
     f"SELECT COALESCE(SUM(amount), 0) AS egresos FROM cash_movement WHERE type = 'EXPENSE' AND {per('created_at', NOV)}"),
    ("sin_movimientos", "ventas", "Lista todos los medios de pago activos con lo cobrado en noviembre de 2026, incluso los que no tuvieron cobros.",
     f"SELECT pt.name, COALESCE(SUM(sp.amount), 0) AS cobrado FROM payment_type pt LEFT JOIN sales_payment sp ON sp.payment_type_id = pt.id AND {per('sp.paid_at', NOV)} WHERE pt.active = TRUE GROUP BY pt.id, pt.name"),
    ("sin_movimientos", "caja", "Todas las cajas registradoras activas con el número de sesiones de octubre de 2026, aunque no tengan sesiones.",
     f"SELECT cr.name, COUNT(cs.id) AS sesiones FROM cash_register cr LEFT JOIN cash_session cs ON cs.cash_register_id = cr.id AND {per('cs.opened_at', OCT)} WHERE cr.active = TRUE GROUP BY cr.id, cr.name"),
    ("sin_movimientos", "compras", "¿Qué proveedores activos no tuvieron comprobantes de compra en noviembre de 2026?",
     f"SELECT s.business_name FROM supplier s WHERE s.active = TRUE AND NOT EXISTS (SELECT 1 FROM purchase_invoice pi WHERE pi.supplier_id = s.id AND pi.active = TRUE AND {per('pi.issued_at', NOV)})"),
    # ------------------------------------------------------------------ relaciones 1:N sin duplicar importes
    ("uno_a_muchos", "ventas", "Facturación emitida de noviembre de 2026 de los comprobantes que tienen al menos un cobro.",
     f"SELECT COALESCE(SUM(si.total_amount), 0) AS facturado FROM sales_invoice si WHERE si.status = 'Issued' AND {per('si.issued_at', NOV)} AND EXISTS (SELECT 1 FROM sales_payment sp WHERE sp.sales_invoice_id = si.id)"),
    ("uno_a_muchos", "pedidos", "¿Cuántos pedidos de noviembre de 2026 incluyeron al menos un 1/4 Pollo a la Brasa?",
     f"SELECT COUNT(DISTINCT so.id) AS pedidos FROM sales_order so JOIN order_item oi ON oi.order_id = so.id JOIN product p ON p.id = oi.product_id WHERE p.name = '1/4 Pollo a la Brasa' AND {per('so.ordered_at', NOV)}"),
    ("uno_a_muchos", "compras", "Monto pagado a proveedores en noviembre de 2026 por comprobantes activos.",
     f"SELECT COALESCE(SUM(pp.amount), 0) AS pagado FROM purchase_payment pp JOIN purchase_invoice pi ON pi.id = pp.purchase_invoice_id WHERE pi.active = TRUE AND {per('pp.paid_at', NOV)}"),
    ("uno_a_muchos", "inventario", "¿Cuántos productos distintos tuvieron movimientos de kardex en octubre de 2026?",
     f"SELECT COUNT(DISTINCT product_id) AS productos FROM inventory_movement WHERE {per('moved_at', OCT)}"),
    # ------------------------------------------------------------------ DISTINCT / HAVING / cardinalidad
    ("distinct_having", "ventas", "¿Cuántos clientes distintos recibieron comprobantes emitidos en noviembre de 2026?",
     f"SELECT COUNT(DISTINCT customer_id) AS clientes FROM sales_invoice WHERE status = 'Issued' AND {per('issued_at', NOV)}"),
    ("distinct_having", "compras", "Proveedores con más de un comprobante de compra activo en octubre de 2026 y cuántos tuvieron.",
     f"SELECT s.business_name, COUNT(*) AS comprobantes FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', OCT)} GROUP BY s.id, s.business_name HAVING COUNT(*) > 1"),
    ("distinct_having", "pedidos", "Platos con más de 10 unidades vendidas en noviembre de 2026 (pedidos no cancelados).",
     f"SELECT p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN sales_order so ON so.id = oi.order_id JOIN product p ON p.id = oi.product_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.id, p.name HAVING SUM(oi.quantity) > 10"),
    ("distinct_having", "caja", "¿Cuántas cajas distintas tuvieron al menos una sesión en noviembre de 2026?",
     f"SELECT COUNT(DISTINCT cash_register_id) AS cajas FROM cash_session WHERE {per('opened_at', NOV)}"),
    # ------------------------------------------------------------------ empates y orden
    ("empates", "pedidos", "¿Qué plato o platos tuvieron la mayor cantidad de unidades vendidas en octubre de 2026? Si hay empate, todos.",
     f"WITH u AS (SELECT p.id, p.name, SUM(oi.quantity) AS unidades FROM order_item oi JOIN sales_order so ON so.id = oi.order_id JOIN product p ON p.id = oi.product_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', OCT)} GROUP BY p.id, p.name) SELECT name, unidades FROM u WHERE unidades = (SELECT MAX(unidades) FROM u)"),
    ("empates", "compras", "¿A qué proveedor o proveedores se les compró el mayor monto en octubre de 2026? Incluye empates.",
     f"WITH c AS (SELECT s.id, s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', OCT)} GROUP BY s.id, s.business_name) SELECT business_name, comprado FROM c WHERE comprado = (SELECT MAX(comprado) FROM c)"),
    ("empates", "ventas", "¿Con qué medio o medios de pago se cobró más dinero en noviembre de 2026? Si empatan, todos.",
     f"WITH m AS (SELECT pt.id, pt.name, SUM(sp.amount) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', NOV)} GROUP BY pt.id, pt.name) SELECT name, cobrado FROM m WHERE cobrado = (SELECT MAX(cobrado) FROM m)"),
    # ------------------------------------------------------------------ límites de período en columnas timestamp
    ("periodo", "ventas", "¿Cuánto se cobró el 15/11/2026?",
     "SELECT COALESCE(SUM(amount), 0) AS cobrado FROM sales_payment WHERE paid_at >= '2026-11-15' AND paid_at < '2026-11-16'"),
    ("periodo", "inventario", "Unidades que salieron por venta en el kardex del 01/11/2026 al 10/11/2026.",
     "SELECT COALESCE(SUM(quantity), 0) AS unidades FROM inventory_movement WHERE movement_type = 'Sale' AND moved_at >= '2026-11-01' AND moved_at < '2026-11-11'"),
    ("periodo", "pedidos", "¿Cuántos pedidos se registraron el último día de octubre de 2026?",
     "SELECT COUNT(*) AS pedidos FROM sales_order WHERE ordered_at >= '2026-10-31' AND ordered_at < '2026-11-01'"),
    ("periodo", "caja", "Monto inicial total de las sesiones de caja abiertas del 20/11/2026 al 25/11/2026.",
     "SELECT COALESCE(SUM(initial_amount), 0) AS inicial FROM cash_session WHERE opened_at >= '2026-11-20' AND opened_at < '2026-11-26'"),
    # ------------------------------------------------------------------ contabilidad (reglas verificadas)
    ("contable", "contabilidad", "¿Cuánto sumó el haber de la cuenta 701 en los asientos registrados de noviembre de 2026?",
     f"SELECT COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND a.code = '701' AND {per('e.entry_date', NOV)}"),
    ("contable", "contabilidad", "¿Cuántos asientos registrados hubo en octubre de 2026?",
     f"SELECT COUNT(*) AS asientos FROM journal_entry WHERE status = TRUE AND {per('entry_date', OCT)}"),
]


def main() -> int:
    from dotenv import dotenv_values
    import psycopg

    bench = json.loads(subprocess.run(["git", "show", "245c50ad:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                                      capture_output=True, check=True).stdout)["casos"]
    others = [("BENCH", c["id"], c["pregunta"]) for c in bench]
    for name in ("modelo_r_especializado", "modelo_r_rag_v2", "modelo_r_sin_entrenamiento"):
        others += [(name, c["id"], " ".join([*c.get("historial", []), c["pregunta"]])) for c in
                   json.loads((ROOT / "eval" / name / "conjunto_completo.json").read_text(encoding="utf-8"))["casos"]]
    others += [("modelo_r_integral", c["id"], c["pregunta"]) for c in
               json.loads((ROOT / "eval" / "modelo_r_integral" / "entrada_reservado.json").read_text(encoding="utf-8"))["casos"]]
    for name in ("modelo_r_compuestas", "modelo_r_compuestas_v2"):
        for part in ("desarrollo", "reservado"):
            others += [(name, c["id"], c["pregunta"]) for c in
                       json.loads((ROOT / "eval" / name / f"entrada_{part}.json").read_text(encoding="utf-8"))["casos"]]
    dsn = dotenv_values(base.SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (trampa, modulo, pregunta, sql) in enumerate(CASOS, start=1):
            cid = f"SEM-{i:03d}"
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            rows = [[base.jsonable(v) for v in r] for r in cur.fetchall()]
            if not rows or all(v in (None, 0, "0", "0.00") for r in rows for v in r):
                descartes.append((cid, "sin filas o solo ceros en los datos actuales"))
                continue
            best = max(others, key=lambda o: SequenceMatcher(None, base.fold(pregunta), base.fold(o[2])).ratio())
            sim = SequenceMatcher(None, base.fold(pregunta), base.fold(best[2])).ratio()
            jac = max(len(base.words(pregunta) & base.words(o[2])) / max(1, len(base.words(pregunta) | base.words(o[2]))) for o in others)
            control.append(f"{cid}\tsim={sim:.2f}\tjaccard={jac:.2f}\tmas_parecida={best[0]}:{best[1]}")
            if sim > base.SIM_MAX or jac > base.JACCARD_MAX:
                descartes.append((cid, f"contaminación (sim {sim:.2f}, jaccard {jac:.2f}, {best[0]}:{best[1]})"))
                continue
            casos.append({"id": cid, "trampa": trampa, "modulo": modulo, "dificultad": trampa, "pregunta": pregunta,
                          "sql_gold": sql, "columnas": names, "filas": rows})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only'), pg_current_wal_lsn()::text").fetchone()
    rng = random.Random(SEED)
    by: dict[str, list[dict]] = defaultdict(list)
    for c in casos:
        by[c["trampa"]].append(c)
    for t in sorted(by):
        group = by[t]
        rng.shuffle(group)
        cut = (len(group) + 1) // 2
        for j, c in enumerate(group):
            c["particion"] = "reservado" if j < cut else "desarrollo"
    for part in ("desarrollo", "reservado"):
        sel = sorted((c for c in casos if c["particion"] == part), key=lambda c: c["id"])
        # Formato de ts_erp.py / comparar_modelo_r_60.py: "casos" con id, modulo, dificultad, pregunta y sql_gold.
        (HERE / f"referencias_{part}.json").write_text(json.dumps({"version": f"semantica-{part}-2026-11-26", "casos": sel},
                                                                   ensure_ascii=False, indent=1), encoding="utf-8")
        (HERE / f"entrada_{part}.json").write_text(json.dumps({"descripcion": f"Conjunto semántico ({part}); sin referencias.",
                                                               "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["trampa"],
                                                                          "pregunta": c["pregunta"], "historial": []} for c in sel]},
                                                              ensure_ascii=False, indent=1), encoding="utf-8")
    meta = {"proposito": "equivalencia semántica (EX + TS propia en estados distintos de la base)",
            "bd": {"now": ident[0], "read_only": ident[1], "lsn": ident[2]}, "semilla": SEED, "total": len(casos),
            "por_particion": dict(Counter(c["particion"] for c in casos)), "por_trampa": dict(Counter(c["trampa"] for c in casos)),
            "por_modulo": dict(Counter(c["modulo"] for c in casos)), "descartes": descartes,
            "nota": "Construido y sellado antes de implementar; las suites TS se congelan antes de evaluar y no se inspeccionan."}
    (HERE / "control_contaminacion.txt").write_text("\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n", encoding="utf-8")
    (HERE / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "SELLO.sha256").write_text("".join(f"{hashlib.sha256((HERE / f).read_bytes()).hexdigest()}  {f}\n"
                                               for f in ("referencias_desarrollo.json", "referencias_reservado.json")), encoding="utf-8")
    print("total", len(casos), meta["por_particion"], meta["por_trampa"])
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
