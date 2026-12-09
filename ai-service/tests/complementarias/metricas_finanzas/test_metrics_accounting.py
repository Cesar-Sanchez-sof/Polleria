"""Paridad con el Estado de Resultados del ERP (``lib/accounting/income-statement.test.ts``) y reglas PCGE."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import unittest
from datetime import date
from decimal import Decimal

from ai_service.http.schemas import Period
from ai_service.metrics.accounting import (
    AccountBalance,
    income_statement,
    is_detail_account,
    line_of,
    nature_of,
    parse_account_ref,
)
from ai_service.metrics.catalog import (
    METRICS,
    account_group_sql,
    compute_account_group,
    compute_metric,
    detect_metric,
    income_statement_sql,
)
from ai_service.validation.allowlist import load_allowlist
from ai_service.validation.validator import SqlValidator

D = Decimal

# Mismo escenario que SCENARIO_REFERENCE del ERP (movimientos agregados por cuenta).
SCENARIO = [
    ("701", 0, 970), ("709", 50, 0), ("691", 400, 0), ("95", 60, 0), ("94", 100, 0), ("75", 0, 500),
    ("776", 0, 10), ("676", 5, 0), ("771", 0, 20), ("673", 15, 0), ("88", 100, 0), ("621", 500, 0),
    ("421", 0, 999), ("7", 0, 123),
]


def balances(items=SCENARIO):
    return [AccountBalance(code=c, name=f"Cuenta {c}", type="", debit=D(str(d)), credit=D(str(h))) for c, d, h in items]


def rows(items):
    return [{"account_code": c, "account_name": n, "account_type": t, "total_debit": d, "total_credit": h}
            for c, n, t, d, h in items]


PERIOD = Period(desde=date(2026, 11, 1), hasta=date(2026, 11, 30))


class IncomeStatementParityTest(unittest.TestCase):
    def test_reference_scenario_matches_erp(self) -> None:
        s = income_statement(balances())
        self.assertEqual(s.operating_income, D("920.00"))
        self.assertEqual(s.cost_of_sales, D("400.00"))
        self.assertEqual(s.gross_profit, D("520.00"))
        self.assertEqual(s.operating_expenses, D("160.00"))
        self.assertEqual(s.operating_profit, D("360.00"))
        self.assertEqual(s.other_net, D("500.00"))
        self.assertEqual(s.exchange_net, D("5.00"))
        self.assertEqual(s.financial_income, D("20.00"))
        self.assertEqual(s.financial_expenses, D("15.00"))
        self.assertEqual(s.result_before_taxes, D("870.00"))
        self.assertEqual(s.income_tax, D("100.00"))
        self.assertEqual(s.net_profit, D("770.00"))

    def test_classification_matches_line_of(self) -> None:
        self.assertFalse(is_detail_account("7"))
        self.assertTrue(is_detail_account("70"))
        expected = {"70": "ingresos_ordinarios", "704": "ingresos_ordinarios", "709": "devoluciones",
                    "709001": "devoluciones", "74": "descuentos", "771": "ingresos_financieros",
                    "776": "diferencia_cambio_ingreso", "673": "gastos_financieros", "676": "diferencia_cambio_gasto",
                    "659": "otros_gastos", "88": "impuesto_renta", "691": "costo_ventas"}
        for code, line in expected.items():
            self.assertEqual(line_of(code), line, code)
        for code in ("101", "421", "60", "601", "611", "621", "631"):
            self.assertIsNone(line_of(code), code)

    def test_nature(self) -> None:
        self.assertEqual(nature_of("701"), "acreedora")
        self.assertEqual(nature_of("709001"), "deudora")  # correctora dentro del elemento 7
        self.assertEqual(nature_of("74"), "deudora")
        self.assertEqual(nature_of("691"), "deudora")
        self.assertEqual(nature_of("421"), "acreedora")
        self.assertEqual(nature_of("101"), "deudora")

    def test_empty_is_zero_not_null(self) -> None:
        s = income_statement([])
        self.assertEqual(s.net_profit, D("0.00"))
        self.assertEqual(s.operating_income, D("0.00"))


class AccountRefTest(unittest.TestCase):
    def test_element_vs_account(self) -> None:
        cases = {
            "¿Cuál es el total de ingresos de la cuenta número 7?": ("elemento", "7"),
            "ingresos del elemento 7 en octubre": ("elemento", "7"),
            "saldo de la clase 6": ("elemento", "6"),
            "cuenta N° 7": ("elemento", "7"),
            "saldo de la cuenta 70 en noviembre": ("cuenta", "70"),
            "movimientos de las cuentas 12": ("cuenta", "12"),
        }
        for text, (scope, prefix) in cases.items():
            ref = parse_account_ref(text)
            self.assertIsNotNone(ref, text)
            self.assertEqual((ref.scope, ref.prefix), (scope, prefix), text)

    def test_three_digits_keep_existing_route(self) -> None:
        self.assertIsNone(parse_account_ref("saldo de la cuenta 101 en octubre"))
        self.assertIsNone(parse_account_ref("cuenta 40111"))
        self.assertIsNone(parse_account_ref("¿cuántas cuentas contables hay?"))
        self.assertIsNone(parse_account_ref("ventas de 2026"))


class DetectionTest(unittest.TestCase):
    def test_synonyms(self) -> None:
        cases = {
            "¿Cuál es el ingreso total de operaciones?": "ingresos_operativos",
            "ingresos operativos de noviembre": "ingresos_operativos",
            "ingresos de actividades ordinarias": "ingresos_operativos",
            "¿cuál fue la utilidad bruta de octubre?": "utilidad_bruta",
            "resultado del ejercicio 2026": "utilidad_neta",
            "utilidad neta del año": "utilidad_neta",
            "costo de ventas de noviembre": "costo_ventas",
            "margen bruto de octubre": "margen_bruto",
            "muéstrame el estado de resultados": "estado_resultados",
            "utilidad operativa": "utilidad_operativa",
        }
        for text, metric in cases.items():
            found = detect_metric(text)
            self.assertIsNotNone(found, text)
            self.assertEqual(found.id, metric, text)

    def test_not_hijacking_other_modules(self) -> None:
        for text in ("¿cuánto vendimos en noviembre?", "ingresos de caja de hoy", "ventas por medio de pago",
                     "productos más vendidos", "total de ingresos por ventas", "compras del mes"):
            self.assertIsNone(detect_metric(text), text)

    def test_interpreter_indicator_is_used(self) -> None:
        self.assertEqual(detect_metric("¿cómo nos fue?", "utilidad neta").id, "utilidad_neta")


class ComputeTest(unittest.TestCase):
    def test_operating_income_with_contra_account(self) -> None:
        data = rows([("701", "Ventas", "Ingreso", "0", "4096.58"), ("709001", "Prueba", "Activo", "200", "0"),
                     ("691", "Costo", "Costo", "100", "0")])
        out = compute_metric(METRICS["ingresos_operativos"], data, "noviembre de 2026")
        values = {f.marcador: f.valor for f in out.result.figures}
        self.assertEqual(values["c1"], D("3896.58"))
        self.assertEqual(values["c2"], D("4096.58"))
        self.assertEqual(values["c3"], D("200.00"))
        self.assertTrue(any("709001" in l for l in out.limitations))  # tipo Activo en el elemento 7

    def test_margin_division_by_zero(self) -> None:
        out = compute_metric(METRICS["margen_bruto"], [], "noviembre de 2026")
        self.assertFalse(any(f.unidad == "%" for f in out.result.figures))
        self.assertTrue(any("división entre cero" in l for l in out.limitations))

    def test_margin_value(self) -> None:
        data = rows([("701", "Ventas", "Ingreso", "0", "1000"), ("691", "Costo", "Costo", "400", "0")])
        out = compute_metric(METRICS["margen_bruto"], data, "x")
        self.assertEqual(out.result.figures[0].valor, D("60.00"))
        self.assertEqual(out.result.figures[0].unidad, "%")

    def test_element_seven(self) -> None:
        ref = parse_account_ref("cuenta 7")
        data = rows([("7", "Ingresos", "Ingreso", "0", "123"), ("701", "Ventas", "Ingreso", "0", "4096.58"),
                     ("709001", "Prueba", "Activo", "200", "0")])
        out = compute_account_group(ref, data)
        values = {f.marcador: f.valor for f in out.result.figures}
        self.assertEqual(values["c1"], D("3896.58"))  # haber − debe sin la cabecera
        self.assertEqual(values["c2"], D("200.00"))
        self.assertEqual(values["c3"], D("4096.58"))
        self.assertEqual(values["c5"], D("200.00"))  # 709001 se salda por debe − haber
        self.assertTrue(any("cabecera" in l for l in out.limitations))
        labels = out.result.labels
        self.assertIn("709001", labels["c5"])

    def test_no_rows_is_no_data(self) -> None:
        out = compute_account_group(parse_account_ref("cuenta 75"), [])
        self.assertTrue(out.result.no_data)


class TemplateSqlTest(unittest.TestCase):
    """Las plantillas pasan el SQL Validator real con el rol de la allowlist de solo lectura."""

    @classmethod
    def setUpClass(cls) -> None:
        from pathlib import Path

        path = SERVICE_ROOT / "knowledge" / "allowlist.readonly_erp.json"
        cls.validator = SqlValidator(load_allowlist(path))

    def test_templates_are_approved(self) -> None:
        for sql in (income_statement_sql(PERIOD), account_group_sql("7", PERIOD), account_group_sql("70", PERIOD)):
            verdict = self.validator.validate(sql, "contador_demo")
            self.assertTrue(verdict.approved, (sql, verdict.reasons))
            self.assertIn("status = TRUE", verdict.normalized_sql)

    def test_prefix_is_validated(self) -> None:
        with self.assertRaises(ValueError):
            account_group_sql("7' OR '1'='1", PERIOD)


if __name__ == "__main__":
    unittest.main()
