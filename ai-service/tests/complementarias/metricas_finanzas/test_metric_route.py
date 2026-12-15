"""Ruta de métricas del pipeline (``AI_METRICS_CATALOG``): plantilla → validador real → executor → Decimal.

Sin red ni modelos: intérprete y explicador sustitutos; el explicador usa ``render_verified`` (marcadores)."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import secrets
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

import guards  # noqa: F401

from ai_service.audit.masking import Pseudonymizer
from ai_service.explanation.markers import render_verified
from ai_service.orchestrator.pipeline import Orchestrator
from ai_service.orchestrator.ports import Interpretation
from ai_service.simulation.components import InMemoryAuditSink
from ai_service.validation.allowlist import load_allowlist
from ai_service.validation.validator import SqlValidator

ROOT = SERVICE_ROOT
ALLOWLIST = load_allowlist(ROOT / "knowledge" / "allowlist.readonly_erp.json")
ROLE = "contador_demo"
ROWS = [
    {"account_code": "691", "account_name": "Costo de Ventas", "account_type": "Costo", "total_debit": "1000", "total_credit": "0"},
    {"account_code": "701", "account_name": "Ventas", "account_type": "Ingreso", "total_debit": "0", "total_credit": "3652.35"},
    {"account_code": "709001", "account_name": "Prueba", "account_type": "Activo", "total_debit": "200", "total_credit": "0"},
]


class _Interpreter:
    def __init__(self, **kw) -> None:
        self.kw = kw

    def interpret(self, request):
        return Interpretation(intencion="consulta_financiera", **self.kw)


class _Explainer:
    def __init__(self) -> None:
        self.calls = []

    def explain(self, *, figures, consulta=None, meanings=None, text_labels=None, **kw):
        self.calls.append({"consulta": consulta, "meanings": dict(meanings or {})})
        text = " ".join(f"{{{{{f.marcador}}}}}" for f in figures)
        return render_verified(f"Resultado: {text}.", figures, text_labels)


class _Executor:
    def __init__(self, rows) -> None:
        self.rows, self.sql = rows, []

    def execute(self, verdict):
        assert verdict.approved
        self.sql.append(verdict.normalized_sql)
        return list(self.rows)


class _NoGenerator:
    def generate(self, plan, fragments):  # la ruta de métricas nunca llama al modelo de SQL
        raise AssertionError("XiYanSQL no debe invocarse")


class _NoRetriever:
    def retrieve(self, query, k):
        return []


class _NoFinance:
    def compute(self, plan, rows):
        raise AssertionError("motor genérico no usado")


def build(interpretation_kw=None, rows=ROWS, enabled=True):
    explainer, executor = _Explainer(), _Executor(rows)
    orch = Orchestrator(
        interpreter=_Interpreter(**(interpretation_kw or {})), retriever=_NoRetriever(), generator=_NoGenerator(),
        validator=SqlValidator(ALLOWLIST), executor=executor, finance=_NoFinance(), explainer=explainer,
        audit_sink=InMemoryAuditSink(), pseudonymizer=Pseudonymizer(bytes.fromhex(secrets.token_hex(32))),
        allowed_roles=frozenset(ALLOWLIST.roles), clock=lambda: datetime(2026, 11, 25, tzinfo=timezone.utc),
        metrics_catalog=enabled,
    )
    return orch, explainer, executor


def ask(orch, message, trace="traza-metrica-0001"):
    payload = {"id_traza": trace, "usuario": {"id": 1, "rol": ROLE}, "mensaje": message, "contexto": None,
               "historial": [], "fecha_referencia_lima": date(2026, 11, 25).isoformat()}
    return orch.handle(payload, diagnostics=True)


class MetricRouteTest(unittest.TestCase):
    def test_operating_income_november(self) -> None:
        orch, explainer, executor = build()
        out = ask(orch, "¿Cuáles fueron los ingresos operativos de noviembre de 2026?")
        body = out.body
        self.assertEqual(body.estado, "respondida", body.texto)
        self.assertEqual(body.cifras[0].valor, __import__("decimal").Decimal("3452.35"))
        self.assertEqual(out.trace.ruta, "metrica")
        self.assertEqual(out.trace.consulta, "ingresos_operativos")
        self.assertIn("2026-11-01", executor.sql[0])
        self.assertIn("2026-11-30", executor.sql[0])
        self.assertIn("709001", body.texto)  # limitación visible: tipo Activo en el elemento 7
        self.assertEqual({l.marcador for l in body.detalle.etiquetas}, {f.marcador for f in body.cifras})
        self.assertNotRegex(explainer.calls[0]["consulta"], r"\d")

    def test_element_seven_without_period_asks(self) -> None:
        orch, _, executor = build()
        out = ask(orch, "¿Cuál es el total de ingresos de la cuenta número 7?")
        self.assertEqual(out.body.estado, "requiere_aclaracion")
        self.assertIn("período", out.body.texto)
        self.assertEqual(executor.sql, [])

    def test_element_seven_history(self) -> None:
        orch, _, executor = build({"historico": True})
        out = ask(orch, "¿Cuál es el total de ingresos de la cuenta número 7?")
        self.assertEqual(out.body.estado, "respondida", out.body.texto)
        self.assertIn("LIKE '7%'", executor.sql[0])
        self.assertIn("todo el historial", out.body.texto)
        self.assertEqual(out.metric["id"], "cuenta_elemento")

    def test_year_period(self) -> None:
        from ai_service.orchestrator.periods import YEAR_PERIODS

        YEAR_PERIODS["enabled"] = True
        self.addCleanup(YEAR_PERIODS.__setitem__, "enabled", False)
        orch, _, executor = build()
        out = ask(orch, "¿Cuál es el resultado del ejercicio 2026?")
        self.assertEqual(out.trace.consulta, "utilidad_neta")
        self.assertIn("2026-01-01", executor.sql[0])
        self.assertIn("2026-12-31", executor.sql[0])

    def test_comparison_two_months(self) -> None:
        orch, _, executor = build()
        out = ask(orch, "compara la utilidad bruta de octubre y noviembre de 2026")
        self.assertEqual(len(executor.sql), 2)
        figures = {f.marcador: f for f in out.body.cifras}
        self.assertEqual(list(figures), ["c1", "c2", "c3", "c4"])  # mismas filas en ambos meses
        self.assertEqual(figures["c3"].valor, 0)
        self.assertEqual(figures["c4"].unidad, "%")

    def test_comparison_division_by_zero_omits_variation(self) -> None:
        orch, _, _ = build(rows=[])
        out = ask(orch, "compara la utilidad bruta de octubre y noviembre de 2026")
        self.assertEqual([f.marcador for f in out.body.cifras], ["c1", "c2", "c3"])

    def test_disabled_flag_keeps_previous_behavior(self) -> None:
        orch, _, executor = build(enabled=False)
        out = ask(orch, "¿Cuáles fueron los ingresos operativos de noviembre de 2026?")
        self.assertNotEqual(out.trace.ruta, "metrica")
        self.assertEqual(executor.sql, [])


if __name__ == "__main__":
    unittest.main()


class _BadExplainer(_Explainer):
    def explain(self, *, figures, consulta=None, meanings=None, text_labels=None, **kw):
        return render_verified("Resultado: {{c1}}.", figures, text_labels)  # omite cifras → UNUSED_FIGURE


class FallbackTest(unittest.TestCase):
    def test_metric_answer_survives_rejected_explanation(self) -> None:
        orch, _, _ = build()
        orch._explainer = _BadExplainer()
        out = ask(orch, "¿Cuál fue la utilidad bruta de noviembre de 2026?")
        self.assertEqual(out.body.estado, "respondida", out.body.texto)
        self.assertIn("EXPLANATION_FALLBACK", out.audit.codigos_rechazo)
        for figure in out.body.cifras[:3]:
            self.assertIn(f"{abs(figure.valor):,.2f}", out.body.texto)


class QuestionSanitizingTest(unittest.TestCase):
    def test_codes_removed_years_and_dates_kept(self) -> None:
        orch, _, _ = build()
        orch._explain_context = True
        req = type("R", (), {"mensaje": "debe de la cuenta 40111 en noviembre de 2026 y el 20/11/2026"})()
        self.assertEqual(orch._explain_extra(req)["pregunta"],
                         "debe de la cuenta (código) en noviembre de 2026 y el 20/11/2026")

    def test_unavailable_indicator_is_declined(self) -> None:
        orch, _, executor = build()
        out = ask(orch, "¿Cuál es la rotación de inventarios de la empresa?")
        self.assertEqual(out.body.estado, "no_resoluble")
        self.assertIn("INDICATOR_NOT_AVAILABLE", out.audit.codigos_rechazo)
        self.assertEqual(executor.sql, [])
