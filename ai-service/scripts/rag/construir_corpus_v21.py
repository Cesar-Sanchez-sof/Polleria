"""Construye knowledge/rag_v21_knowledge.json a partir del corpus v2 (55 documentos, ninguno se descarta) con cambios
auditados contra el ERP (2026-11-26). Cada cambio cita su fuente. Añade el campo ``destinos`` (``interprete`` y/o
``xiyan``): qué componente puede recibir el documento.

    .venv\\Scripts\\python.exe scripts\\rag\\construir_corpus_v21.py
"""

from __future__ import annotations

import json
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parents[2] / "knowledge"
VERSION = "rag-v2.1.3-2026-11-30"  # v2.1.1: compras_informales; v2.1.2: ventas, pedidos, kardex, cuentas y pronósticos;
# v2.1.3: fuentes reubicadas por develop (lib/services/{accounting,inventory,sales}) y período cerrado también en asientos automáticos

# (id, campos que cambian, motivo)
MODIFICAR: list[tuple[str, dict, str]] = [
    ("inv_kardex", {
        "texto": "Kardex: las salidas Sale, TransformationOut y Shrinkage se guardan con cantidad positiva y restan; Purchase, "
                 "TransformationIn, InformalPurchase y Adjustment suman con su signo (una anulación de compra menor o un ajuste "
                 "negativo se guardan negativos); período por moved_at; JOIN product para el nombre.",
        "evidencia": "Stock exits Sale, TransformationOut, Shrinkage are stored positive and subtract; Purchase, TransformationIn, "
                     "InformalPurchase and Adjustment add with their sign (annulments and negative adjustments are negative); "
                     "date moved_at; JOIN product for the name.",
        "fuente": "lib/services/purchases/inventory-movement.ts L207-L221 (saldo corrido del kardex)"},
     "v2 decía que todas las cantidades son positivas; el ERP guarda ajustes y anulaciones con signo (datos: Adjustment e InformalPurchase con negativos)"),
    ("inv_merma", {
        "texto": "Merma o pérdida = movement_type 'Shrinkage' (cantidad positiva que resta); su costo es quantity * unit_cost cuando unit_cost no es NULL.",
        "evidencia": "Waste (merma) is movement_type 'Shrinkage' (positive quantity that subtracts); value it as quantity * unit_cost when unit_cost is not NULL.",
        "fuente": "lib/services/purchases/inventory-movement.ts L207-L221; lib/services/purchases/product.ts L135-L165"},
     "unit_cost puede ser NULL en movimientos registrados por ajuste"),
    # v2.1.1 (2026-11-26, optimización integral): el texto de v2 definía solo "gastos operativos" y el intérprete aplicaba
    # purchase_type = 'OperatingExpense' a cualquier "compra informal" y omitía las anuladas.
    ("compras_informales", {
        "texto": "Compras sin comprobante (informal_purchase): excluir siempre las anuladas (annulled = FALSE); período por date; "
                 "categoría expense_category. 'Compras informales' sin más incluye los dos tipos; solo 'gastos operativos' "
                 "filtra purchase_type 'OperatingExpense' y solo las de inventario 'InventoryItem'.",
        "evidencia": "Informal purchases: always exclude annulled rows (annulled = FALSE); date column date; category expense_category. "
                     "Filter purchase_type only when the question asks for operating expenses ('OperatingExpense') or stock "
                     "purchases ('InventoryItem').",
        "fuente": "lib/services/purchases/purchase-without-voucher.ts L34-L98 (tipos) y L157-L240 (anulación: annulled = true y asiento inverso)"},
     "el intérprete filtraba purchase_type en preguntas sobre todas las compras informales y omitía las anuladas (regresión de D, 4 casos)"),
    ("ej_unidades_producto", {"destinos": ["interprete"]}, "los ejemplos SQL indujeron agregaciones no pedidas en XiYanSQL (reservado RAG v2, RAG-015)"),
    ("ej_pendiente_cte", {"destinos": ["interprete"]}, "ídem"),
    ("ej_promedio_pedido", {"destinos": ["interprete"]}, "ídem"),
    ("ej_sin_ventas", {"destinos": ["interprete"]}, "ídem"),
    ("ej_serie_mensual", {"destinos": ["interprete"]}, "ídem"),
]

