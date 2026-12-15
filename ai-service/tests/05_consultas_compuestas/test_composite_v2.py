"""Consultas compuestas v2 (``AI_COMPOSITE=2``) y rangos de período (``AI_PERIOD_RANGES``)."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from ai_service.composite import executor_v2 as v2, plan, rewrite
from ai_service.composite.compute import Value
from ai_service.composite.periods import comparison_periods_v2, is_continuous_range
from ai_service.http.schemas import Figure, Period
from ai_service.orchestrator import periods as base
from ai_service.orchestrator.ports import FinanceResult
from ai_service.sqlgen.modules import load_erp_modules

REF = date(2026, 11, 26)
MODULES = load_erp_modules(SERVICE_ROOT / "knowledge" / "erp_modules_v1.json")


@pytest.fixture
def ranges():
    base.RANGE_PERIODS["enabled"] = True
    yield
    base.RANGE_PERIODS["enabled"] = False


def iso(p):
    return (p.desde.isoformat(), p.hasta.isoformat())


# --------------------------------------------------------------------------- rangos continuos (ruta simple)

@pytest.mark.parametrize("text,expected", [
    ("¿Cuánto se facturó en total de agosto a noviembre de 2026?", ("2026-08-01", "2026-11-30")),
    ("¿Cuánto se compró con comprobante entre enero y junio de 2026?", ("2026-01-01", "2026-06-30")),
    ("¿Cuántos pedidos se registraron durante los últimos seis meses?", ("2026-06-01", "2026-11-26")),
    ("¿Cuánto se facturó durante el trimestre anterior?", ("2026-07-01", "2026-09-30")),
    ("¿Cuánto se ha cobrado desde principios de año?", ("2026-01-01", "2026-11-26")),
    ("ventas del primer trimestre de 2026", ("2026-01-01", "2026-03-31")),
    ("de noviembre a febrero", ("2025-11-01", "2026-02-28")),
])
def test_continuous_ranges(ranges, text, expected):
    assert iso(base.resolve_period(text, REF)) == expected


def test_ranges_are_opt_in():
    assert iso(base.resolve_period("de agosto a noviembre de 2026", REF)) == ("2026-08-01", "2026-08-31")


def test_between_with_comparison_is_two_months(ranges):
    text = "Compara lo cobrado entre octubre y noviembre de 2026"
    assert len(base.compared_months(text, REF)) == 2
    assert base.compared_months("¿Cuánto se cobró entre octubre y noviembre de 2026?", REF) == []


# --------------------------------------------------------------------------- comparación frente a intervalo

def test_monthly_breakdown_expands_all_months():
    cp = comparison_periods_v2("Dame lo cobrado mes a mes de agosto a noviembre de 2026.", REF)
    assert [iso(p)[0] for p in cp.periods] == ["2026-08-01", "2026-09-01", "2026-10-01", "2026-11-01"]
    assert cp.in_progress[-1] is True


def test_interval_without_breakdown_is_not_a_comparison():
    assert comparison_periods_v2("¿Cuánto se facturó en total de agosto a noviembre de 2026?", REF) is None
    assert is_continuous_range("¿Cuánto se facturó en total de agosto a noviembre de 2026?", REF)


def test_quarter_against_month_and_last_months_breakdown():
    cp = comparison_periods_v2("Compara las compras del trimestre anterior con las de octubre de 2026.", REF)
    assert [iso(p) for p in cp.periods] == [("2026-07-01", "2026-09-30"), ("2026-10-01", "2026-10-31")]
    assert len(comparison_periods_v2("cobros de los últimos tres meses mes a mes", REF).periods) == 3


# --------------------------------------------------------------------------- identidad contable

def test_accounting_only_goes_to_metric_route():
    assert v2.accounting_only("¿Cuál fue el margen bruto contable de octubre de 2026?")
    assert not v2.accounting_only("¿En cuánto difieren los ingresos operativos de lo facturado en noviembre de 2026?")
    assert v2.other_concepts("compras con comprobante") == {"compras"}


def test_step_that_swaps_the_concept_is_repaired():
    spec = plan.CompositeSpec.model_validate({"tipo": "combinacion", "pasos": [
        {"id": "p1", "pregunta": "¿Cuánto se cobró en noviembre de 2026?"},
        {"id": "p2", "pregunta": "¿Cuál fue el costo de ventas de noviembre de 2026?"}], "operaciones": []})
    fixed, notes = v2.repair_steps(spec, "Ingresos operativos frente a costo de ventas de noviembre de 2026", REF)
    assert "ingresos operativos" in fixed.pasos[0].pregunta and "noviembre de 2026" in fixed.pasos[0].pregunta
    assert fixed.pasos[1].pregunta == spec.pasos[1].pregunta and notes


def test_steps_with_requested_concepts_are_kept():
    spec = plan.CompositeSpec.model_validate({"tipo": "combinacion", "pasos": [
        {"id": "p1", "pregunta": "¿Cuáles fueron los ingresos operativos de noviembre de 2026?"},
        {"id": "p2", "pregunta": "¿Cuánto se facturó en noviembre de 2026?"}], "operaciones": []})
    fixed, notes = v2.repair_steps(spec, "Ingresos operativos frente a lo facturado en noviembre de 2026", REF)
    assert fixed == spec and not notes


# --------------------------------------------------------------------------- filtros obligatorios

@pytest.mark.parametrize("question,values", [
    ("¿Cuánto se cobró en Efectivo en noviembre de 2026?", {"Efectivo"}),
    ("¿Cuántos pedidos se cerraron en noviembre de 2026?", {"Closed"}),
    ("¿Cuánto se gastó en servicios para eventos en 2026?", {"EventServices"}),
    ("Haber de la cuenta 701 en octubre", {"701"}),
    ("¿Cuánto se facturó con boletas en octubre de 2026?", {"Boleta"}),
    ("¿Cuánto se cobró por cada medio de pago en octubre de 2026?", set()),  # desglose, no filtro
])
def test_required_filters(question, values):
    assert {v for _d, _t, _c, v in v2.required_filters(question, MODULES)} == values


def test_literal_applied():
    sql = "SELECT SUM(sp.amount) AS t FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Efectivo'"
    assert v2.literal_applied(sql, "Efectivo") and not v2.literal_applied(sql, "Yape")
    assert v2.literal_applied("SELECT SUM(d.credit) AS h FROM x WHERE a.code LIKE '701%'", "701")


def test_focus_value_is_taken_from_the_focused_group():
    figs = (Figure(marcador="c1", valor=Decimal("3580.70"), unidad="PEN", origen="executor"),
            Figure(marcador="c2", valor=Decimal("4303.80"), unidad="PEN", origen="motor"))
    r = FinanceResult(figures=figs, labels={"c1": "Efectivo · Cobrado", "c2": "Total del período · Cobrado"}, primary=("c1",))
    assert v2.focus_value(r, "Efectivo")[0] == Value(Decimal("3580.70"), "PEN")


# --------------------------------------------------------------------------- comparaciones agrupadas

GROUPED = ("SELECT pt.name AS payment_type_name, SUM(sp.amount) AS sales_payments_total FROM public.sales_payment AS sp "
           "JOIN public.payment_type AS pt ON pt.id = sp.payment_type_id WHERE sp.paid_at >= CAST('2026-10-01' AS DATE) "
           "AND sp.paid_at < CAST('2026-11-01' AS DATE) GROUP BY pt.name LIMIT 200")


def test_grouped_columns_and_key_join():
    keys, metrics = rewrite.grouped_columns(GROUPED)
    assert keys == ["payment_type_name"] and metrics == ["sales_payments_total"]
    joined = rewrite.full_join([GROUPED, GROUPED], keys, metrics)
    assert "FULL OUTER JOIN" in joined and 't1."payment_type_name" = t2."payment_type_name"' in joined
    assert "UNION" not in joined.upper()


def test_grouped_join_passes_the_real_validator():
    import ai_service.assembly as a
    from ai_service.validation.allowlist import load_allowlist

    validator = a.SqlValidator(load_allowlist(SERVICE_ROOT / "knowledge" / "allowlist.readonly_erp.json"))
    keys, metrics = rewrite.grouped_columns(GROUPED)
    assert validator.validate(rewrite.full_join([GROUPED, GROUPED], keys, metrics), "contador_demo").approved


# --------------------------------------------------------------------------- verificación y textos

def test_missing_operations_are_reported():
    assert v2.missing_operations("¿Qué porcentaje de lo facturado se cobró?", set(), {"PEN"}) == ["el porcentaje pedido"]
    assert v2.missing_operations("¿Qué porcentaje de lo facturado se cobró?", {"porcentaje"}, {"PEN", "%"}) == []
    assert v2.missing_operations("¿Cuánto se facturó?", set(), {"PEN"}) == []


def test_plain_meanings_fit_the_explainer_contract():
    text = v2.plain("Total del período · " + "x" * 200 + " 2026 {c1}")
    assert len(text) <= 90 and not any(ch.isdigit() for ch in text) and "{" not in text


def test_v1_instructions_unchanged_and_v2_extends_them():
    assert plan.instructions(1) == plan.INSTRUCTIONS
    assert plan.instructions(2).startswith(plan.INSTRUCTIONS) and len(plan.instructions(2)) > len(plan.INSTRUCTIONS)


def test_grouped_detection_through_family_projection_wrapper():
    wrapped = ('SELECT "proyeccion"."payment_type_name" AS "payment_type_name", "proyeccion"."sales_payments_total" AS '
               '"sales_payments_total" FROM (SELECT pt.id AS payment_type_id, pt.name AS payment_type_name, COUNT(sp.id) AS '
               'sales_payment_count, SUM(sp.amount) AS sales_payments_total FROM public.sales_payment AS sp JOIN '
               'public.payment_type AS pt ON pt.id = sp.payment_type_id GROUP BY pt.id, pt.name LIMIT 200) AS proyeccion')
    assert rewrite.grouped_columns(wrapped) == (["payment_type_name"], ["sales_payments_total"])
    collapsed = 'SELECT COALESCE(SUM("proyeccion"."t"), 0) AS "t" FROM (SELECT v AS v, SUM(x) AS t FROM a GROUP BY v) AS proyeccion'
    assert rewrite.grouped_columns(collapsed) is None and rewrite.single_row_columns(collapsed) == ["t"]


def test_from_to_with_comparison_cue_compares_endpoints(ranges):
    assert len(base.compared_months("¿Cuánto aumentó el costo de ventas de octubre a noviembre de 2026?", REF)) == 2
    cp = comparison_periods_v2("¿Cómo cambió lo facturado de octubre a noviembre de 2026?", REF)
    assert [iso(p)[0] for p in cp.periods] == ["2026-10-01", "2026-11-01"]
    assert iso(base.resolve_period("¿Cuánto se facturó de agosto a noviembre de 2026?", REF)) == ("2026-08-01", "2026-11-30")


def test_filter_on_a_table_the_query_does_not_read_is_not_injected():
    from ai_service.llm.provider import FreeQuery
    from ai_service.orchestrator.pipeline import _with_required_filters

    free = FreeQuery(modulo="caja", tablas=["cash_session"], intent="aggregate", subject="cash_session", metrics=["sales_cash"])
    required = (("Efectivo", "payment_type", "name", "Efectivo"),)
    assert _with_required_filters(free, required).filters == []
    free2 = free.model_copy(update={"tablas": ["sales_payment", "payment_type"]})
    assert [f.value for f in _with_required_filters(free2, required).filters] == ["Efectivo"]


def test_named_value_for_results_without_primary():
    figs = (Figure(marcador="c1", valor=Decimal("-3652.35"), unidad="PEN", origen="executor"),
            Figure(marcador="c2", valor=Decimal("0.00"), unidad="PEN", origen="executor"),
            Figure(marcador="c3", valor=Decimal("3652.35"), unidad="PEN", origen="executor"))
    r = FinanceResult(figures=figs, labels={"c1": "Saldo", "c2": "Total debe", "c3": "Total haber"})
    assert v2.named_value(r, "¿Cuál fue el haber de la cuenta 701 en noviembre?")[0].valor == Decimal("3652.35")
    assert v2.named_value(r, "¿Cuánto vendimos?") is None


def test_period_shapes_ignore_only_dates():
    a = "SELECT SUM(cs.sales_cash) AS t FROM cash_session cs WHERE cs.closed_at >= '2026-10-01 00:00:00' AND cs.closed_at < '2026-11-01'"
    b = a.replace("2026-10-01", "2026-11-01").replace("< '2026-11-01'", "< '2026-12-01'")
    assert v2._shape(a) == v2._shape(b)
    assert v2._shape(a) != v2._shape(a.replace("closed_at", "opened_at"))
