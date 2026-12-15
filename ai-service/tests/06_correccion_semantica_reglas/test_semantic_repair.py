"""Validación semántica ampliada (``AI_SEMANTIC_REPAIR``): fan-out de JOIN y totales sin filas."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import json
import unittest

import guards  # noqa: F401

from ai_service.sqlgen.totals import coalesce_totals
from ai_service.validation.fanout import join_fanout


class FanoutTest(unittest.TestCase):
    def test_sum_of_one_side_after_joining_many(self) -> None:
        sql = ("SELECT SUM(si.total_amount) AS a, SUM(sp.amount) AS b FROM sales_invoice AS si "
               "LEFT JOIN sales_payment AS sp ON sp.sales_invoice_id = si.id")
        self.assertEqual(join_fanout(sql), [("sales_invoice", "sales_payment")])

    def test_reverse_condition_order(self) -> None:
        sql = "SELECT AVG(p.price) FROM product p JOIN order_item oi ON p.id = oi.product_id"
        self.assertEqual(join_fanout(sql), [("product", "order_item")])

    def test_safe_patterns(self) -> None:
        safe = [
            "SELECT SUM(oi.subtotal) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id",
            "SELECT COUNT(DISTINCT si.id) FROM sales_invoice si JOIN sales_payment sp ON sp.sales_invoice_id = si.id",
            "SELECT COUNT(*) FROM sales_invoice si JOIN sales_payment sp ON sp.sales_invoice_id = si.id",
            "SELECT SUM(jed.debit) FROM journal_entry_detail jed JOIN journal_entry je ON je.id = jed.entry_id",
            "WITH p AS (SELECT sp.sales_invoice_id, SUM(sp.amount) AS s FROM sales_payment sp GROUP BY sp.sales_invoice_id) "
            "SELECT SUM(si.total_amount), SUM(p.s) FROM sales_invoice si LEFT JOIN p ON p.sales_invoice_id = si.id",
            "SELECT SUM(si.total_amount) FROM sales_invoice si WHERE si.id IN (SELECT sp.sales_invoice_id FROM sales_payment sp)",
            "not sql at all",
        ]
        for sql in safe:
            self.assertEqual(join_fanout(sql), [], sql)

    def test_grouped_by_many_side_is_safe(self) -> None:
        # Benchmark 350 (TEST-007…322): pedidos por mesa; cada grupo es una mesa, no se duplica nada.
        safe = [
            "SELECT dt.id, dt.number, COUNT(so.id) FROM sales_order so JOIN order_table ot ON ot.order_id = so.id "
            "JOIN dining_table dt ON dt.id = ot.table_id GROUP BY dt.id, dt.number",
            "SELECT ot.table_id, COUNT(so.id) FROM sales_order so JOIN order_table ot ON ot.order_id = so.id "
            "GROUP BY ot.table_id",
        ]
        for sql in safe:
            self.assertEqual(join_fanout(sql), [], sql)
        risky = ("SELECT si.customer_id, SUM(si.total_amount) FROM sales_invoice si "
                 "JOIN sales_payment sp ON sp.sales_invoice_id = si.id GROUP BY si.customer_id")
        self.assertEqual(join_fanout(risky), [("sales_invoice", "sales_payment")])


class CoalesceTotalsTest(unittest.TestCase):
    def test_scalar_sum_is_wrapped(self) -> None:
        sql, changed = coalesce_totals("SELECT SUM(jed.credit) AS total FROM journal_entry_detail AS jed")
        self.assertTrue(changed)
        self.assertIn("COALESCE(SUM(jed.credit), 0) AS total", sql)

    def test_untouched_cases(self) -> None:
        for sql in ("SELECT b, SUM(a.x) AS t FROM a GROUP BY b", "SELECT AVG(a.x) AS m FROM a",
                    "SELECT COALESCE(SUM(a.x), 0) AS t FROM a", "SELECT MAX(a.x) FROM a"):
            self.assertEqual(coalesce_totals(sql), (sql, False), sql)

    def test_unaliased_keeps_postgres_name(self) -> None:
        self.assertEqual(coalesce_totals("SELECT SUM(a.x) FROM a")[0], "SELECT COALESCE(SUM(a.x), 0) AS sum FROM a")



class NoopFilterTest(unittest.TestCase):
    def test_strip_only_full_enumerations_in_and(self) -> None:
        from pathlib import Path

        from ai_service.sqlgen.modules import load_erp_modules

        modules = load_erp_modules(SERVICE_ROOT / "knowledge" / "erp_modules_v1.json")
        sql, changed = modules.strip_noop_filters(
            "SELECT SUM(cm.amount) FROM cash_movement cm WHERE cm.amount > 0 AND cm.type IN ('INCOME', 'EXPENSE')", ["cash_movement"])
        self.assertTrue(changed)
        self.assertNotIn("IN (", sql)
        for sql in ("SELECT COUNT(*) FROM cash_movement cm WHERE cm.type IN ('INCOME')",
                    "SELECT COUNT(*) FROM cash_movement cm WHERE cm.type IN ('INCOME', 'EXPENSE') OR cm.amount > 5"):
            self.assertFalse(modules.strip_noop_filters(sql, ["cash_movement"])[1], sql)


class ExplainContextTest(unittest.TestCase):
    """``AI_EXPLAIN_CONTEXT``: sin la bandera, el cuerpo hacia OpenAI es idéntico; con ella, lleva la pregunta."""

    def _bodies(self, explain_context: bool, pregunta: str | None):
        from test_openai_provider import PRICE, FakeOpenAI, explain_request

        from ai_service.llm.openai_provider import EXPLAIN_INSTRUCTIONS, OpenAiResponsesProvider

        fake = FakeOpenAI()
        fake.explanation = "Resultado: {{c1}}, {{c2}} y {{c3}}."
        provider = OpenAiResponsesProvider(api_key="sk-test-x", model="m", price=PRICE, account_catalog={},
                                           transport=fake.transport(), explain_context=explain_context)
        request = explain_request()
        if pregunta:
            request = request.model_copy(update={"entrada": request.entrada.model_copy(update={"pregunta": pregunta})})
        provider.complete(request)
        return fake.requests[0], EXPLAIN_INSTRUCTIONS

    def test_disabled_is_unchanged(self) -> None:
        body, base = self._bodies(False, None)
        self.assertEqual(body["instructions"], base)
        self.assertNotIn("pregunta", json.loads(body["input"]))

    def test_enabled_sends_question(self) -> None:
        body, base = self._bodies(True, "¿Cuál es el ingreso total de operaciones?")
        self.assertTrue(body["instructions"].startswith(base) and len(body["instructions"]) > len(base))
        self.assertEqual(json.loads(body["input"])["pregunta"], "¿Cuál es el ingreso total de operaciones?")


if __name__ == "__main__":
    unittest.main()