NUEVOS: list[dict] = [
    {"id": "conta_origen_compra", "tipo": "relacion", "modulos": ["contabilidad", "compras"], "tablas": ["journal_entry", "purchase_invoice"],
     "operaciones": [], "conceptos": ["asiento de la compra", "origen del asiento"], "fuente": "esquema (FK journal_entry.purchase_invoice_id, verificada en pg_constraint)",
     "texto": "journal_entry.purchase_invoice_id une el asiento con la factura de compra que lo originó.",
     "evidencia": "journal_entry.purchase_invoice_id = purchase_invoice.id links an entry to the purchase invoice that created it."},
    {"id": "conta_transformacion", "tipo": "relacion", "modulos": ["contabilidad", "inventario"], "tablas": ["journal_entry", "transformation"],
     "operaciones": [], "conceptos": ["asiento de producción", "transformación contable"], "fuente": "esquema (FK journal_entry.transformation_id)",
     "texto": "journal_entry.transformation_id une el asiento con la transformación (producción interna) que lo originó.",
     "evidencia": "journal_entry.transformation_id = transformation.id links an entry to the internal production that created it."},
    {"id": "conta_periodo_asiento", "tipo": "regla", "modulos": ["contabilidad"], "tablas": ["journal_entry", "accounting_period"],
     "operaciones": [], "conceptos": ["período del asiento", "período cerrado"],
     "fuente": "lib/services/accounting/accounting-posting.service.ts L160-L190 (ensureOpenPeriod) y L1364-L1369",
     "texto": "journal_entry.period_id indica el período contable. Ningún asiento, manual ni automático, se registra en un período CLOSED; "
              "si no hay período para la fecha se usa el último abierto o se crea el del mes. Para filtrar por fechas usar entry_date.",
     "evidencia": "journal_entry.period_id = accounting_period.id; to filter by dates use journal_entry.entry_date, not the period."},
    {"id": "conta_partida_doble", "tipo": "regla", "modulos": ["contabilidad"], "tablas": ["journal_entry_detail"],
     "operaciones": [], "conceptos": ["partida doble", "cuadre del asiento"], "fuente": "app/api/journal-entries/route.ts L425-L431 (v1: rule:partida-doble)",
     "texto": "Partida doble: en cada asiento la suma del debe es igual a la suma del haber; el ERP rechaza los asientos manuales que no cuadran.",
     "evidencia": "Double entry: per entry SUM(debit) = SUM(credit), so the total debit of all registered entries equals the total credit."},
    {"id": "conta_tipo_vs_codigo", "tipo": "regla", "modulos": ["contabilidad"], "tablas": ["accounting_account"],
     "operaciones": [], "conceptos": ["tipo de cuenta", "dashboard contable", "estado de resultados"],
     "fuente": "business_rules_v2: dash_definicion_distinta (sustituye v1 rule:naturaleza-saldo, que clasificaba por type)",
     "texto": "accounting_account.type (Activo, Pasivo, Patrimonio, Ingreso, Gasto, Costo) agrupa por tipo; el Estado de Resultados clasifica por "
              "el prefijo del código PCGE. Agrupar 'por tipo de cuenta' usa type; ingresos y costos del estado de resultados usan el código.",
     "evidencia": "Group 'by account type' with accounting_account.type; income-statement lines use the account code prefix (LIKE), not type."},
    {"id": "inv_origen_movimiento", "tipo": "relacion", "modulos": ["inventario", "ventas", "compras"], "tablas": ["inventory_movement"],
     "operaciones": [], "conceptos": ["origen del movimiento", "kardex por documento"], "fuente": "esquema (FK de inventory_movement, verificadas en pg_constraint)",
     "texto": "inventory_movement enlaza su origen: order_item_id (venta), purchase_order_item_id (compra), informal_purchase_id (compra menor) y transformation_item_id (producción).",
     "evidencia": "inventory_movement origin links: order_item_id (sale), purchase_order_item_id (purchase), informal_purchase_id, transformation_item_id."},
    {"id": "inv_ajuste", "tipo": "regla", "modulos": ["inventario"], "tablas": ["inventory_movement"],
     "operaciones": [], "conceptos": ["ajuste de inventario", "conteo físico", "devolución de stock"],
     "fuente": "lib/services/purchases/product.ts L135-L165; lib/services/inventory/inventory.service.ts (restoreProductStock)",
     "texto": "Adjustment guarda la diferencia del conteo físico (cantidad real − stock, con signo) o la devolución de stock de un pedido cancelado (positiva); unit_cost puede ser NULL.",
     "evidencia": "movement_type 'Adjustment' stores a signed physical-count difference or a positive stock return; unit_cost may be NULL."},
    {"id": "compras_informal_inventario", "tipo": "regla", "modulos": ["compras", "inventario"], "tablas": ["informal_purchase"],
     "operaciones": [], "conceptos": ["compra menor de insumos"], "fuente": "lib/services/purchases/purchase-without-voucher.ts L110-L125",
     "texto": "Las compras sin comprobante de tipo InventoryItem tienen product_id y quantity y generan un movimiento InformalPurchase; las OperatingExpense son gastos.",
     "evidencia": "informal_purchase rows with purchase_type 'InventoryItem' have product_id and quantity (stock purchase); 'OperatingExpense' rows are expenses."},
    # ---- distinciones de conceptos (sobre todo para el intérprete)
    {"id": "dist_ingreso_factura_cobro", "tipo": "distincion", "modulos": ["ventas", "contabilidad"], "tablas": [], "operaciones": ["aggregate", "comparison", "list"],
     "conceptos": ["ingresos", "facturación", "cobros", "ventas"], "fuente": "business_rules_v2: er_ingresos_operativos, ventas_facturacion, ventas_cobros",
     "texto": "Ingresos operativos (contables, cuenta 70 − 709 − 74) no son facturación (sales_invoice.total_amount, con IGV) ni cobros (sales_payment.amount, dinero recibido).",
     "evidencia": "Invoiced sales = sales_invoice.total_amount (with IGV); collections = sales_payment.amount (money received); accounting operating income is a different concept."},
    {"id": "dist_cantidad_importe", "tipo": "distincion", "modulos": ["ventas", "inventario", "compras"], "tablas": [], "operaciones": ["aggregate", "ranking", "list"],
     "conceptos": ["unidades", "cantidad", "importe", "monto"], "fuente": "esquema (order_item.quantity/subtotal; purchase_order_item.quantity_ordered/final_amount_line)",
     "texto": "Unidades (quantity, current_stock) y montos en soles (subtotal, total_amount, amount) no se mezclan: 'más vendido' en unidades suma quantity; en dinero suma subtotal.",
     "evidencia": "Units (quantity) and money (subtotal, total_amount, amount) are different measures: sum the one the question asks for."},
    {"id": "dist_precio_costo", "tipo": "distincion", "modulos": ["productos", "inventario"], "tablas": ["product"], "operaciones": [],
     "conceptos": ["precio", "costo", "costo promedio", "último costo"], "fuente": "esquema product; nota price de erp_modules_v1",
     "texto": "product.price es el precio de venta; average_cost (promedio ponderado) y last_cost (última compra) son costos.",
     "evidencia": "product.price is the sale price; product.average_cost and product.last_cost are costs."},
    {"id": "dist_stock_valor", "tipo": "distincion", "modulos": ["inventario"], "tablas": ["product"], "operaciones": [],
     "conceptos": ["stock", "existencias", "valor del inventario"], "fuente": "business_rules_v2: inventario_valorizacion",
     "texto": "Stock son unidades (current_stock); el valor del inventario son soles (current_stock * average_cost).",
     "evidencia": "Stock is units (current_stock); inventory value is money (current_stock * average_cost)."},
    {"id": "dist_saldo_movimiento", "tipo": "distincion", "modulos": ["contabilidad"], "tablas": ["journal_entry_detail"], "operaciones": [],
     "conceptos": ["saldo", "movimientos", "debe", "haber"], "fuente": "business_rules_v2: pcge_naturaleza; v1 rule:saldo-libro-mayor",
     "texto": "Los movimientos del período son el debe y el haber de ese período; el saldo neto es debe − haber (deudoras) o haber − debe (acreedoras).",
     "evidencia": "Period movements are SUM(debit) and SUM(credit) of that period; a net balance is their difference by account nature."},
    {"id": "dist_promedio_total", "tipo": "distincion", "modulos": [], "tablas": [], "operaciones": ["aggregate"],
     "conceptos": ["promedio", "total", "ticket promedio"], "fuente": "reglas de agregación SQL",
     "texto": "Un total suma (SUM); un promedio divide entre la cantidad (AVG); no se responde un total con un promedio ni al revés.",
     "evidencia": "A total is SUM, an average is AVG: use exactly the aggregate the question asks for."},
]


