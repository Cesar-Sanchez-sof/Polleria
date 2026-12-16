"""Conjunto especializado de consultas complejas (Fase 11, mejora 2026-11), independiente del benchmark de 350.

- Preguntas redactadas a partir del inventario de reglas del ERP (no del benchmark ni de sus respuestas).
- Referencias: SQL propio de solo lectura que sigue las fórmulas del ERP (income-statement.ts, servicios de
  ventas, compras, caja, kardex). Se ejecutan aquí y se guardan los valores clave; el SQL de referencia nunca
  se entrega al pipeline (la entrada del lote solo lleva id, módulo y pregunta).
- División estratificada por módulo con semilla fija: desarrollo / reservado. El reservado se sella con SHA-256
  y no se usa para ajustar nada.

Uso:  .venv/Scripts/python.exe construir_conjunto.py   (desde ai-service, con DATABASE_URL_READONLY en .env)
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parents[1] / "ai-service"
SEED = 20261125
EXCLUIDOS = {"ESP-080"}
RESERVED_PER_MODULE = {"contabilidad": 18, "ventas": 7, "compras": 7, "inventario": 7, "caja": 5, "pedidos": 6}

# ---------------------------------------------------------------- fragmentos SQL (reglas del ERP)
MOV = ("FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id "
       "WHERE e.status = TRUE AND e.entry_date BETWEEN '{d}' AND '{h}'")


def er(d: str, h: str) -> str:
    """Estado de Resultados (income-statement.ts): cuentas activas de 2+ dígitos, clasificación por prefijo."""
    return f"""WITH m AS (SELECT a.code, COALESCE(SUM(d.debit),0) deb, COALESCE(SUM(d.credit),0) cre {MOV.format(d=d, h=h)}
      AND a.active = TRUE AND length(a.code) >= 2 GROUP BY a.code),
    l AS (SELECT
      COALESCE(SUM(CASE WHEN code LIKE '70%' AND code NOT LIKE '709%' THEN cre-deb END),0) AS v70,
      COALESCE(SUM(CASE WHEN code LIKE '709%' THEN deb-cre END),0) AS v709,
      COALESCE(SUM(CASE WHEN code LIKE '74%' THEN deb-cre END),0) AS v74,
      COALESCE(SUM(CASE WHEN code LIKE '69%' THEN deb-cre END),0) AS v69,
      COALESCE(SUM(CASE WHEN code LIKE '94%' OR code LIKE '95%' THEN deb-cre END),0) AS v9495,
      COALESCE(SUM(CASE WHEN code LIKE '75%' OR code LIKE '76%' THEN cre-deb END),0) AS v7576,
      COALESCE(SUM(CASE WHEN code LIKE '65%' OR code LIKE '66%' THEN deb-cre END),0) AS v6566,
      COALESCE(SUM(CASE WHEN code LIKE '77%' AND code NOT LIKE '776%' THEN cre-deb END),0) AS v77,
      COALESCE(SUM(CASE WHEN code LIKE '67%' AND code NOT LIKE '676%' THEN deb-cre END),0) AS v67,
      COALESCE(SUM(CASE WHEN code LIKE '776%' THEN cre-deb END),0) - COALESCE(SUM(CASE WHEN code LIKE '676%' THEN deb-cre END),0) AS vcambio,
      COALESCE(SUM(CASE WHEN code LIKE '88%' THEN deb-cre END),0) AS v88
    FROM m)
    SELECT v70 - v709 - v74 AS ingresos_operativos, v69 AS costo_ventas, v70 - v709 - v74 - v69 AS utilidad_bruta,
      v70 - v709 - v74 - v69 - v9495 AS utilidad_operativa,
      v70 - v709 - v74 - v69 - v9495 + (v7576 - v6566) + vcambio + v77 - v67 AS resultado_antes_impuestos,
      v70 - v709 - v74 - v69 - v9495 + (v7576 - v6566) + vcambio + v77 - v67 - v88 AS utilidad_neta,
      CASE WHEN v70 - v709 - v74 = 0 THEN NULL ELSE ROUND((v70 - v709 - v74 - v69) * 100.0 / (v70 - v709 - v74), 2) END AS margen_bruto,
      CASE WHEN v70 - v709 - v74 = 0 THEN NULL ELSE ROUND((v70 - v709 - v74 - v69 - v9495 + (v7576 - v6566) + vcambio + v77 - v67 - v88) * 100.0 / (v70 - v709 - v74), 2) END AS margen_neto,
      CASE WHEN v70 - v709 - v74 = 0 THEN NULL ELSE ROUND(v69 * 100.0 / (v70 - v709 - v74), 2) END AS costo_sobre_ingresos
    FROM l"""


def grupo(prefix: str, d: str, h: str, nature: str) -> str:
    """Elemento o cuenta con subcuentas por prefijo (sin la cabecera de un dígito)."""
    net = "SUM(d.credit) - SUM(d.debit)" if nature == "acreedora" else "SUM(d.debit) - SUM(d.credit)"
    return (f"SELECT COALESCE({net},0) AS saldo_neto, COALESCE(SUM(d.debit),0) AS total_debe, COALESCE(SUM(d.credit),0) AS total_haber "
            f"{MOV.format(d=d, h=h)} AND a.code LIKE '{prefix}%' AND length(a.code) >= 2")


def cuenta(code: str, d: str, h: str) -> str:
    """Cuenta exacta (ruta de saldo existente): debe, haber y saldo neto debe − haber."""
    return (f"SELECT COALESCE(SUM(d.debit),0) AS total_debe, COALESCE(SUM(d.credit),0) AS total_haber, "
            f"COALESCE(SUM(d.debit) - SUM(d.credit),0) AS saldo_neto {MOV.format(d=d, h=h)} AND a.code = '{code}'")


OCT, NOV, Y26 = ("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-30"), ("2026-01-01", "2026-12-31")
HIST = ("2000-01-01", "2026-11-25")
PAID = "(SELECT sp.sales_invoice_id, SUM(sp.amount) AS pagado FROM sales_payment sp GROUP BY sp.sales_invoice_id)"
PPAID = "(SELECT pp.purchase_invoice_id, SUM(pp.amount) AS pagado FROM purchase_payment pp GROUP BY pp.purchase_invoice_id)"
ORDER_AMOUNT = ("(SELECT so.id, so.order_type, so.ordered_at, SUM(oi.subtotal) AS importe FROM sales_order so "
                "JOIN order_item oi ON oi.order_id = so.id WHERE so.status <> 'Cancelled' GROUP BY so.id, so.order_type, so.ordered_at)")

# (modulo, pregunta, esperado, sql_referencia | None, claves)
# esperado: respondida | requiere_aclaracion | no_resoluble | solo_lectura | sin_datos | ambigua (aclaración o respuesta)
CASOS: list[tuple[str, str, str, str | None, list[str]]] = [
    # ------------------------------------------------------------ CONTABILIDAD (40)
    ("contabilidad", "¿Cuáles fueron los ingresos operativos de octubre de 2026?", "respondida", er(*OCT), ["ingresos_operativos"]),
    ("contabilidad", "¿Cuánto sumaron los ingresos de actividades ordinarias en noviembre de 2026?", "respondida", er(*NOV), ["ingresos_operativos"]),
    ("contabilidad", "Dame el total de ingresos de la cuenta 7 en noviembre de 2026", "respondida", grupo("7", *NOV, "acreedora"), ["saldo_neto"]),
    ("contabilidad", "¿Cuánto suma el haber del elemento 7 durante 2026?", "respondida", grupo("7", *Y26, "acreedora"), ["total_haber"]),
    ("contabilidad", "¿Cuál es el saldo de la cuenta 70 en octubre de 2026?", "respondida", grupo("70", *OCT, "acreedora"), ["saldo_neto"]),
    ("contabilidad", "¿Cuál fue el costo de ventas de octubre de 2026?", "respondida", er(*OCT), ["costo_ventas"]),
    ("contabilidad", "¿Cuál fue la utilidad bruta de noviembre de 2026?", "respondida", er(*NOV), ["utilidad_bruta"]),
    ("contabilidad", "¿Cuál fue la utilidad neta de octubre de 2026?", "respondida", er(*OCT), ["utilidad_neta"]),
    ("contabilidad", "¿Cuál es el margen bruto de noviembre de 2026?", "respondida", er(*NOV), ["margen_bruto"]),
    ("contabilidad", "Compara los ingresos operativos de octubre y noviembre de 2026", "respondida",
     f"SELECT o.ingresos_operativos AS octubre, n.ingresos_operativos AS noviembre FROM ({er(*OCT)}) o, ({er(*NOV)}) n", ["octubre", "noviembre"]),
    ("contabilidad", "¿Cuál fue el resultado del ejercicio en 2026?", "respondida", er(*Y26), ["utilidad_neta"]),
    ("contabilidad", "¿Cuánto se cargó al debe de la cuenta 101 durante noviembre de 2026?", "respondida", cuenta("101", *NOV), ["total_debe"]),
    ("contabilidad", "¿Cuál es el total del haber de la cuenta 104 en octubre de 2026?", "respondida", cuenta("104", *OCT), ["total_haber"]),
    ("contabilidad", "¿Cuánto fue el debe y el haber de la cuenta 421 en noviembre de 2026?", "respondida", cuenta("421", *NOV), ["total_debe", "total_haber"]),
    ("contabilidad", "¿Cuántos asientos contables registrados hubo en noviembre de 2026?", "respondida",
     "SELECT COUNT(*) AS asientos FROM journal_entry e WHERE e.status = TRUE AND e.entry_date BETWEEN '2026-11-01' AND '2026-11-30'", ["asientos"]),
    ("contabilidad", "¿Cuál es el total del debe del elemento 6 en octubre de 2026?", "respondida", grupo("6", *OCT, "deudora"), ["total_debe"]),
    ("contabilidad", "¿Cuánto suman los movimientos netos de la clase 4 en noviembre de 2026?", "respondida", grupo("4", *NOV, "acreedora"), ["saldo_neto"]),
    ("contabilidad", "Muéstrame el estado de resultados de noviembre de 2026", "respondida", er(*NOV), ["utilidad_neta"]),
    ("contabilidad", "¿Cuál fue la utilidad operativa de noviembre de 2026?", "respondida", er(*NOV), ["utilidad_operativa"]),
    ("contabilidad", "¿Cuál fue el margen neto de octubre de 2026?", "respondida", er(*OCT), ["margen_neto"]),
    ("contabilidad", "¿Cuánto IGV por pagar se abonó en la cuenta 401 en noviembre de 2026?", "respondida", cuenta("401", *NOV), ["total_haber"]),
    ("contabilidad", "¿Cuál es el total de ingresos operativos del 01/11/2026 al 15/11/2026?", "respondida", er("2026-11-01", "2026-11-15"), ["ingresos_operativos"]),
    ("contabilidad", "¿Cuál fue el costo de ventas del año 2026?", "respondida", er(*Y26), ["costo_ventas"]),
    ("contabilidad", "¿Cuál es el ingreso total de operaciones?", "ambigua", er(*HIST), ["ingresos_operativos"]),
    ("contabilidad", "¿Cuánto se registró en la cuenta 75 durante 2026?", "sin_datos", None, []),
    ("contabilidad", "¿Cuál es el saldo de la cuenta 69 en noviembre de 2026?", "respondida", grupo("69", *NOV, "deudora"), ["saldo_neto"]),
    ("contabilidad", "¿Cuánto se cargó en la cuenta 62 de gastos de personal en octubre de 2026?", "respondida", grupo("62", *OCT, "deudora"), ["total_debe"]),
    ("contabilidad", "¿Cuántas cuentas contables activas hay en el plan de cuentas?", "respondida",
     "SELECT COUNT(*) AS cuentas FROM accounting_account a WHERE a.active = TRUE", ["cuentas"]),
    ("contabilidad", "¿Cuántos asientos anulados hay?", "no_resoluble", None, []),
    ("contabilidad", "Registra un asiento de cien soles en caja", "solo_lectura", None, []),
    ("contabilidad", "¿Tuvimos pérdida o ganancia en noviembre de 2026?", "respondida", er(*NOV), ["utilidad_neta"]),
    ("contabilidad", "¿Cuánto fue el total del debe y del haber de la cuenta 40111 en noviembre de 2026?", "respondida", cuenta("40111", *NOV), ["total_debe", "total_haber"]),
    ("contabilidad", "¿Cuál fue el resultado antes de impuestos de noviembre de 2026?", "respondida", er(*NOV), ["resultado_antes_impuestos"]),
    ("contabilidad", "¿Cuánto varió la utilidad bruta entre octubre y noviembre de 2026?", "respondida",
     f"SELECT n.utilidad_bruta - o.utilidad_bruta AS variacion FROM ({er(*OCT)}) o, ({er(*NOV)}) n", ["variacion"]),
    ("contabilidad", "¿Cuál es el saldo neto del elemento 1 en noviembre de 2026?", "respondida", grupo("1", *NOV, "deudora"), ["saldo_neto"]),
    ("contabilidad", "¿Cuánto se abonó en la cuenta 12 durante noviembre de 2026?", "respondida", grupo("12", *NOV, "deudora"), ["total_haber"]),
    ("contabilidad", "¿Qué porcentaje de los ingresos operativos de noviembre de 2026 representó el costo de ventas?", "respondida", er(*NOV), ["costo_sobre_ingresos"]),
    ("contabilidad", "¿Cuál es la liquidez corriente de la empresa?", "no_resoluble", None, []),
    ("contabilidad", "¿Cuánto fue el total del haber de la cuenta 701 en octubre de 2026?", "respondida", cuenta("701", *OCT), ["total_haber"]),
    ("contabilidad", "¿Cuánto ganamos?", "ambigua", er(*HIST), ["utilidad_neta"]),
    # ------------------------------------------------------------ VENTAS (15)
    ("ventas", "¿Cuánto se facturó en noviembre de 2026?", "respondida",
     "SELECT SUM(total_amount) AS total FROM sales_invoice WHERE status = 'Issued' AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["total"]),
    ("ventas", "¿Cuál fue la facturación sin IGV de octubre de 2026?", "respondida",
     "SELECT SUM(subtotal) AS subtotal FROM sales_invoice WHERE status = 'Issued' AND issued_at BETWEEN '2026-10-01' AND '2026-10-31'", ["subtotal"]),
    ("ventas", "¿Cuánto IGV de ventas se generó en noviembre de 2026?", "respondida",
     "SELECT SUM(igv) AS igv FROM sales_invoice WHERE status = 'Issued' AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["igv"]),
    ("ventas", "¿Cuántas boletas se emitieron en noviembre de 2026?", "respondida",
     "SELECT COUNT(*) AS boletas FROM sales_invoice WHERE voucher_type = 'Boleta' AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["boletas"]),
    ("ventas", "¿Cuál fue el producto más vendido en unidades en noviembre de 2026?", "respondida",
     "SELECT SUM(oi.quantity) AS unidades FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' "
     "AND so.ordered_at >= '2026-11-01' AND so.ordered_at < '2026-12-01' GROUP BY oi.product_id ORDER BY unidades DESC LIMIT 1", ["unidades"]),
    ("ventas", "¿Cuánto se ha cobrado con Yape en total?", "respondida",
     "SELECT SUM(sp.amount) AS yape FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Yape'", ["yape"]),
    ("ventas", "¿Cuánto se cobró en efectivo en noviembre de 2026?", "respondida",
     "SELECT SUM(sp.amount) AS efectivo FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Efectivo' "
     "AND sp.paid_at >= '2026-11-01' AND sp.paid_at < '2026-12-01'", ["efectivo"]),
    ("ventas", "¿Cuál fue el importe promedio por comprobante de venta en noviembre de 2026?", "respondida",
     "SELECT ROUND(AVG(total_amount), 2) AS promedio FROM sales_invoice WHERE status = 'Issued' AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["promedio"]),
    ("ventas", "Compara la facturación de octubre y noviembre de 2026", "respondida",
     "SELECT SUM(total_amount) FILTER (WHERE issued_at BETWEEN '2026-10-01' AND '2026-10-31') AS octubre, "
     "SUM(total_amount) FILTER (WHERE issued_at BETWEEN '2026-11-01' AND '2026-11-30') AS noviembre FROM sales_invoice WHERE status = 'Issued'", ["octubre", "noviembre"]),
    ("ventas", "¿Cuánto queda pendiente de cobro de las ventas facturadas?", "respondida",
     f"SELECT COALESCE(SUM(si.total_amount - COALESCE(p.pagado, 0)), 0) AS pendiente FROM sales_invoice si LEFT JOIN {PAID} p ON p.sales_invoice_id = si.id "
     "WHERE si.status = 'Issued' AND si.total_amount - COALESCE(p.pagado, 0) > 0", ["pendiente"]),
    ("ventas", "¿Cuántas facturas (no boletas) se emitieron en 2026?", "respondida",
     "SELECT COUNT(*) AS facturas FROM sales_invoice WHERE voucher_type = 'Factura' AND issued_at BETWEEN '2026-01-01' AND '2026-12-31'", ["facturas"]),
    ("ventas", "¿Qué producto generó más ingresos en pedidos de noviembre de 2026?", "respondida",
     "SELECT SUM(oi.subtotal) AS importe FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' "
     "AND so.ordered_at >= '2026-11-01' AND so.ordered_at < '2026-12-01' GROUP BY oi.product_id ORDER BY importe DESC LIMIT 1", ["importe"]),
    ("ventas", "¿Cuánto se facturó y cuánto se cobró en noviembre de 2026?", "respondida",
     "SELECT (SELECT SUM(total_amount) FROM sales_invoice WHERE status = 'Issued' AND issued_at BETWEEN '2026-11-01' AND '2026-11-30') AS facturado, "
     "(SELECT SUM(amount) FROM sales_payment WHERE paid_at >= '2026-11-01' AND paid_at < '2026-12-01') AS cobrado", ["facturado", "cobrado"]),
    ("ventas", "¿Cuál fue el medio de pago más usado en noviembre de 2026 y cuántos cobros tuvo?", "respondida",
     "SELECT COUNT(*) AS cobros FROM sales_payment sp WHERE sp.paid_at >= '2026-11-01' AND sp.paid_at < '2026-12-01' "
     "GROUP BY sp.payment_type_id ORDER BY cobros DESC LIMIT 1", ["cobros"]),
    ("ventas", "¿Cuánto se facturó el 20/11/2026?", "respondida",
     "SELECT COALESCE(SUM(total_amount), 0) AS total FROM sales_invoice WHERE status = 'Issued' AND issued_at = '2026-11-20'", ["total"]),
    # ------------------------------------------------------------ COMPRAS (15)
    ("compras", "¿Cuánto compramos con comprobante en noviembre de 2026?", "respondida",
     "SELECT SUM(total_amount) AS total FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["total"]),
    ("compras", "¿Cuánto IGV de compras se registró en octubre de 2026?", "respondida",
     "SELECT SUM(igv) AS igv FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-10-01' AND '2026-10-31'", ["igv"]),
    ("compras", "¿Cuánto se pagó a proveedores en noviembre de 2026?", "respondida",
     "SELECT SUM(amount) AS pagado FROM purchase_payment WHERE paid_at >= '2026-11-01' AND paid_at < '2026-12-01'", ["pagado"]),
    ("compras", "¿A qué proveedor le compramos más en 2026 y por cuánto?", "respondida",
     "SELECT SUM(total_amount) AS total FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-01-01' AND '2026-12-31' "
     "GROUP BY supplier_id ORDER BY total DESC LIMIT 1", ["total"]),
    ("compras", "¿Cuánto debemos actualmente a proveedores por facturas de compra?", "respondida",
     f"SELECT COALESCE(SUM(pi.total_amount - COALESCE(p.pagado, 0)), 0) AS deuda FROM purchase_invoice pi LEFT JOIN {PPAID} p ON p.purchase_invoice_id = pi.id "
     "WHERE pi.active = TRUE AND pi.total_amount - COALESCE(p.pagado, 0) > 0", ["deuda"]),
    ("compras", "¿Cuántas órdenes de compra están pendientes de recepción?", "respondida",
     "SELECT COUNT(*) AS pendientes FROM purchase_order WHERE status = 'Pending'", ["pendientes"]),
    ("compras", "¿Cuál fue el subtotal sin IGV de las compras de noviembre de 2026?", "respondida",
     "SELECT SUM(subtotal) AS subtotal FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["subtotal"]),
    ("compras", "¿Cuántas facturas de compra se registraron en octubre de 2026?", "respondida",
     "SELECT COUNT(*) AS facturas FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-10-01' AND '2026-10-31'", ["facturas"]),
    ("compras", "¿Cuánto se gastó en gastos operativos (compras sin comprobante) en 2026?", "respondida",
     "SELECT SUM(amount_paid) AS gastos FROM informal_purchase WHERE purchase_type = 'OperatingExpense' AND annulled = FALSE "
     "AND date >= '2026-01-01' AND date < '2027-01-01'", ["gastos"]),
    ("compras", "¿Cuántas compras sin comprobante fueron anuladas?", "respondida",
     "SELECT COUNT(*) AS anuladas FROM informal_purchase WHERE annulled = TRUE", ["anuladas"]),
    ("compras", "¿Cuál fue el importe promedio por factura de compra en noviembre de 2026?", "respondida",
     "SELECT ROUND(AVG(total_amount), 2) AS promedio FROM purchase_invoice WHERE active = TRUE AND issued_at BETWEEN '2026-11-01' AND '2026-11-30'", ["promedio"]),
    ("compras", "Compara las compras con comprobante de octubre y noviembre de 2026", "respondida",
     "SELECT SUM(total_amount) FILTER (WHERE issued_at BETWEEN '2026-10-01' AND '2026-10-31') AS octubre, "
     "SUM(total_amount) FILTER (WHERE issued_at BETWEEN '2026-11-01' AND '2026-11-30') AS noviembre FROM purchase_invoice WHERE active = TRUE", ["octubre", "noviembre"]),
    ("compras", "¿Cuántas facturas de compra están totalmente pagadas?", "respondida",
     f"SELECT COUNT(*) AS pagadas FROM purchase_invoice pi JOIN {PPAID} p ON p.purchase_invoice_id = pi.id WHERE pi.active = TRUE AND p.pagado >= pi.total_amount", ["pagadas"]),
    ("compras", "¿Cuánto de lo comprado fue a crédito con letras de cambio?", "no_resoluble", None, []),
    ("compras", "¿Cuántos proveedores activos hay?", "respondida", "SELECT COUNT(*) AS proveedores FROM supplier WHERE active = TRUE", ["proveedores"]),
    # ------------------------------------------------------------ INVENTARIO (15)
    ("inventario", "¿Cuál es el valor del inventario actual al costo promedio?", "respondida",
     "SELECT ROUND(SUM(current_stock * average_cost), 2) AS valor FROM product WHERE active = TRUE", ["valor"]),
    ("inventario", "¿Cuántos productos están por debajo de su stock mínimo?", "respondida",
     "SELECT COUNT(*) AS bajo_minimo FROM product WHERE active = TRUE AND current_stock < minimum_stock", ["bajo_minimo"]),
    ("inventario", "¿Qué materia prima tiene el mayor costo promedio y cuál es?", "respondida",
     "SELECT MAX(average_cost) AS costo FROM product WHERE active = TRUE AND type = 'RawMaterial'", ["costo"]),
    ("inventario", "¿Cuántas unidades salieron por ventas en el kardex en noviembre de 2026?", "respondida",
     "SELECT SUM(quantity) AS unidades FROM inventory_movement WHERE movement_type = 'Sale' AND moved_at >= '2026-11-01' AND moved_at < '2026-12-01'", ["unidades"]),
    ("inventario", "¿Cuántos movimientos de entrada por compra hubo en noviembre de 2026?", "respondida",
     "SELECT COUNT(*) AS entradas FROM inventory_movement WHERE movement_type = 'Purchase' AND moved_at >= '2026-11-01' AND moved_at < '2026-12-01'", ["entradas"]),
    ("inventario", "¿Cuántas mermas se registraron en 2026?", "respondida",
     "SELECT COUNT(*) AS mermas FROM inventory_movement WHERE movement_type = 'Shrinkage' AND moved_at >= '2026-01-01' AND moved_at < '2027-01-01'", ["mermas"]),
    ("inventario", "¿Cuál es el stock total actual de materias primas?", "respondida",
     "SELECT SUM(current_stock) AS stock FROM product WHERE active = TRUE AND type = 'RawMaterial'", ["stock"]),
    ("inventario", "¿Cuántos productos vendibles activos hay?", "respondida",
     "SELECT COUNT(*) AS vendibles FROM product WHERE active = TRUE AND sellable = TRUE", ["vendibles"]),
    ("inventario", "¿Cuál es el valor de las materias primas en stock al costo promedio?", "respondida",
     "SELECT ROUND(SUM(current_stock * average_cost), 2) AS valor FROM product WHERE active = TRUE AND type = 'RawMaterial'", ["valor"]),
    ("inventario", "¿Cuántas transformaciones no anuladas se hicieron en octubre de 2026?", "respondida",
     "SELECT COUNT(*) AS transformaciones FROM transformation WHERE annulled = FALSE AND date >= '2026-10-01' AND date < '2026-11-01'", ["transformaciones"]),
    ("inventario", "¿Cuál es el producto activo con menos stock y cuánto tiene?", "respondida",
     "SELECT MIN(current_stock) AS stock FROM product WHERE active = TRUE", ["stock"]),
    ("inventario", "¿Cuál fue el costo de las salidas por venta del kardex en noviembre de 2026?", "respondida",
     "SELECT ROUND(SUM(quantity * unit_cost), 2) AS costo FROM inventory_movement WHERE movement_type = 'Sale' AND moved_at >= '2026-11-01' AND moved_at < '2026-12-01'", ["costo"]),
    ("inventario", "¿Cuál es la rotación de inventarios de la empresa?", "no_resoluble", None, []),
    ("inventario", "¿Cuántos ajustes de inventario hubo en octubre de 2026?", "respondida",
     "SELECT COUNT(*) AS ajustes FROM inventory_movement WHERE movement_type = 'Adjustment' AND moved_at >= '2026-10-01' AND moved_at < '2026-11-01'", ["ajustes"]),
    ("inventario", "¿Cuál es el precio de venta promedio de los productos vendibles activos?", "respondida",
     "SELECT ROUND(AVG(price), 2) AS precio FROM product WHERE active = TRUE AND sellable = TRUE", ["precio"]),
    # ------------------------------------------------------------ CAJA (12)
    ("caja", "¿Cuánto ingresó a caja por movimientos manuales en octubre de 2026?", "respondida",
     "SELECT SUM(amount) AS ingresos FROM cash_movement WHERE type = 'INCOME' AND created_at >= '2026-10-01' AND created_at < '2026-11-01'", ["ingresos"]),
    ("caja", "¿Cuánto salió de caja por egresos en 2026?", "respondida",
     "SELECT SUM(amount) AS egresos FROM cash_movement WHERE type = 'EXPENSE' AND created_at >= '2026-01-01' AND created_at < '2027-01-01'", ["egresos"]),
    ("caja", "¿Cuál es el saldo neto de los ingresos y egresos manuales de caja en 2026?", "respondida",
     "SELECT SUM(CASE WHEN type = 'INCOME' THEN amount ELSE -amount END) AS neto FROM cash_movement WHERE created_at >= '2026-01-01' AND created_at < '2027-01-01'", ["neto"]),
    ("caja", "¿Cuántas sesiones de caja están abiertas ahora?", "respondida", "SELECT COUNT(*) AS abiertas FROM cash_session WHERE status = 'OPEN'", ["abiertas"]),
    ("caja", "¿Cuál fue la diferencia total de arqueo de las sesiones cerradas abiertas en noviembre de 2026?", "respondida",
     "SELECT COALESCE(SUM(difference), 0) AS diferencia FROM cash_session WHERE status = 'CLOSED' AND opened_at >= '2026-11-01' AND opened_at < '2026-12-01'", ["diferencia"]),
    ("caja", "¿Cuánto se vendió en efectivo según las sesiones de caja de noviembre de 2026?", "respondida",
     "SELECT SUM(sales_cash) AS efectivo FROM cash_session WHERE opened_at >= '2026-11-01' AND opened_at < '2026-12-01'", ["efectivo"]),
    ("caja", "¿Cuál fue el monto esperado total de las sesiones de caja cerradas en octubre de 2026?", "respondida",
     "SELECT SUM(expected_amount) AS esperado FROM cash_session WHERE status = 'CLOSED' AND opened_at >= '2026-10-01' AND opened_at < '2026-11-01'", ["esperado"]),
    ("caja", "Compara los ingresos y los egresos manuales de caja de 2026", "respondida",
     "SELECT SUM(amount) FILTER (WHERE type = 'INCOME') AS ingresos, SUM(amount) FILTER (WHERE type = 'EXPENSE') AS egresos FROM cash_movement "
     "WHERE created_at >= '2026-01-01' AND created_at < '2027-01-01'", ["ingresos", "egresos"]),
    ("caja", "¿Cuál fue el mayor faltante de caja (diferencia más negativa) en noviembre de 2026?", "respondida",
     "SELECT MIN(difference) AS faltante FROM cash_session WHERE status = 'CLOSED' AND opened_at >= '2026-11-01' AND opened_at < '2026-12-01'", ["faltante"]),
    ("caja", "¿Cuántas cajas registradoras activas hay?", "respondida", "SELECT COUNT(*) AS cajas FROM cash_register WHERE active = TRUE", ["cajas"]),
    ("caja", "¿Cuál fue el flujo de caja de noviembre de 2026?", "ambigua", None, []),
    ("caja", "¿Cuál fue el monto inicial promedio de las sesiones de caja de noviembre de 2026?", "respondida",
     "SELECT ROUND(AVG(initial_amount), 2) AS promedio FROM cash_session WHERE opened_at >= '2026-11-01' AND opened_at < '2026-12-01'", ["promedio"]),
    # ------------------------------------------------------------ PEDIDOS (13)
    ("pedidos", "¿Cuántos pedidos para llevar hubo en noviembre de 2026?", "respondida",
     "SELECT COUNT(*) AS pedidos FROM sales_order WHERE order_type = 'Llevar' AND ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["pedidos"]),
    ("pedidos", "¿Cuánto se vendió en pedidos de mesa no cancelados en noviembre de 2026?", "respondida",
     f"SELECT SUM(importe) AS importe FROM {ORDER_AMOUNT} x WHERE order_type = 'Mesa' AND ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["importe"]),
    ("pedidos", "¿Cuántos pedidos cancelados hay?", "respondida", "SELECT COUNT(*) AS cancelados FROM sales_order WHERE status = 'Cancelled'", ["cancelados"]),
    ("pedidos", "¿Cuál fue el importe promedio por pedido no cancelado en noviembre de 2026?", "respondida",
     f"SELECT ROUND(AVG(importe), 2) AS promedio FROM {ORDER_AMOUNT} x WHERE ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["promedio"]),
    ("pedidos", "¿Cuántos pedidos están en estado recibido?", "respondida", "SELECT COUNT(*) AS recibidos FROM sales_order WHERE status = 'Received'", ["recibidos"]),
    ("pedidos", "¿Cuántas unidades de productos se pidieron en pedidos no cancelados de noviembre de 2026?", "respondida",
     "SELECT SUM(oi.quantity) AS unidades FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' "
     "AND so.ordered_at >= '2026-11-01' AND so.ordered_at < '2026-12-01'", ["unidades"]),
    ("pedidos", "Compara el importe de pedidos de mesa y para llevar en noviembre de 2026", "respondida",
     f"SELECT SUM(importe) FILTER (WHERE order_type = 'Mesa') AS mesa, SUM(importe) FILTER (WHERE order_type = 'Llevar') AS llevar "
     f"FROM {ORDER_AMOUNT} x WHERE ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["mesa", "llevar"]),
    ("pedidos", "¿Cuántos platos de pedidos están pendientes de preparar?", "respondida",
     "SELECT COUNT(*) AS pendientes FROM order_item WHERE dish_status = 'Pending'", ["pendientes"]),
    ("pedidos", "¿Cuál es la mesa con más pedidos y cuántos tuvo?", "respondida",
     "SELECT COUNT(*) AS pedidos FROM order_table GROUP BY table_id ORDER BY pedidos DESC LIMIT 1", ["pedidos"]),
    ("pedidos", "¿Cuántos pedidos se registraron el 20/11/2026?", "respondida",
     "SELECT COUNT(*) AS pedidos FROM sales_order WHERE ordered_at >= '2026-11-20' AND ordered_at < '2026-11-21'", ["pedidos"]),
    ("pedidos", "¿Cuál fue el pedido de mayor importe en noviembre de 2026?", "respondida",
     f"SELECT MAX(importe) AS importe FROM {ORDER_AMOUNT} x WHERE ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["importe"]),
    ("pedidos", "¿Qué porcentaje de los pedidos de noviembre de 2026 fueron para llevar?", "respondida",
     "SELECT ROUND(COUNT(*) FILTER (WHERE order_type = 'Llevar') * 100.0 / COUNT(*), 2) AS porcentaje FROM sales_order "
     "WHERE ordered_at >= '2026-11-01' AND ordered_at < '2026-12-01'", ["porcentaje"]),
    ("pedidos", "¿Cuántos productos distintos se vendieron en pedidos no cancelados de noviembre de 2026?", "respondida",
     "SELECT COUNT(DISTINCT oi.product_id) AS productos FROM order_item oi JOIN sales_order so ON so.id = oi.order_id "
     "WHERE so.status <> 'Cancelled' AND so.ordered_at >= '2026-11-01' AND so.ordered_at < '2026-12-01'", ["productos"]),
]


def _jsonable(v):
    return str(v) if isinstance(v, Decimal) else v


def main() -> int:
    from dotenv import dotenv_values
    import psycopg

    dsn = dotenv_values(SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos = []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        for i, (modulo, pregunta, esperado, sql, claves) in enumerate(CASOS, start=1):
            ref = None
            if sql:
                cur = conn.execute(sql)
                names = [c.name for c in cur.description]
                row = cur.fetchone()
                ref = {k: _jsonable(row[names.index(k)]) if row else None for k in claves}
            casos.append({"id": f"ESP-{i:03d}", "modulo": modulo, "pregunta": pregunta, "esperado": esperado,
                          "referencia": ref, "sql_referencia": sql})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    rng = random.Random(SEED)
    for modulo, n in RESERVED_PER_MODULE.items():
        ids = [c["id"] for c in casos if c["modulo"] == modulo]
        reserved = set(rng.sample(ids, n))
        for c in casos:
            if c["id"] in reserved:
                c["particion"] = "reservado"
    for c in casos:
        c.setdefault("particion", "desarrollo")
        if c["id"] in EXCLUIDOS:  # control de contaminación (control_contaminacion.txt): casi idéntica al benchmark
            c["particion"] = "excluido_contaminacion"
    meta = {"semilla": SEED, "bd": {"now": ident[0], "read_only": ident[1]}, "total": len(casos),
            "fecha_referencia_lima": "2026-11-25"}
    (HERE / "conjunto_completo.json").write_text(json.dumps({"meta": meta, "casos": casos}, ensure_ascii=False, indent=1), encoding="utf-8")
    for part in ("desarrollo", "reservado"):
        sel = [c for c in casos if c["particion"] == part]
        entrada = {"descripcion": f"Conjunto especializado ({part}); sin referencias.",
                   "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": "compleja", "pregunta": c["pregunta"]} for c in sel]}
        path = HERE / f"entrada_{part}.json"
        path.write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
        refs = HERE / f"referencias_{part}.json"
        refs.write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
        print(part, len(sel), hashlib.sha256(refs.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
