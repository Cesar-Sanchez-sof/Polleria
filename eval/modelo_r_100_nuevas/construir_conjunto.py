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
    templates = {
        "ventas": [
            ("base_imponible", "¿Qué base imponible se emitió en comprobantes de venta durante {month} de 2026?", "SELECT COALESCE(SUM(si.subtotal),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("igv_emitido", "Suma el IGV de las ventas documentadas en {month} de 2026.", "SELECT COALESCE(SUM(si.igv),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("promedio_cobros", "¿De cuánto fue, en promedio, cada abono recibido por ventas en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(sp.amount),2),0) AS valor FROM sales_payment sp WHERE {sp}"),
            ("pedidos_pagados", "Cuenta los pedidos cerrados con comprobante emitido y saldo totalmente cancelado en {month} de 2026.", "SELECT COUNT(DISTINCT so.id) AS valor FROM sales_order so JOIN sales_invoice si ON si.order_id=so.id WHERE so.status='Closed' AND {so} AND si.status='Issued' AND (SELECT COALESCE(SUM(sp.amount),0) FROM sales_payment sp WHERE sp.sales_invoice_id=si.id)>=si.total_amount"),
            ("promedio_factura", "Halla el ticket medio de las facturas emitidas en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(si.total_amount),2),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.voucher_type='Factura' AND {si}"),
            ("cantidad_comprobantes", "¿Cuántos documentos de venta se emitieron en {month} de 2026?", "SELECT COUNT(*) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("venta_bruta", "¿A cuánto ascendió el importe bruto facturado en {month} de 2026?", "SELECT COALESCE(SUM(si.total_amount),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("numero_cobros", "Indica cuántas operaciones de cobro se registraron en {month} de 2026.", "SELECT COUNT(*) AS valor FROM sales_payment sp WHERE {sp}"),
            ("importe_cobrado", "¿Qué monto total ingresó por pagos de clientes durante {month} de 2026?", "SELECT COALESCE(SUM(sp.amount),0) AS valor FROM sales_payment sp WHERE {sp}"),
            ("base_media", "Calcula la base imponible promedio por comprobante de venta emitido en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(si.subtotal),2),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("factura_mayor", "¿Cuál fue el valor más alto de una factura emitida en {month} de 2026?", "SELECT COALESCE(MAX(si.total_amount),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.voucher_type='Factura' AND {si}"),
            ("factura_menor", "¿Cuál fue el importe más bajo entre las facturas emitidas en {month} de 2026?", "SELECT COALESCE(MIN(si.total_amount),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.voucher_type='Factura' AND {si}"),
            ("clientes_facturados", "¿A cuántos clientes diferentes se les emitió un comprobante en {month} de 2026?", "SELECT COUNT(DISTINCT si.customer_id) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si}"),
            ("sin_abonos", "Cuenta los comprobantes emitidos en {month} de 2026 que no recibieron ningún pago.", "SELECT COUNT(*) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si} AND NOT EXISTS (SELECT 1 FROM sales_payment sp WHERE sp.sales_invoice_id=si.id)"),
            ("ventas_pedidos_cerrados", "¿Qué importe suman las ventas de pedidos ya cerrados en {month} de 2026?", "SELECT COALESCE(SUM(si.total_amount),0) AS valor FROM sales_invoice si JOIN sales_order so ON so.id=si.order_id WHERE si.status='Issued' AND so.status='Closed' AND {si}"),
            ("ventas_con_caja", "Totaliza los comprobantes emitidos que quedaron asociados a una sesión de caja en {month} de 2026.", "SELECT COALESCE(SUM(si.total_amount),0) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.cash_session_id IS NOT NULL AND {si}"),
            ("pedidos_con_comprobante", "¿Cuántos pedidos cerrados tuvieron al menos un comprobante emitido en {month} de 2026?", "SELECT COUNT(DISTINCT so.id) AS valor FROM sales_order so JOIN sales_invoice si ON si.order_id=so.id WHERE so.status='Closed' AND si.status='Issued' AND {so}"),
            ("saldo_pendiente", "¿Cuántos comprobantes de venta emitidos en {month} de 2026 conservaban saldo por cobrar?", "SELECT COUNT(*) AS valor FROM sales_invoice si WHERE si.status='Issued' AND {si} AND (SELECT COALESCE(SUM(sp.amount),0) FROM sales_payment sp WHERE sp.sales_invoice_id=si.id)<si.total_amount"),
            ("comprobantes_cancelados", "¿Cuántas facturas de venta quedaron cubiertas por completo con sus pagos en {month} de 2026?", "SELECT COUNT(*) AS valor FROM sales_invoice si WHERE si.status='Issued' AND si.voucher_type='Factura' AND {si} AND (SELECT COALESCE(SUM(sp.amount),0) FROM sales_payment sp WHERE sp.sales_invoice_id=si.id)>=si.total_amount"),
            ("cobros_pedidos_cerrados", "Promedia los pagos registrados para ventas cuyos pedidos ya estaban cerrados en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(sp.amount),2),0) AS valor FROM sales_payment sp JOIN sales_invoice si ON si.id=sp.sales_invoice_id JOIN sales_order so ON so.id=si.order_id WHERE so.status='Closed' AND si.status='Issued' AND {sp}"),
        ],
        "compras": [
            ("base_compras", "¿Qué base imponible tuvieron los comprobantes activos de compra en {month} de 2026?", "SELECT COALESCE(SUM(pi.subtotal),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("igv_promedio_compras", "En promedio, ¿cuánto IGV incluyó cada comprobante de compra vigente en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(pi.igv),2),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("pago_medio_proveedores", "¿Cuál fue el promedio desembolsado por pago a proveedor en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(pp.amount),2),0) AS valor FROM purchase_payment pp WHERE {pp}"),
            ("compras_informales_cantidad", "¿Cuántas adquisiciones sin comprobante y no anuladas se anotaron en {month} de 2026?", "SELECT COUNT(*) AS valor FROM informal_purchase ip WHERE ip.annulled=FALSE AND {ip}"),
            ("proveedores_distintos", "¿Cuántos proveedores distintos aparecen en compras vigentes de {month} de 2026?", "SELECT COUNT(DISTINCT pi.supplier_id) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("total_compras", "¿A cuánto ascendió el total de comprobantes activos de compra en {month} de 2026?", "SELECT COALESCE(SUM(pi.total_amount),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("cantidad_facturas_compra", "Cuenta los comprobantes de proveedor que seguían activos al cierre de {month} de 2026.", "SELECT COUNT(*) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("pagos_proveedores_total", "Suma los desembolsos hechos a proveedores durante {month} de 2026.", "SELECT COALESCE(SUM(pp.amount),0) AS valor FROM purchase_payment pp WHERE {pp}"),
            ("compras_informales_monto", "¿Cuánto se pagó por compras sin comprobante no anuladas en {month} de 2026?", "SELECT COALESCE(SUM(ip.amount_paid),0) AS valor FROM informal_purchase ip WHERE ip.annulled=FALSE AND {ip}"),
            ("ticket_informal", "Calcula el gasto promedio por adquisición informal no anulada de {month} de 2026.", "SELECT COALESCE(ROUND(AVG(ip.amount_paid),2),0) AS valor FROM informal_purchase ip WHERE ip.annulled=FALSE AND {ip}"),
            ("compras_sin_pago", "¿Cuántos comprobantes activos de compra no tenían pagos asociados en {month} de 2026?", "SELECT COUNT(*) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi} AND NOT EXISTS (SELECT 1 FROM purchase_payment pp WHERE pp.purchase_invoice_id=pi.id)"),
            ("saldo_proveedores", "Estima el saldo pendiente de las facturas de compra activas emitidas en {month} de 2026.", "SELECT COALESCE(SUM(pi.total_amount-(SELECT COALESCE(SUM(pp.amount),0) FROM purchase_payment pp WHERE pp.purchase_invoice_id=pi.id)),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("pagos_compras_mes", "¿Cuántas transacciones de pago a proveedores se procesaron en {month} de 2026?", "SELECT COUNT(*) AS valor FROM purchase_payment pp WHERE {pp}"),
            ("promedio_total_compras", "Promedia el valor consignado en facturas vigentes de proveedor que ingresaron en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(pi.total_amount),2),0) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("ordenes_facturadas", "¿En cuántas órdenes de compra se respaldaron las facturas activas registradas en {month} de 2026?", "SELECT COUNT(DISTINCT pi.purchase_order_id) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
            ("productos_compra_informal", "¿Cuántas compras informales no anuladas correspondieron a artículos de inventario en {month} de 2026?", "SELECT COUNT(*) AS valor FROM informal_purchase ip WHERE ip.annulled=FALSE AND ip.purchase_type='InventoryItem' AND {ip}"),
            ("comprobantes_inactivos", "Cuenta los comprobantes de compra inactivos que se emitieron en {month} de 2026.", "SELECT COUNT(*) AS valor FROM purchase_invoice pi WHERE pi.active=FALSE AND {pi}"),
            ("compras_con_abono", "¿Cuánto se abonó durante {month} de 2026 a facturas de compra que continúan activas?", "SELECT COALESCE(SUM(pp.amount),0) AS valor FROM purchase_payment pp JOIN purchase_invoice pi ON pi.id=pp.purchase_invoice_id WHERE pi.active=TRUE AND {pp}"),
            ("pago_mayor_proveedor", "¿Cuál fue el desembolso individual más alto a un proveedor en {month} de 2026?", "SELECT COALESCE(MAX(pp.amount),0) AS valor FROM purchase_payment pp WHERE {pp}"),
            ("tipos_compra", "¿Cuántas clases distintas de comprobante de compra activa se usaron en {month} de 2026?", "SELECT COUNT(DISTINCT pi.voucher_type) AS valor FROM purchase_invoice pi WHERE pi.active=TRUE AND {pi}"),
        ],
        "inventario": [
            ("unidades_ingresadas", "¿Cuántas unidades ingresaron por compras de inventario en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity),0) AS valor FROM inventory_movement im WHERE im.movement_type='Purchase' AND {im}"),
            ("costo_ingresos", "Valora el costo acumulado de los ingresos de almacén originados por compras en {month} de 2026.", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Purchase' AND {im}"),
            ("unidades_vendidas", "Suma la cantidad retirada del inventario por ventas durante {month} de 2026.", "SELECT COALESCE(SUM(im.quantity),0) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("costo_salidas_venta", "¿Cuál fue la valorización al costo de los movimientos de salida por venta en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("productos_vendidos", "¿En cuántos productos distintos hubo salida por venta en {month} de 2026?", "SELECT COUNT(DISTINCT im.product_id) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("costo_promedio_movimientos", "¿Cuál fue el costo unitario medio de los movimientos de inventario fechados en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(im.unit_cost),2),0) AS valor FROM inventory_movement im WHERE {im}"),
            ("valor_ajustes", "¿Qué valor al costo tuvieron los ajustes de stock registrados en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Adjustment' AND {im}"),
            ("valor_mermas", "Calcula el costo acumulado de las mermas de inventario anotadas en {month} de 2026.", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='Shrinkage' AND {im}"),
            ("ingresos_informales", "¿Cuánto costaron los movimientos de ingreso asociados a compras informales en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE im.movement_type='InformalPurchase' AND {im}"),
            ("salidas_transformacion", "¿Qué cantidad de insumos salió hacia transformación en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity),0) AS valor FROM inventory_movement im WHERE im.movement_type='TransformationOut' AND {im}"),
            ("ingresos_transformacion", "¿Cuántas unidades ingresaron como resultado de transformaciones en {month} de 2026?", "SELECT COALESCE(SUM(im.quantity),0) AS valor FROM inventory_movement im WHERE im.movement_type='TransformationIn' AND {im}"),
            ("productos_transformados", "¿Cuántos productos distintos participaron en salidas de transformación en {month} de 2026?", "SELECT COUNT(DISTINCT im.product_id) AS valor FROM inventory_movement im WHERE im.movement_type='TransformationOut' AND {im}"),
            ("sin_costo", "Cuenta los movimientos de inventario de {month} de 2026 que no registraron costo unitario.", "SELECT COUNT(*) AS valor FROM inventory_movement im WHERE im.unit_cost IS NULL AND {im}"),
            ("productos_movidos", "¿Cuántos artículos distintos tuvieron algún movimiento en almacén durante {month} de 2026?", "SELECT COUNT(DISTINCT im.product_id) AS valor FROM inventory_movement im WHERE {im}"),
            ("cantidad_media", "¿Cuál fue la cantidad promedio por movimiento de inventario en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(im.quantity),2),0) AS valor FROM inventory_movement im WHERE {im}"),
            ("unidades_compra_informal", "Suma las unidades ingresadas por compras informales al inventario en {month} de 2026.", "SELECT COALESCE(SUM(im.quantity),0) AS valor FROM inventory_movement im WHERE im.movement_type='InformalPurchase' AND {im}"),
            ("numero_salidas_venta", "¿Cuántos movimientos individuales de salida por venta se hicieron en {month} de 2026?", "SELECT COUNT(*) AS valor FROM inventory_movement im WHERE im.movement_type='Sale' AND {im}"),
            ("costo_unitario_maximo", "¿Cuál fue el mayor costo unitario anotado en inventario durante {month} de 2026?", "SELECT COALESCE(MAX(im.unit_cost),0) AS valor FROM inventory_movement im WHERE {im}"),
            ("costo_global", "Suma el valor al costo de todos los movimientos de stock registrados en {month} de 2026.", "SELECT COALESCE(SUM(im.quantity*im.unit_cost),0) AS valor FROM inventory_movement im WHERE {im}"),
            ("ajustes_negativos", "¿Cuántos ajustes redujeron unidades de inventario en {month} de 2026?", "SELECT COUNT(*) AS valor FROM inventory_movement im WHERE im.movement_type='Adjustment' AND im.quantity<0 AND {im}"),
        ],
        "caja": [
            ("monto_apertura", "¿Con cuánto fondo inicial se abrieron las sesiones de caja en {month} de 2026?", "SELECT COALESCE(SUM(cs.initial_amount),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("ventas_efectivo", "Suma las ventas en efectivo anotadas en las sesiones abiertas durante {month} de 2026.", "SELECT COALESCE(SUM(cs.sales_cash),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("ventas_otros_medios", "¿Qué importe de ventas por medios distintos al efectivo registraron las cajas en {month} de 2026?", "SELECT COALESCE(SUM(cs.sales_other),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("cierres", "¿Cuántas sesiones iniciadas en {month} de 2026 llegaron a cerrarse?", "SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("diferencia_arqueo", "¿Cuál fue la diferencia acumulada entre efectivo esperado y contado en cajas abiertas en {month} de 2026?", "SELECT COALESCE(SUM(cs.difference),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("apertura_media", "Calcula el fondo de apertura promedio por sesión de caja iniciada en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(cs.initial_amount),2),0) AS valor FROM cash_session cs WHERE {cs}"),
            ("ventas_sesiones_cerradas", "¿Qué total de ventas reportaron las sesiones cerradas que comenzaron en {month} de 2026?", "SELECT COALESCE(SUM(cs.total_sales),0) AS valor FROM cash_session cs WHERE cs.status='CLOSED' AND {cs}"),
            ("efectivo_esperado", "Suma el efectivo esperado al cierre para las cajas iniciadas en {month} de 2026.", "SELECT COALESCE(SUM(cs.expected_amount),0) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("efectivo_contado", "¿Cuánto efectivo se contó en total en cierres de caja iniciados en {month} de 2026?", "SELECT COALESCE(SUM(cs.counted_amount),0) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("cierres_con_diferencia", "¿Cuántas cajas cerradas presentaron diferencia de arqueo en {month} de 2026?", "SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND cs.difference<>0 AND {cs}"),
            ("sesiones_abiertas", "Cuenta las sesiones que seguían abiertas entre las cajas iniciadas en {month} de 2026.", "SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.status='OPEN' AND {cs}"),
            ("ingresos_caja", "¿Cuántos movimientos de ingreso de caja se anotaron en {month} de 2026?", "SELECT COUNT(*) AS valor FROM cash_movement cm WHERE cm.type='INCOME' AND {cm}"),
            ("monto_ingresos_caja", "Totaliza el dinero ingresado mediante movimientos de caja en {month} de 2026.", "SELECT COALESCE(SUM(cm.amount),0) AS valor FROM cash_movement cm WHERE cm.type='INCOME' AND {cm}"),
            ("monto_egresos_caja", "¿Cuánto salió por movimientos de egreso de caja durante {month} de 2026?", "SELECT COALESCE(SUM(cm.amount),0) AS valor FROM cash_movement cm WHERE cm.type='EXPENSE' AND {cm}"),
            ("neto_movimientos", "¿Qué saldo quedó al restar egresos a ingresos capturados en la caja durante {month} de 2026?", "SELECT COALESCE(SUM(CASE WHEN cm.type='INCOME' THEN cm.amount WHEN cm.type='EXPENSE' THEN -cm.amount ELSE 0 END),0) AS valor FROM cash_movement cm WHERE {cm}"),
            ("ventas_cierre_promedio", "¿Cuál fue la venta media por sesión cerrada que abrió en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(cs.total_sales),2),0) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("cajas_sin_ventas", "¿Cuántas sesiones de caja abiertas en {month} de 2026 cerraron sin ventas registradas?", "SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND cs.total_sales=0 AND {cs}"),
            ("registros_caja", "¿Cuántas cajas registradoras distintas se usaron en sesiones iniciadas en {month} de 2026?", "SELECT COUNT(DISTINCT cs.cash_register_id) AS valor FROM cash_session cs WHERE {cs}"),
            ("mayor_diferencia", "¿Cuál fue la mayor diferencia de arqueo, en valor absoluto, entre sesiones de {month} de 2026?", "SELECT COALESCE(MAX(ABS(cs.difference)),0) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND {cs}"),
            ("cierres_conteo_mayor", "¿Cuántos cierres de caja tuvieron más efectivo contado que el esperado en {month} de 2026?", "SELECT COUNT(*) AS valor FROM cash_session cs WHERE cs.closed_at IS NOT NULL AND cs.counted_amount>cs.expected_amount AND {cs}"),
        ],
        "contabilidad": [
            ("cantidad_asientos", "¿Cuántos asientos vigentes se registraron en el libro contable durante {month} de 2026?", "SELECT COUNT(*) AS valor FROM journal_entry je WHERE je.status=TRUE AND {je}"),
            ("total_debe", "¿A cuánto ascendieron los cargos contables de asientos activos en {month} de 2026?", "SELECT COALESCE(SUM(jd.debit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("total_haber", "Suma los abonos de las partidas pertenecientes a asientos activos de {month} de 2026.", "SELECT COALESCE(SUM(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("cuentas_usadas", "¿Cuántas cuentas diferentes tuvieron movimiento en asientos vigentes de {month} de 2026?", "SELECT COUNT(DISTINCT jd.account_id) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("abonos_elemento_siete", "¿Qué monto se abonó a cuentas del elemento 7 en {month} de 2026?", "SELECT COALESCE(SUM(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '7%' AND {je}"),
            ("saldo_asientos", "¿Cuál fue el saldo neto entre debe y haber en asientos activos de {month} de 2026?", "SELECT COALESCE(SUM(jd.debit-jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("asientos_ventas", "Cuenta los asientos vigentes vinculados a comprobantes de venta fechados en {month} de 2026.", "SELECT COUNT(*) AS valor FROM journal_entry je WHERE je.status=TRUE AND je.sales_invoice_id IS NOT NULL AND {je}"),
            ("asientos_compras", "¿Cuántos asientos activos quedaron asociados a facturas de proveedor en {month} de 2026?", "SELECT COUNT(*) AS valor FROM journal_entry je WHERE je.status=TRUE AND je.purchase_invoice_id IS NOT NULL AND {je}"),
            ("libros_distintos", "¿En cuántos libros contables distintos hubo asientos vigentes en {month} de 2026?", "SELECT COUNT(DISTINCT je.book) AS valor FROM journal_entry je WHERE je.status=TRUE AND {je}"),
            ("promedio_partida_debe", "¿Cuál fue el cargo promedio por partida de asientos activos en {month} de 2026?", "SELECT COALESCE(ROUND(AVG(jd.debit),2),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("mayor_abono", "¿Cuál fue el abono individual más alto dentro de asientos activos de {month} de 2026?", "SELECT COALESCE(MAX(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("debe_elemento_seis", "Suma los cargos contabilizados en cuentas del elemento 6 durante {month} de 2026.", "SELECT COALESCE(SUM(jd.debit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '6%' AND {je}"),
            ("abonos_elemento_cuatro", "¿Cuánto se abonó a cuentas contables del elemento 4 en {month} de 2026?", "SELECT COALESCE(SUM(jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '4%' AND {je}"),
            ("debe_elemento_uno", "¿Qué cargos recibieron las cuentas del elemento 1 en asientos activos de {month} de 2026?", "SELECT COALESCE(SUM(jd.debit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '1%' AND {je}"),
            ("elemento_dos", "Cuenta las cuentas distintas del elemento 2 presentes en asientos vigentes de {month} de 2026.", "SELECT COUNT(DISTINCT jd.account_id) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '2%' AND {je}"),
            ("asientos_sin_detalle", "¿Cuántos asientos activos de {month} de 2026 no tienen partidas contables?", "SELECT COUNT(*) AS valor FROM journal_entry je WHERE je.status=TRUE AND {je} AND NOT EXISTS (SELECT 1 FROM journal_entry_detail jd WHERE jd.entry_id=je.id)"),
            ("saldo_elemento_uno", "Calcula el saldo débito menos crédito de las cuentas del elemento 1 en {month} de 2026.", "SELECT COALESCE(SUM(jd.debit-jd.credit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id JOIN accounting_account a ON a.id=jd.account_id WHERE je.status=TRUE AND a.code LIKE '1%' AND {je}"),
            ("mayor_cargo", "¿Cuál fue el cargo individual más alto en los asientos vigentes de {month} de 2026?", "SELECT COALESCE(MAX(jd.debit),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("promedio_abono", "Obtén el abono medio de las partidas contables activas fechadas en {month} de 2026.", "SELECT COALESCE(ROUND(AVG(jd.credit),2),0) AS valor FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je}"),
            ("asientos_balanceados", "¿Cuántos asientos vigentes quedaron balanceados entre cargos y abonos en {month} de 2026?", "SELECT COUNT(*) AS valor FROM (SELECT je.id FROM journal_entry je JOIN journal_entry_detail jd ON jd.entry_id=je.id WHERE je.status=TRUE AND {je} GROUP BY je.id HAVING SUM(jd.debit)=SUM(jd.credit)) balanceados"),
        ],
    }
    for module, group in templates.items():
        if len(group) != 20 or len({category for category, _, _ in group}) != 20:
            raise ValueError(f"El módulo {module} debe tener 20 intenciones distintas.")
        normalized_questions = {
            re.sub(r"\b(?:agosto|septiembre|octubre|noviembre) de 2026\b", "periodo", fold(question))
            for _, question, _ in group
        }
        normalized_sql = {
            re.sub(r"2026-\d{2}-\d{2}", "DATE", re.sub(r"\s+", " ", query)).lower()
            for _, _, query in group
        }
        if len(normalized_questions) != 20 or len(normalized_sql) != 20:
            raise ValueError(f"El módulo {module} repite una pregunta o consulta Gold al cambiar el periodo.")
        for index, (category, question, query) in enumerate(group):
            month_number = 8 + index // 5
            month_name = MONTHS[month_number]
            filters = {alias: period(column, month_number) for alias, column in {
                "si": "si.issued_at", "sp": "sp.paid_at", "so": "so.ordered_at",
                "pi": "pi.issued_at", "pp": "pp.paid_at", "ip": "ip.date",
                "im": "im.moved_at", "cs": "cs.opened_at", "cm": "cm.created_at",
                "je": "je.entry_date",
            }.items()}
            add(module, category, question.format(month=month_name), query.format(**filters))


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
        "WHERE n.nspname='public' AND c.relkind IN ('r','p') ORDER BY c.relname"
    ).fetchall()
    out = {}
    for index, (table,) in enumerate(tables):
        conn.execute("SAVEPOINT n100_table_fingerprint")
        try:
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
        except psycopg.errors.InsufficientPrivilege:
            conn.execute("ROLLBACK TO SAVEPOINT n100_table_fingerprint")
            conn.execute("RELEASE SAVEPOINT n100_table_fingerprint")
            continue
        else:
            conn.execute("RELEASE SAVEPOINT n100_table_fingerprint")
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