# v2.1.2 (2026-11-30): definiciones de negocio aprobadas por el responsable del proyecto y verificadas en el ERP
# (app/api/sales/route.ts: cobrar un pedido emite el comprobante 'Issued', registra los pagos y lo pasa a 'Closed';
# app/api/orders/route.ts: pedidos activos = ni 'Closed' ni 'Cancelled'; app/api/general-ledger/route.ts: una cuenta
# padre incluye los movimientos de todas sus descendientes).
MODIFICAR += [
    ("ventas_estados_pedido", {
        "fuente": "lib/services/sales/tables.service.ts L37; lib/services/sales/orders.service.ts L16 (CLOSED_STATUSES) y L655 (anulación)"},
     "v2.1.3: rutas reubicadas por develop; el contenido sigue vigente"),
    ("ventas_importe_pedido", {
        "texto": "El pedido (sales_order) no tiene importes: el importe es SUM(order_item.subtotal) por order_id. Importe de pedidos "
                 "registrados = sin los Cancelled (anulados). Lo vendido o las ventas realizadas = solo pedidos Closed (cobrados, con "
                 "comprobante emitido). Pedidos pendientes = ni Closed ni Cancelled.",
        "evidencia": "Order amount = SUM(order_item.subtotal) per order_id. Registered orders exclude sales_order.status 'Cancelled'; "
                     "sold amounts (realized sales) use only status 'Closed'; pending orders are status NOT IN ('Closed', 'Cancelled').",
        "fuente": "app/api/sales/route.ts (cobro → Issued + pagos + Closed); app/api/orders/route.ts (activos); decisión de negocio 2026-11-30"},
     "v2.1.1 decía que los no anulados «cuentan como venta»: incluía pedidos abiertos en lo vendido"),
    ("ventas_producto_vendido", {
        "texto": "Unidades vendidas por producto o plato: SUM(order_item.quantity) de pedidos Closed; importe vendido: SUM(order_item.subtotal); "
                 "JOIN product ON product.id = order_item.product_id. No es lo mismo que las salidas del kardex (inventory_movement).",
        "evidencia": "Units sold per product: SUM(order_item.quantity) of orders with status 'Closed'; amount SUM(order_item.subtotal); "
                     "JOIN product ON product.id = order_item.product_id. Not the same as stock exits in inventory_movement.",
        "fuente": "decisión de negocio 2026-11-30 (vendido = pedidos Closed); prisma OrderItem"},
     "vendido = pedidos cerrados; se distingue de las salidas de inventario"),
]
NUEVOS += [
    {"id": "dist_venta_pedido_factura_cobro", "tipo": "distincion", "modulos": ["ventas", "contabilidad"],
     "tablas": ["sales_order", "order_item", "sales_invoice", "sales_payment"], "operaciones": [],
     "conceptos": ["ventas realizadas", "pedidos registrados", "pedidos pendientes", "facturación", "cobros", "ingresos contables"],
     "fuente": "app/api/sales/route.ts; app/api/orders/route.ts; business_rules_v2: ventas_realizadas, pedidos_importes, pedidos_pendientes",
     "texto": "Seis magnitudes distintas: ventas realizadas = order_item de pedidos Closed (por ordered_at); pedidos registrados = pedidos "
              "sin Cancelled; pedidos pendientes = ni Closed ni Cancelled; facturación = sales_invoice 'Issued' (por issued_at, con IGV); "
              "cobros = sales_payment.amount (por paid_at); ingresos contables = cuenta 70 − 709 − 74 de asientos registrados.",
     "evidencia": "Realized sales: order_item of orders with status 'Closed'. Registered orders: status <> 'Cancelled'. Pending orders: "
                  "status NOT IN ('Closed','Cancelled'). Invoicing: sales_invoice status 'Issued' by issued_at. Collections: sales_payment.amount "
                  "by paid_at. Accounting income: accounts 70 − 709 − 74."},
    {"id": "dist_kardex_vendido", "tipo": "distincion", "modulos": ["inventario", "ventas"],
     "tablas": ["inventory_movement", "order_item"], "operaciones": [],
     "conceptos": ["salidas de inventario", "salidas por venta", "kardex", "unidades vendidas", "platos vendidos"],
     "fuente": "lib/services/purchases/inventory-movement.ts; inv_origen_movimiento",
     "texto": "Salidas de inventario (lo que salió, entró o se movió en el kardex) = inventory_movement por movement_type (Sale, "
              "Shrinkage, TransformationOut, Adjustment, Purchase) y moved_at. Unidades o platos vendidos = order_item de pedidos Closed. "
              "No se sustituyen entre sí.",
     "evidencia": "Stock exits are inventory_movement rows by movement_type and moved_at (e.g. 'Sale'); units or dishes sold are "
                  "order_item rows of closed orders. Do not answer one with the other."},
    {"id": "conta_jerarquia_cuentas", "tipo": "regla", "modulos": ["contabilidad"],
     "tablas": ["accounting_account", "journal_entry_detail"], "operaciones": [],
     "conceptos": ["saldo consolidado", "divisionarias", "subcuentas", "movimientos directos", "libro mayor"],
     "fuente": "app/api/general-ledger/route.ts (una cuenta padre incluye a todas sus descendientes por parent_id)",
     "texto": "El saldo de una cuenta incluye a sus divisionarias (descendientes por parent_id), como el Libro Mayor: «saldo de la "
              "cuenta 101» suma 101 y 1011. «Solo la cuenta 101» o «sin divisionarias» son sus movimientos directos. Cada movimiento "
              "está en una sola cuenta: no hay duplicados. Naturaleza: deudoras debe − haber; acreedoras haber − debe.",
     "evidencia": "An account balance includes its descendant accounts (parent_id tree), like the ERP general ledger; 'only account X' "
                  "means rows posted to X itself."},
    {"id": "alcance_pronosticos", "tipo": "restriccion", "modulos": ["ventas", "contabilidad"], "tablas": [], "operaciones": [],
     "conceptos": ["pronóstico", "predicción", "proyección", "estimación futura"],
     "fuente": "decisión de negocio 2026-11-30",
     "texto": "Modelo R no tiene una metodología predictiva verificada: no estima ventas, ingresos ni gastos futuros. Solo responde "
              "con datos históricos registrados.",
     "evidencia": "No forecasts: only recorded historical data.", "destinos": ["interprete"]},
]


