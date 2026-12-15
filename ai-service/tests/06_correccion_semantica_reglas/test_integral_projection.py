"""Optimización integral (``AI_INTEGRAL``): proyección de la ruta de familia y referencias PCGE ampliadas."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

from pathlib import Path

import pytest
import sqlglot

from ai_service.metrics.accounting import parse_account_ref
from ai_service.sqlgen import projection
from ai_service.sqlgen.families import load_family_catalog

CATALOG = load_family_catalog(SERVICE_ROOT / "knowledge" / "query_families_v1.json")

INVOICED = (
    "SELECT si.voucher_type AS voucher_type, SUM(si.total_amount) AS invoiced_sales_total FROM public.sales_invoice AS si "
    "WHERE si.issued_at >= CAST('2026-01-01' AS DATE) AND si.issued_at < CAST('2026-02-01' AS DATE) "
    "GROUP BY si.voucher_type ORDER BY invoiced_sales_total DESC LIMIT 200"
)
PAYMENTS = (
    "SELECT pt.id AS payment_type_id, pt.name AS payment_type_name, COUNT(sp.id) AS sales_payment_count, "
    "SUM(sp.amount) AS sales_payments_total FROM public.sales_payment AS sp JOIN public.payment_type AS pt "
    "ON pt.id = sp.payment_type_id GROUP BY pt.id, pt.name ORDER BY sales_payments_total DESC LIMIT 200"
)


def _columns(sql: str) -> list[str]:
    return [p.alias_or_name for p in sqlglot.parse_one(sql, read="postgres").expressions]


def _shape(message: str, family_id: str, metric: str | None = None):
    family = CATALOG.get(family_id)
    decided = projection.decide(message, family, metric)
    return family, decided


def test_total_without_breakdown_collapses_to_one_sum():
    family, decided = _shape("¿Cuál fue el importe total de los comprobantes emitidos en enero de 2026?",
                             "ventas_facturadas_por_comprobante")
    assert decided is not None and decided.collapse
    sql, reason = projection.apply(INVOICED, family, decided)
    assert reason == "total sin desglose"
    assert _columns(sql) == ["invoiced_sales_total"]
    assert "COALESCE(SUM(" in sql and "FROM (SELECT" in sql


@pytest.mark.parametrize("message", [
    "¿Cuánto se facturó por cada tipo de comprobante en enero de 2026?",
    "Total facturado por tipo de comprobante en enero",
    "¿Cuál fue el total según el tipo de comprobante?",
])
def test_breakdown_requests_keep_the_family_shape(message):
    family, decided = _shape(message, "ventas_facturadas_por_comprobante")
    assert decided is not None and not decided.collapse
    sql, reason = projection.apply(INVOICED, family, decided)
    assert reason is None and sql == INVOICED  # ya tenía la forma pedida


def test_money_question_drops_identifier_and_count():
    family, decided = _shape("¿Cuánto se cobró por cada medio de pago en enero de 2026?", "ventas_cobradas_por_medio_pago")
    sql, reason = projection.apply(PAYMENTS, family, decided)
    assert _columns(sql) == ["payment_type_name", "sales_payments_total"]
    assert "payment_type_id" in reason and "sales_payment_count" in reason
    assert 'AS proyeccion ORDER BY "proyeccion"."sales_payments_total" DESC' in sql


def test_count_question_keeps_the_count():
    family, decided = _shape("¿Cuántos cobros hubo por cada medio de pago?", "ventas_cobradas_por_medio_pago")
    sql, _ = projection.apply(PAYMENTS, family, decided)
    assert _columns(sql) == ["payment_type_name", "sales_payment_count"]


def test_both_units_keep_both_metrics():
    family, decided = _shape("¿Cuántos cobros y cuánto dinero por cada medio de pago?", "ventas_cobradas_por_medio_pago")
    sql, _ = projection.apply(PAYMENTS, family, decided)
    assert _columns(sql) == ["payment_type_name", "sales_payment_count", "sales_payments_total"]


def test_metric_chosen_by_the_plan_wins():
    family, decided = _shape("¿Cómo fueron los cobros por medio de pago?", "ventas_cobradas_por_medio_pago",
                             metric="sales_payment_count")
    sql, _ = projection.apply(PAYMENTS, family, decided)
    assert _columns(sql) == ["payment_type_name", "sales_payment_count"]


def test_accounting_and_scalar_families_are_never_touched():
    for family in CATALOG.families if hasattr(CATALOG, "families") else []:
        if family.contable or family.shape not in ("agrupada", "ranking"):
            assert projection.decide("¿Cuál fue el total?", family) is None


def test_unparseable_or_star_sql_is_left_unchanged():
    family, decided = _shape("¿Cuál fue el importe total?", "ventas_facturadas_por_comprobante")
    assert projection.apply("SELECT * FROM sales_invoice", family, decided) == ("SELECT * FROM sales_invoice", None)
    assert projection.apply("no es sql (", family, decided)[1] is None


# --------------------------------------------------------------------------- referencias PCGE (AI_INTEGRAL=cuentas)

@pytest.mark.parametrize("message,scope,prefix", [
    ("¿Cuál fue el saldo neto del elemento contable 2 en febrero de 2026?", "elemento", "2"),
    ("Saldo de la cuenta contable 70 en marzo", "cuenta", "70"),
    ("Movimientos de la clase 6 del plan contable", "elemento", "6"),
    ("Total del elemento 7 del PCGE en julio", "elemento", "7"),
])
def test_extended_account_refs(message, scope, prefix):
    ref = parse_account_ref(message, extended=True)
    assert ref is not None and (ref.scope, ref.prefix) == (scope, prefix)


def test_extended_is_opt_in():
    assert parse_account_ref("saldo neto del elemento contable 2 en febrero") is None


@pytest.mark.parametrize("message", [
    "¿Cuánto hay en la cuenta corriente?",
    "Tengo 3 cuentas por cobrar",
    "Saldo de la cuenta contable 40111",  # 5 dígitos: ruta de saldo de cuenta (código exacto)
])
def test_extended_account_refs_no_false_positives(message):
    assert parse_account_ref(message, extended=True) is None


# --------------------------------------------------------------------------- ruta libre: identificadores internos

def test_free_route_drops_identifier_when_a_name_is_present():
    sql = ("SELECT p.id AS product_id, p.name AS product_name, SUM(im.quantity) AS total_quantity "
           "FROM inventory_movement AS im JOIN product AS p ON p.id = im.product_id GROUP BY p.id, p.name")
    out, reason = projection.drop_identifiers(sql)
    assert _columns(out) == ["product_name", "total_quantity"]
    assert "GROUP BY p.id, p.name" in out and "product_id" in reason


@pytest.mark.parametrize("sql", [
    # Sin nombre legible: el identificador es la única etiqueta.
    "SELECT im.product_id AS product_id, SUM(im.quantity) AS q FROM inventory_movement AS im GROUP BY im.product_id",
    # DISTINCT: quitar la columna cambiaría las filas.
    "SELECT DISTINCT p.id AS product_id, p.name AS name FROM product AS p",
    # El orden usa el identificador.
    "SELECT p.id AS product_id, p.name AS name FROM product AS p ORDER BY product_id",
    # Un código contable no es un identificador interno.
    "SELECT je.code AS entry_code, je.entry_date AS d FROM journal_entry AS je",
])
def test_free_route_keeps_identifier_when_needed(sql):
    assert projection.drop_identifiers(sql) == (sql, None)


def test_identifier_question_is_detected():
    assert projection.ASKS_IDENTIFIER_RE.search("Dame el id y el nombre de cada producto")
    assert not projection.ASKS_IDENTIFIER_RE.search("¿Qué productos tuvieron mermas?")
