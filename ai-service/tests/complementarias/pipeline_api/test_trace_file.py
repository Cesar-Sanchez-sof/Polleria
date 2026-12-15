"""Bitácora local de trazas (``AI_TRACE_FILE``) y año explícito en el resolvedor de períodos."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import guards  # noqa: F401

from ai_service.audit.trace_file import SENSITIVE_PLACEHOLDER, TraceFileWriter
from ai_service.orchestrator.periods import resolve_period
from test_metric_route import ask, build


class TraceFileTest(unittest.TestCase):
    def test_writes_question_route_and_calculation_without_user(self) -> None:
        orch, _, _ = build()
        out = ask(orch, "¿Cuáles fueron los ingresos operativos de noviembre de 2026?")
        raw = json.dumps({"mensaje": "¿Cuáles fueron los ingresos operativos de noviembre de 2026?", "usuario": {"id": 1}})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trazas.jsonl"
            TraceFileWriter(path).write(out, raw, canal="proxy")
            entry = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(entry["pregunta"], "¿Cuáles fueron los ingresos operativos de noviembre de 2026?")
        self.assertEqual(entry["ruta"], "metrica")
        self.assertIn("formula", entry["calculo"])
        self.assertTrue(entry["calculo"]["desglose"][0])
        self.assertNotIn("usuario", entry)
        self.assertIn("sql_validado", entry)

    def test_sensitive_question_is_not_stored(self) -> None:
        from ai_service.audit import trace_file

        for text in ("ventas del cliente juan.perez@gmail.com", "pedidos del DNI 45678912"):
            self.assertEqual(trace_file._message(json.dumps({"mensaje": text})), SENSITIVE_PLACEHOLDER)
        self.assertEqual(trace_file._message(json.dumps({"mensaje": "ventas de noviembre"})), "ventas de noviembre")


class YearPeriodTest(unittest.TestCase):
    def setUp(self) -> None:
        from ai_service.orchestrator.periods import YEAR_PERIODS

        YEAR_PERIODS["enabled"] = True
        self.addCleanup(YEAR_PERIODS.__setitem__, "enabled", False)

    def test_disabled_keeps_previous_behavior(self) -> None:
        from ai_service.orchestrator.periods import YEAR_PERIODS

        YEAR_PERIODS["enabled"] = False
        self.assertIsNone(resolve_period("resultado del ejercicio 2026", date(2026, 11, 25)))

    def test_explicit_year(self) -> None:
        ref = date(2026, 11, 25)
        for text in ("resultado del ejercicio 2026", "utilidad del año 2026", "ventas en 2025", "durante 2026"):
            period = resolve_period(text, ref)
            self.assertIsNotNone(period, text)
            self.assertEqual((period.desde.month, period.desde.day, period.hasta.month, period.hasta.day), (1, 1, 12, 31))

    def test_month_with_year_wins(self) -> None:
        period = resolve_period("ventas de noviembre de 2026", date(2026, 11, 25))
        self.assertEqual((period.desde, period.hasta), (date(2026, 11, 1), date(2026, 11, 30)))


if __name__ == "__main__":
    unittest.main()
