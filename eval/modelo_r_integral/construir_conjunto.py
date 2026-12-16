"""Conjunto RESERVADO para la optimización integral sin entrenamiento (preparado el 2026-11-26). Todo el conjunto es
reservado: no se usa para desarrollo ni para elegir configuraciones; se ejecuta una sola vez por configuración final.

Preguntas nuevas redactadas desde el esquema y las reglas del ERP (sin leer preguntas ni SQL del benchmark). Control de
contaminación frente al benchmark de 350 y a los conjuntos especializado, RAG v2 y sin entrenamiento (SequenceMatcher
> 0,85 o Jaccard > 0,7 → excluida). Reutiliza la lógica de ``eval/modelo_r_sin_entrenamiento/construir_conjunto.py``.

Uso (desde ai-service):  .venv/Scripts/python.exe ../eval/modelo_r_integral/construir_conjunto.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("base", ROOT / "eval" / "modelo_r_sin_entrenamiento" / "construir_conjunto.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)  # type: ignore[union-attr]
per, SI, PI, SP, PP, ER = base.per, base.SI, base.PI, base.SP, base.PP, base.ER
NOV, OCT, SEP, Y26 = base.NOV, base.OCT, base.SEP, base.Y26

CASOS: list[tuple[str, str, str, str, list[str], list[str]]] = [
    # ------------------------------------------------------------------ familia (proyección distinta)
    ("familia", "ventas", "Necesito el importe facturado de noviembre de 2026 en una sola cifra.", f"SELECT ({SI(NOV)}) AS facturado", ["facturado"], []),
    ("familia", "ventas", "¿Qué medio de pago trajo más dinero en octubre de 2026? Solo el medio y el monto.",
     f"SELECT pt.name, SUM(sp.amount) AS cobrado FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE {per('sp.paid_at', OCT)} GROUP BY pt.name ORDER BY cobrado DESC LIMIT 1", ["cobrado"], []),
    ("familia", "compras", "Total comprado a proveedores con factura en octubre de 2026, sin desglose.", f"SELECT ({PI(OCT)}) AS compras", ["compras"], []),
    ("familia", "compras", "¿Cuál fue el proveedor al que más le compramos con comprobante en noviembre de 2026? Nombre y monto.",
     f"SELECT s.business_name, SUM(pi.total_amount) AS comprado FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id WHERE pi.active = TRUE AND {per('pi.issued_at', NOV)} GROUP BY s.business_name ORDER BY comprado DESC LIMIT 1", ["comprado"], []),
    ("familia", "pedidos", "¿Cuántos pedidos de salón (Mesa) se registraron en noviembre de 2026?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Mesa' AND {per('ordered_at', NOV)}", ["pedidos"], []),
    ("familia", "pedidos", "Lista los platos vendidos en noviembre de 2026 con el dinero que generó cada uno.",
     f"SELECT p.name, SUM(oi.subtotal) AS importe FROM order_item oi JOIN product p ON p.id = oi.product_id JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)} GROUP BY p.name", ["importe"], []),
    ("familia", "contabilidad", "¿Cuánto se registró en el haber de todos los asientos registrados de octubre de 2026?",
     f"SELECT COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id WHERE e.status = TRUE AND {per('e.entry_date', OCT)}", ["haber"], []),
    ("familia", "contabilidad", "Debe y haber por tipo de cuenta durante noviembre de 2026.",
     f"SELECT a.type, SUM(d.debit) AS debe, SUM(d.credit) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND {per('e.entry_date', NOV)} GROUP BY a.type", ["debe"], []),
    ("familia", "ventas", "¿Cuántas boletas y cuántas facturas de venta hubo en octubre de 2026? Tipo y cantidad.",
     f"SELECT voucher_type, COUNT(*) AS comprobantes FROM sales_invoice WHERE {per('issued_at', OCT)} GROUP BY voucher_type", ["comprobantes"], []),
    ("familia", "compras", "Pagos a proveedores de noviembre de 2026 en un solo total.", f"SELECT ({PP(NOV)}) AS pagado", ["pagado"], []),
    # ------------------------------------------------------------------ libre
    ("libre", "inventario", "¿Qué insumos tienen un costo promedio mayor a 10 soles? Nombre y costo promedio.",
     "SELECT name, average_cost FROM product WHERE type = 'RawMaterial' AND average_cost > 10", [], []),
    ("libre", "inventario", "¿Cuántas recetas activas usan cada insumo? Insumo y cantidad de recetas.",
     "SELECT i.name, COUNT(*) AS recetas FROM product_recipe pr JOIN product i ON i.id = pr.ingredient_id WHERE pr.active = TRUE GROUP BY i.name", [], []),
    ("libre", "inventario", "¿Cuál fue el total de unidades vendidas según el kardex en noviembre de 2026?",
     f"SELECT COALESCE(SUM(quantity), 0) AS unidades FROM inventory_movement WHERE movement_type = 'Sale' AND {per('moved_at', NOV)}", ["unidades"], []),
    ("libre", "compras", "¿Qué órdenes de compra de noviembre de 2026 ya se recibieron completas? Número de orden y total.",
     f"SELECT order_number, total FROM purchase_order WHERE status = 'FullyReceived' AND {per('issued_at', NOV)}", [], []),
    ("libre", "compras", "¿Cuál es el IGV total de las órdenes de compra de octubre de 2026?",
     f"SELECT COALESCE(SUM(igv), 0) AS igv FROM purchase_order WHERE {per('issued_at', OCT)}", ["igv"], []),
    ("libre", "caja", "¿Cuántas sesiones de caja cerraron sin diferencia en noviembre de 2026?",
     f"SELECT COUNT(*) AS sesiones FROM cash_session WHERE status = 'CLOSED' AND difference = 0 AND {per('opened_at', NOV)}", ["sesiones"], []),
    ("libre", "caja", "¿Cuál fue el total contado al cierre en las sesiones de octubre de 2026?",
     f"SELECT COALESCE(SUM(counted_amount), 0) AS contado FROM cash_session WHERE status = 'CLOSED' AND {per('opened_at', OCT)}", ["contado"], []),
    ("libre", "pedidos", "¿Cuántos pedidos cerrados hubo en noviembre de 2026?",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE status = 'Closed' AND {per('ordered_at', NOV)}", ["pedidos"], []),
    ("libre", "pedidos", "¿Qué mesas tienen capacidad para más de 4 personas? Número y capacidad.",
     "SELECT number, capacity FROM dining_table WHERE capacity > 4", [], []),
    ("libre", "ventas", "¿Cuántos comprobantes de venta se emitieron por cada tipo de pedido en octubre de 2026? Tipo de pedido y cantidad.",
     f"SELECT so.order_type, COUNT(*) AS comprobantes FROM sales_invoice si JOIN sales_order so ON so.id = si.order_id WHERE {per('si.issued_at', OCT)} GROUP BY so.order_type", [], []),
    ("libre", "contabilidad", "¿Cuántas cuentas contables están inactivas?",
     "SELECT COUNT(*) AS cuentas FROM accounting_account WHERE active = FALSE", ["cuentas"], []),
    ("libre", "contabilidad", "¿Cuántas líneas de asiento registradas tiene la cuenta 101 en noviembre de 2026?",
     f"SELECT COUNT(*) AS lineas FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND a.code = '101' AND {per('e.entry_date', NOV)}", ["lineas"], []),
    ("libre", "compras", "¿Cuántas compras menores de insumos para inventario se registraron en 2026?",
     f"SELECT COUNT(*) AS compras FROM informal_purchase WHERE purchase_type = 'InventoryItem' AND annulled = FALSE AND {per('date', Y26)}", ["compras"], []),
    ("libre", "inventario", "¿Cuántas transformaciones se anularon en 2026?",
     f"SELECT COUNT(*) AS anuladas FROM transformation WHERE annulled = TRUE AND {per('date', Y26)}", ["anuladas"], []),
    # ------------------------------------------------------------------ compuestas
    ("compuesta", "ventas", "¿Cuánto más se cobró en noviembre que en octubre de 2026?",
     f"SELECT n - o AS diferencia FROM ({SP(OCT)}) AS a(o), ({SP(NOV)}) AS b(n)", ["diferencia"], []),
    ("compuesta", "compras", "¿Cuál fue la variación porcentual de las compras facturadas de octubre a noviembre de 2026?",
     f"SELECT ROUND((n - o) * 100.0 / NULLIF(o, 0), 2) AS variacion FROM ({PI(OCT)}) AS a(o), ({PI(NOV)}) AS b(n)", ["variacion"], []),
    ("compuesta", "ventas", "En noviembre de 2026, ¿qué porcentaje de lo facturado ya se cobró?",
     f"SELECT ROUND(c * 100.0 / NULLIF(f, 0), 2) AS pct FROM ({SI(NOV)}) AS a(f), ({SP(NOV)}) AS b(c)", ["pct"], []),
    ("compuesta", "compras", "¿Cuánto se compró con comprobante y cuánto sin comprobante en 2026?",
     f"SELECT c, s FROM ({PI(Y26)}) AS a(c), (SELECT COALESCE(SUM(amount_paid), 0) FROM informal_purchase WHERE annulled = FALSE AND {per('date', Y26)}) AS b(s)", ["c", "s"], []),
    ("compuesta", "pedidos", "¿Qué porcentaje de los pedidos de octubre de 2026 se cerró?",
     f"SELECT ROUND(SUM(CASE WHEN status = 'Closed' THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS pct FROM sales_order WHERE {per('ordered_at', OCT)}", ["pct"], []),
    ("compuesta", "ventas", "¿Cuál fue el promedio facturado por comprobante en noviembre de 2026 frente a octubre de 2026?",
     f"SELECT (SELECT AVG(total_amount) FROM sales_invoice WHERE {per('issued_at', NOV)}) AS nov, (SELECT AVG(total_amount) FROM sales_invoice WHERE {per('issued_at', OCT)}) AS oct", ["nov", "oct"], []),
    ("compuesta", "contabilidad", "¿Cuál fue la utilidad bruta de noviembre de 2026 comparada con la de octubre de 2026?",
     f"SELECT a.ingresos - a.costo AS nov, b.ingresos - b.costo AS oct FROM ({ER.format(d=NOV[0], h=NOV[1])}) a, ({ER.format(d=OCT[0], h=OCT[1])}) b", ["nov", "oct"], []),
    ("compuesta", "caja", "¿Cuánto sumaron las ventas en efectivo y las ventas con otros medios en las sesiones de noviembre de 2026?",
     f"SELECT COALESCE(SUM(sales_cash), 0) AS efectivo, COALESCE(SUM(sales_other), 0) AS otros FROM cash_session WHERE {per('opened_at', NOV)}", ["efectivo", "otros"], []),
    # ------------------------------------------------------------------ contables (ruta de métricas)
    ("contable", "contabilidad", "¿A cuánto ascendieron los ingresos operativos de noviembre de 2026?",
     f"SELECT ingresos FROM ({ER.format(d=NOV[0], h=NOV[1])}) x", ["ingresos"], []),
    ("contable", "contabilidad", "¿Cuál fue el costo de ventas acumulado de 2026?",
     f"SELECT costo FROM ({ER.format(d=Y26[0], h=Y26[1])}) x", ["costo"], []),
    ("contable", "contabilidad", "¿Cuánto se abonó en total al elemento 4 en noviembre de 2026?",
     f"SELECT COALESCE(SUM(d.credit), 0) AS haber FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND a.code LIKE '4%' AND length(a.code) >= 2 AND {per('e.entry_date', NOV)}", ["haber"], []),
    # ------------------------------------------------------------------ conversacionales
    ("conversacional", "compras", "¿Y en noviembre?", f"SELECT ({PI(NOV)}) AS compras", ["compras"], ["¿Cuánto compramos con factura en octubre de 2026?"]),
    ("conversacional", "ventas", "¿Y con Plin?",
     f"SELECT COALESCE(SUM(sp.amount), 0) AS plin FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Plin' AND {per('sp.paid_at', NOV)}", ["plin"], ["¿Cuánto se cobró con efectivo en noviembre de 2026?"]),
    ("conversacional", "pedidos", "Ahora solo los de Mesa.",
     f"SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Mesa' AND {per('ordered_at', OCT)}", ["pedidos"], ["¿Cuántos pedidos hubo en octubre de 2026?"]),
    ("conversacional", "caja", "¿Y el monto inicial total de esas sesiones?",
     f"SELECT COALESCE(SUM(initial_amount), 0) AS inicial FROM cash_session WHERE {per('opened_at', NOV)}", ["inicial"], ["¿Cuántas sesiones de caja hubo en noviembre de 2026?"]),
    ("conversacional", "inventario", "¿Y cuántas unidades fueron?",
     f"SELECT COALESCE(SUM(quantity), 0) AS unidades FROM inventory_movement WHERE movement_type = 'Shrinkage' AND {per('moved_at', Y26)}", ["unidades"], ["¿Cuántas mermas se registraron en 2026?"]),
    ("conversacional", "contabilidad", "¿Y en octubre de 2026?",
     f"SELECT ingresos FROM ({ER.format(d=OCT[0], h=OCT[1])}) x", ["ingresos"], ["¿Cuáles fueron los ingresos operativos de noviembre de 2026?"]),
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
    dsn = dotenv_values(base.SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (tipo, modulo, pregunta, sql, claves, historial) in enumerate(CASOS, start=1):
            cid = f"INT-{i:03d}"
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            rows = [[base.jsonable(v) for v in r] for r in cur.fetchall()]
            m = re.search(r"ORDER BY (\w+) DESC LIMIT (\d+)$", sql)
            if m:
                lim = int(m.group(2))
                probe = conn.execute(re.sub(r"LIMIT \d+$", f"LIMIT {lim + 1}", sql)).fetchall()
                idx = names.index(m.group(1))
                if len(probe) > lim and probe[lim][idx] == probe[lim - 1][idx]:
                    descartes.append((cid, "empate en la clave del LIMIT"))
                    continue
            if not rows or all(v in (None, 0, "0", "0.00") for r in rows for v in r):
                descartes.append((cid, "sin filas o solo ceros"))
                continue
            text = " ".join([*historial, pregunta])
            best = max(others, key=lambda o: SequenceMatcher(None, base.fold(text), base.fold(o[2])).ratio())
            sim = SequenceMatcher(None, base.fold(text), base.fold(best[2])).ratio()
            jac = max(len(base.words(text) & base.words(o[2])) / max(1, len(base.words(text) | base.words(o[2]))) for o in others)
            control.append(f"{cid}\tsim={sim:.2f}\tjaccard={jac:.2f}\tmas_parecida={best[0]}:{best[1]}")
            if sim > base.SIM_MAX or jac > base.JACCARD_MAX:
                descartes.append((cid, f"contaminación (sim {sim:.2f}, jaccard {jac:.2f}, {best[0]}:{best[1]})"))
                continue
            refvals = {k: rows[0][names.index(k)] for k in claves if k in names and len(rows) == 1}
            casos.append({"id": cid, "tipo": tipo, "modulo": modulo, "pregunta": pregunta, "historial": historial,
                          "sql_referencia": sql, "columnas": names, "filas": rows, "claves": refvals, "particion": "reservado"})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    meta = {"proposito": "reservado de la optimización integral sin entrenamiento", "bd": {"now": ident[0], "read_only": ident[1]},
            "total": len(casos), "descartes": descartes, "fecha_referencia_lima": "2026-11-26"}
    (HERE / "control_contaminacion.txt").write_text("\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n",
                                                    encoding="utf-8")
    entrada = {"descripcion": "Reservado de la optimización integral; sin referencias.",
               "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["tipo"], "pregunta": c["pregunta"],
                          "historial": c["historial"]} for c in casos]}
    (HERE / "entrada_reservado.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
    refs = HERE / "referencias_reservado.json"
    refs.write_text(json.dumps(casos, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "SELLO.sha256").write_text(f"{hashlib.sha256(refs.read_bytes()).hexdigest()}  referencias_reservado.json\n", encoding="utf-8")
    print("reservado", len(casos), dict(__import__("collections").Counter(c["tipo"] for c in casos)))
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
