"""Consultas compuestas (``AI_COMPOSITE``): plan, períodos, cálculo, reescritura de fechas y contrato del intérprete."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
import sqlglot

from ai_service.composite import compute, plan, rewrite
from ai_service.composite.compute import Value
from ai_service.composite.executor import step_value, swap_period
from ai_service.composite.periods import comparison_periods
from ai_service.http.schemas import Figure, Period
from ai_service.llm.openai_provider import OpenAiResponsesProvider, interpret_schema
from ai_service.orchestrator.ports import FinanceResult

REF = date(2026, 11, 26)  # jueves


def P(a: str, b: str) -> Period:
    return Period(desde=date.fromisoformat(a), hasta=date.fromisoformat(b))


# --------------------------------------------------------------------------- períodos

@pytest.mark.parametrize("text,expected", [
    ("¿Cuánto más se cobró en noviembre que en octubre de 2026?", [("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-26")]),
    ("Compara septiembre, octubre y noviembre de 2026", [("2026-09-01", "2026-09-30"), ("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-26")]),
    ("¿Cuánto se facturó este mes frente al mes anterior?", [("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-26")]),
    ("noviembre de 2026 frente al mes anterior", [("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-26")]),
    ("Compara esta semana con la semana anterior", [("2026-11-16", "2026-11-22"), ("2026-11-23", "2026-11-26")]),
    ("Compara 2025 con 2026", [("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-11-26")]),
    ("del 01/10/2026 al 15/10/2026 frente al del 01/11/2026 al 15/11/2026",
     [("2026-10-01", "2026-10-15"), ("2026-11-01", "2026-11-15")]),
])
def test_comparison_periods(text, expected):
    cp = comparison_periods(text, REF)
    assert cp is not None
    assert [(p.desde.isoformat(), p.hasta.isoformat()) for p in cp.periods] == expected


def test_in_progress_period_is_flagged():
    cp = comparison_periods("octubre y noviembre de 2026", REF)
    assert cp.in_progress == (False, True) and cp.mixed_completeness
    assert cp.labels[1].endswith("(en curso)")


@pytest.mark.parametrize("text", ["Compara las ventas con el período anterior.", "¿Cuánto crecieron las compras?",
                                  "ventas de noviembre de 2026", "diciembre de 2026 y noviembre de 2026"])
def test_ambiguous_or_future_periods_return_none(text):
    assert comparison_periods(text, REF) is None


# --------------------------------------------------------------------------- cálculo

def V(x, u="PEN"):
    return Value(Decimal(str(x)), u)


def test_operations_with_decimal():
    assert compute.apply("diferencia", [V("4303.80"), V("1200.10")]).valor == Decimal("3103.70")
    assert compute.apply("variacion", [V("100"), V("125")]).valor == Decimal("25.00")
    assert compute.apply("variacion", [V("200"), V("150")]).valor == Decimal("-25.00")
    assert compute.apply("porcentaje", [V("1"), V("3")]).valor == Decimal("33.33")
    assert compute.apply("margen", [V("1000"), V("600")]).valor == Decimal("40.00")
    assert compute.apply("razon", [V("10"), V("4")]) == Value(Decimal("2.50"), "N")
    assert compute.apply("promedio", [V("1"), V("2"), V("4")]).valor == Decimal("2.33")
    assert compute.apply("suma", [V("0.105"), V("0.105")]).valor == Decimal("0.21")


def test_division_by_zero_and_missing_values_are_not_invented():
    assert compute.apply("variacion", [V("0"), V("5")]) == Value(None, "%", "el valor base es cero")
    assert compute.apply("porcentaje", [V("5"), V("0")]).valor is None
    assert compute.apply("diferencia", [Value(None, "PEN", "sin datos"), V("5")]).motivo == "sin datos"


def test_incompatible_units_are_not_combined():
    out = compute.apply("suma", [V("10", "N"), V("20", "PEN")])
    assert out.valor is None and out.motivo == "unidades incompatibles"


# --------------------------------------------------------------------------- plan tipado

def spec(**kw):
    base = {"tipo": "combinacion", "pasos": [{"id": "p1", "pregunta": "¿Cuánto se facturó en noviembre de 2026?"},
                                             {"id": "p2", "pregunta": "¿Cuánto se cobró en noviembre de 2026?"}],
            "operaciones": [{"id": "o1", "tipo": "porcentaje", "entradas": ["p2", "p1"], "etiqueta": ""}]}
    base.update(kw)
    return plan.CompositeSpec.model_validate(base)


def test_valid_plan():
    assert plan.validate(spec()).operaciones[0].tipo == "porcentaje"


@pytest.mark.parametrize("ops,code", [
    ([{"id": "o1", "tipo": "diferencia", "entradas": ["p1", "p3"], "etiqueta": ""}], "COMPOSITE_BAD_REFERENCE"),
    ([{"id": "o1", "tipo": "diferencia", "entradas": ["p1", "o2"], "etiqueta": ""},
      {"id": "o2", "tipo": "suma", "entradas": ["p1", "p2"], "etiqueta": ""}], "COMPOSITE_BAD_REFERENCE"),  # hacia adelante
    ([{"id": "o1", "tipo": "variacion", "entradas": ["p1"], "etiqueta": ""}], "COMPOSITE_BAD_ARITY"),
    ([{"id": "p1", "tipo": "suma", "entradas": ["p1", "p2"], "etiqueta": ""}], None),  # id de operación inválido
])
def test_invalid_plans_are_rejected(ops, code):
    if code is None:
        with pytest.raises(Exception):
            spec(operaciones=ops)
        return
    with pytest.raises(plan.PlanError) as err:
        plan.validate(spec(operaciones=ops))
    assert err.value.code == code


def test_period_comparison_needs_one_step_and_ignores_operations():
    s = plan.CompositeSpec.model_validate({"tipo": "comparacion_periodos", "pasos": [{"id": "p1", "pregunta": "¿Cuánto se cobró en octubre de 2026?"}],
                                           "operaciones": [{"id": "o1", "tipo": "suma", "entradas": ["p1", "p1"], "etiqueta": ""}]})
    assert plan.validate(s).operaciones == []
    with pytest.raises(plan.PlanError):
        plan.validate(spec(tipo="comparacion_periodos"))


@pytest.mark.parametrize("question", ["DROP TABLE x; SELECT 1", "dame {{c1}}", "el DNI 12345678 del cliente"])
def test_step_questions_are_sanitized(question):
    with pytest.raises(Exception):
        plan.CompositeStep(id="p1", pregunta=question)


# --------------------------------------------------------------------------- reescritura de fechas

SQL = ("SELECT COALESCE(SUM(sp.amount), 0) AS total FROM public.sales_payment AS sp WHERE sp.paid_at >= "
       "CAST('2026-10-01 00:00:00' AS TIMESTAMP) AND sp.paid_at < CAST('2026-11-01 00:00:00' AS TIMESTAMP) LIMIT 200")


def test_rewrite_keeps_filters_and_moves_dates():
    out = rewrite.with_period(SQL, P("2026-10-01", "2026-10-31"), P("2026-11-01", "2026-11-26"))
    assert "'2026-11-01 00:00:00'" in out and "'2026-11-27 00:00:00'" in out and "2026-10" not in out


def test_rewrite_inclusive_end_and_refusal():
    sql = "SELECT SUM(x) AS t FROM a WHERE d >= DATE '2026-10-01' AND d <= DATE '2026-10-31'"
    out = rewrite.with_period(sql, P("2026-10-01", "2026-10-31"), P("2025-01-01", "2025-12-31"))
    assert "'2025-01-01'" in out and "'2025-12-31'" in out
    assert rewrite.with_period("SELECT SUM(x) AS t FROM a", P("2026-10-01", "2026-10-31"), P("2026-11-01", "2026-11-30")) is None


def test_single_row_detection_and_cross_join():
    assert rewrite.single_row_columns(SQL) == ["total"]
    assert rewrite.single_row_columns("SELECT t, SUM(x) AS s FROM a GROUP BY t") is None
    joined = rewrite.cross_join([SQL, SQL], ["total"])
    assert sqlglot.parse_one(joined, read="postgres").find(sqlglot.exp.Union) is None
    assert rewrite.split_row({"p1__total": "1.00", "p2__total": "2.00"}, 2, ["total"]) == [[{"total": "1.00"}], [{"total": "2.00"}]]


def test_swap_period_phrase():
    assert swap_period("¿Cuánto se cobró en octubre de 2026?", P("2026-11-01", "2026-11-30")) == "¿Cuánto se cobró en noviembre de 2026?"
    assert "del 01/11/2026 al 26/11/2026" in swap_period("¿Cuánto se cobró en octubre de 2026?", P("2026-11-01", "2026-11-26"))


# --------------------------------------------------------------------------- valor de un paso

def test_step_value_prefers_period_total():
    figs = (Figure(marcador="c1", valor=Decimal("3"), unidad="N", origen="motor"),
            Figure(marcador="c2", valor=Decimal("150.00"), unidad="PEN", origen="motor"))
    r = FinanceResult(figures=figs, labels={"c1": "Registros devueltos", "c2": "Total · amount"}, primary=("c1", "c2"),
                      meanings={"c2": "total de amount"})
    value, label, _ = step_value(r, "respondida")
    assert value == Value(Decimal("150.00"), "PEN") and label == "Total · amount"


def test_step_value_without_data():
    assert step_value(FinanceResult(no_data=True), "sin_datos")[0].valor is None


# --------------------------------------------------------------------------- contrato del intérprete

def test_schema_and_instructions_unchanged_without_flag():
    fam, con, free = ["f"], ["c"], (["ventas"], ["sales_invoice"])
    assert "compuesta" not in interpret_schema(fam, con, free)["properties"]
    with_flag = interpret_schema(fam, con, free, composite=True)
    assert with_flag["required"][-1] == "compuesta"


def test_to_output_parses_or_drops_the_plan():
    free = (["ventas"], ["sales_invoice"])
    payload = {"intencion": "consulta_financiera", "cuenta": None, "periodo": None, "indicador": None,
               "necesita_aclaracion": False, "consulta": None, "concepto": None, "restringido": False, "historico": False,
               "consulta_libre": None,
               "compuesta": {"tipo": "comparacion_periodos", "pasos": [{"id": "p1", "pregunta": "¿Cuánto se cobró en octubre de 2026?"}],
                             "operaciones": []}}
    required = set(interpret_schema(["f"], ["c"], free, composite=True)["required"])
    payload = {k: payload.get(k) for k in required}
    out = OpenAiResponsesProvider._to_output("interpretar", payload, ["f"], ["c"], free, True)
    assert out.entidades.compuesta.tipo == "comparacion_periodos"
    bad = dict(payload, compuesta={"tipo": "combinacion", "pasos": [{"id": "p1", "pregunta": "a {{c1}} b"}], "operaciones": []})
    assert OpenAiResponsesProvider._to_output("interpretar", bad, ["f"], ["c"], free, True).entidades.compuesta is None


def test_ratio_amount_per_quantity_is_an_amount():
    assert compute.apply("razon", [V("4303.80"), V("75", "N")]) == Value(Decimal("57.38"), "PEN")
    assert compute.apply("razon", [V("10", "N"), V("5")]).motivo == "unidades incompatibles"


@pytest.mark.parametrize("question,expected", [
    ("¿Cuántos pedidos se cancelaron en octubre de 2026?", "Cuántos pedidos se cancelaron"),
    ("¿Cuánto se compró sin comprobante en 2026?", "Cuánto se compró sin comprobante"),
    ("¿Cuánto se cobró del 01/11/2026 al 15/11/2026?", "Cuánto se cobró"),
])
def test_step_subject_has_no_period_or_digits(question, expected):
    from ai_service.composite.executor import subject

    assert subject(question) == expected