def main() -> int:
    v2 = json.loads((KNOWLEDGE / "rag_v2_sql_knowledge.json").read_text(encoding="utf-8"))
    docs = {d["id"]: dict(d, destinos=["interprete", "xiyan"]) for d in v2["documentos"]}
    cambios = []
    for doc_id, fields, motivo in MODIFICAR:
        docs[doc_id].update(fields)
        cambios.append({"doc": doc_id, "accion": "modificado", "campos": sorted(fields), "motivo": motivo})
    for doc in NUEVOS:
        assert doc["id"] not in docs
        docs[doc["id"]] = dict(doc, destinos=doc.get("destinos", ["interprete", "xiyan"]))
        cambios.append({"doc": doc["id"], "accion": "nuevo", "motivo": doc["fuente"]})
    out = {"version": VERSION, "base": v2["version"],
           "nota": v2["nota"] + " v2.1.2: definiciones de ventas, pedidos, kardex, cuentas y pronósticos (2026-11-30). v2.1: auditado contra Prisma, el catálogo real de PostgreSQL (columnas, FK y enums) y los servicios "
                   "del ERP; 'destinos' indica qué componente puede recibir cada documento.",
           "cambios": cambios, "documentos": list(docs.values())}
    (KNOWLEDGE / "rag_v21_knowledge.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(docs), "documentos;", len(cambios), "cambios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
