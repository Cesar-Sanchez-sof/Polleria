"""Robustez semántica (``AI_ROBUST``): claves de entidad, estados del ERP, entidades sin movimientos y métricas."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

from datetime import date
from pathlib import Path

import pytest
import sqlglot

from ai_service.http.schemas import Period
from ai_service.metrics.catalog import account_total_sql
from ai_service.sqlgen import robust

ROOT = SERVICE_ROOT


def _validator():
    import ai_service.assembly as a
    from ai_service.validation.allowlist import load_allowlist

    return a.SqlValidator(load_allowlist(ROOT / "knowledge" / "allowlist.readonly_erp.json"))


def group_cols(sql):
    return [c.sql() for c in sqlglot.parse_one(sql, read="postgres").args["group"].expressions]


# --------------------------------------------------------------------------- claves de entidad

def test_dimension_name_gets_its_key():
    sql = ("SELECT pt.name AS medio, SUM(sp.amount) AS total FROM public.sales_payment AS sp JOIN public.payment_type AS pt "
           "ON pt.id = sp.payment_type_id GROUP BY pt.name")
    out, added = robust.add_entity_keys(sql)
    assert added == ["pt.id"] and group_cols(out) == ["pt.name", "pt.id"]
    assert [p.alias_or_name for p in sqlglot.parse_one(out, read="postgres").expressions] == ["medio", "total"]


@pytest.mark.parametrize("sql", [
    # Columna de la tabla de hechos (no es una dimensión unida por su id).
    "SELECT si.voucher_type, SUM(si.total_amount) AS t FROM sales_invoice si GROUP BY si.voucher_type",
    # La clave ya está.
    "SELECT p.name, SUM(oi.quantity) AS u FROM order_item oi JOIN product p ON p.id = oi.product_id GROUP BY p.id, p.name",
    # DISTINCT: no se toca.
    "SELECT DISTINCT p.name FROM order_item oi JOIN product p ON p.id = oi.product_id GROUP BY p.name",
    # Columna no descriptiva de la dimensión (una categoría compartida).
    "SELECT p.type, SUM(oi.quantity) AS u FROM order_item oi JOIN product p ON p.id = oi.product_id GROUP BY p.type",
])
def test_entity_keys_leave_other_groupings(sql):
    assert robust.add_entity_keys(sql) == (sql, [])


def test_entity_keys_pass_the_validator():
    sql = ("SELECT cr.name AS caja, COUNT(*) AS sesiones FROM public.cash_session AS cs JOIN public.cash_register AS cr "
           "ON cr.id = cs.cash_register_id WHERE cs.opened_at >= CAST('2026-11-01' AS DATE) GROUP BY cr.name LIMIT 200")
    out, _ = robust.add_entity_keys(sql)
    assert _validator().validate(out, "contador_demo").approved


# --------------------------------------------------------------------------- estados del ERP

def test_issued_invoices_rule():
    sql = "SELECT COALESCE(SUM(si.total_amount), 0) AS t FROM public.sales_invoice AS si WHERE si.issued_at >= CAST('2026-10-01' AS DATE)"
    out, rules = robust.add_canonical_filters(sql)
    assert "si.status = 'Issued'" in out and rules == ["ventas_facturacion: status 'Issued'"]
    assert _validator().validate(out, "contador_demo").approved


def test_existing_filter_or_other_state_is_respected():
    has = "SELECT COUNT(*) AS n FROM sales_invoice si WHERE si.status = 'Issued'"
    assert robust.add_canonical_filters(has) == (has, [])
    plain = "SELECT SUM(pi.total_amount) AS t FROM purchase_invoice pi"
    assert robust.add_canonical_filters(plain, "Count the annulled purchase invoices") == (plain, [])
    assert robust.add_canonical_filters(plain, "compras por estado") == (plain, [])


def test_order_amounts_exclude_cancelled_only_when_summing_items():
    amounts = ("SELECT SUM(oi.subtotal) AS importe FROM order_item oi JOIN sales_order so ON so.id = oi.order_id "
               "WHERE so.ordered_at >= '2026-11-01'")
    assert "so.status <> 'Cancelled'" in robust.add_canonical_filters(amounts)[0]
    count = "SELECT COUNT(*) AS pedidos FROM sales_order so WHERE so.ordered_at >= '2026-11-01'"
    assert robust.add_canonical_filters(count) == (count, [])


def test_left_join_condition_goes_in_on_clause():
    sql = ("SELECT s.business_name, COALESCE(SUM(pi.total_amount), 0) AS t FROM supplier s LEFT JOIN purchase_invoice pi "
           "ON pi.supplier_id = s.id GROUP BY s.id, s.business_name")
    out, _ = robust.add_canonical_filters(sql)
    tree = sqlglot.parse_one(out, read="postgres")
    assert tree.args.get("where") is None and "pi.active = TRUE" in tree.args["joins"][0].args["on"].sql()


def test_informal_purchases_exclude_annulled():
    out, rules = robust.add_canonical_filters("SELECT SUM(ip.amount_paid) AS g FROM informal_purchase ip")
    assert "ip.annulled = FALSE" in out and rules


# --------------------------------------------------------------------------- entidades sin movimientos

@pytest.mark.parametrize("text,expected", [
    ("Lista todos los medios de pago con lo cobrado, incluso los que no tuvieron cobros", True),
    ("Cajas con sus sesiones, aunque no tengan sesiones", True),
    ("¿Qué proveedores no tuvieron compras sin movimientos?", True),
    ("¿Cuánto se cobró por medio de pago?", False),
])
def test_wants_all_entities(text, expected):
    assert bool(robust.WANTS_ALL_ENTITIES_RE.search(text)) is expected


def test_outer_join_detection():
    assert robust.has_outer_join("SELECT a.x FROM a LEFT JOIN b ON b.a_id = a.id")
    assert robust.has_outer_join("SELECT s.name FROM supplier s WHERE NOT EXISTS (SELECT 1 FROM purchase_invoice pi WHERE pi.supplier_id = s.id)")
    assert not robust.has_outer_join("SELECT a.x FROM a JOIN b ON b.a_id = a.id")


# --------------------------------------------------------------------------- ruta de métricas: una cifra con la convención del ERP

def test_account_total_sql_uses_erp_nature_and_passes_validator():
    period = Period(desde=date(2026, 4, 1), hasta=date(2026, 4, 30))
    debtor, creditor = account_total_sql("1", period), account_total_sql("4", period)
    assert "COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0)" in debtor
    assert "COALESCE(SUM(jed.credit), 0) - COALESCE(SUM(jed.debit), 0)" in creditor  # acreedora: haber − debe (ERP)
    assert "aa.code <> '1'" in debtor and "je.status = TRUE" in debtor
    assert _validator().validate(debtor, "contador_demo").approved
    with pytest.raises(ValueError):
        account_total_sql("1' OR 1=1 --", period)


# --------------------------------------------------------------------------- empates

def test_ties_rewrite_keeps_all_tied_groups():
    sql = ("SELECT p.name AS producto, SUM(oi.quantity) AS unidades FROM public.order_item AS oi JOIN public.product AS p "
           "ON p.id = oi.product_id GROUP BY p.id, p.name ORDER BY unidades DESC NULLS LAST LIMIT 1")
    out, tied = robust.include_ties(sql)
    assert tied and "MAX(" in out and "LIMIT 1" not in out
    assert [p.alias_or_name for p in sqlglot.parse_one(out, read="postgres").expressions] == ["producto", "unidades"]
    assert _validator().validate(out, "contador_demo").approved


@pytest.mark.parametrize("sql", [
    "SELECT p.name AS producto, SUM(oi.quantity) AS u FROM order_item oi JOIN product p ON p.id = oi.product_id GROUP BY p.name ORDER BY u DESC LIMIT 3",
    "SELECT p.name AS producto, SUM(oi.quantity) AS u FROM order_item oi JOIN product p ON p.id = oi.product_id GROUP BY p.name ORDER BY u ASC LIMIT 1",
    "SELECT si.id, si.total_amount FROM sales_invoice si ORDER BY si.total_amount DESC LIMIT 1",
])
def test_ties_rewrite_only_for_top_one_aggregates(sql):
    assert robust.include_ties(sql) == (sql, False)


def test_ties_cue_is_explicit():
    assert robust.TIES_RE.search("¿Qué plato o platos se vendieron más? Si hay empate, todos.")
    assert not robust.TIES_RE.search("¿Cuál fue el plato más vendido?")
