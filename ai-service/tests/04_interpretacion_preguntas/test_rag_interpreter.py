"""Conocimiento RAG v2.1 para el intérprete OpenAI (``AI_RAG_INTERPRETER``), en la misma llamada de interpretación."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import json
from pathlib import Path

from guards import GuardedTestCase
from sqlgen_support import NOW, payload, xiyan_env
from test_free_route import ADMIN, free
from test_postgres_executor import REAL_ENV, Factory, FakeConnection

from ai_service.retrieval.factory import build_local_retriever
from ai_service.retrieval.interp_context import InterpreterKnowledge, family_docs, needs_knowledge
from ai_service.retrieval.sql_context import load_sql_knowledge
from ai_service.sqlgen.families import load_family_catalog

ROOT = SERVICE_ROOT
DOCS = load_sql_knowledge(ROOT / "knowledge" / "rag_v21_knowledge.json")
FAMILIES = load_family_catalog(ROOT / "knowledge" / "query_families_v1.json")


def knowledge(mode: str, k: int = 4) -> InterpreterKnowledge:
    docs = DOCS + (family_docs(FAMILIES) if mode != "v21" else [])
    retriever, _ = build_local_retriever(InterpreterKnowledge.fragments(docs), "lexico")
    return InterpreterKnowledge(docs, retriever, mode=mode, k=k)


class ProviderBodyTests(GuardedTestCase):
    def _body(self, rag: bool, conocimiento=None):
        from test_openai_provider import PRICE, FakeOpenAI, interpret_request

        from ai_service.llm.openai_provider import OpenAiResponsesProvider

        fake = FakeOpenAI()
        provider = OpenAiResponsesProvider(api_key="sk-test-x", model="m", price=PRICE, account_catalog={},
                                           transport=fake.transport(), rag_interpreter=rag)
        request = interpret_request()
        if conocimiento:
            request = request.model_copy(update={"entrada": request.entrada.model_copy(update={"conocimiento": conocimiento})})
        provider.complete(request)
        return fake.requests[0]

    def test_disabled_body_is_unchanged(self) -> None:
        base = self._body(False)
        self.assertNotIn("conocimiento", json.loads(base["input"]))
        self.assertNotIn("Conocimiento del ERP", base["instructions"])

    def test_enabled_sends_knowledge_in_the_same_call(self) -> None:
        body = self._body(True, ["Facturación = SUM(sales_invoice.total_amount)."])
        self.assertEqual(json.loads(body["input"])["conocimiento"], ["Facturación = SUM(sales_invoice.total_amount)."])
        self.assertIn("Conocimiento del ERP", body["instructions"])


class SelectionTests(GuardedTestCase):
    def test_family_docs_describe_output_shape_without_data(self) -> None:
        docs = {d.id: d for d in family_docs(FAMILIES)}
        text = docs["familia:ventas_facturadas_por_comprobante"].texto
        self.assertIn("una fila por grupo", text)
        self.assertIn("voucher_type", text)
        self.assertEqual(docs["familia:ventas_facturadas_por_comprobante"].destinos, ("interprete",))

    def test_modes(self) -> None:
        question = "¿Cuánto facturamos en total en noviembre?"
        self.assertFalse([d for d in knowledge("v21", 8).select(question) if d.tipo == "familia"])
        with_families = knowledge("v21_familias", 8).select(question)
        self.assertTrue(any(d.tipo == "familia" for d in with_families))
        self.assertLessEqual(sum(d.tipo == "familia" for d in with_families), 2)
        self.assertEqual(knowledge("v21_selectivo").select("hola, ¿qué tablas hay?"), [])
        self.assertTrue(knowledge("v21_selectivo").select(question))
        self.assertTrue(needs_knowledge("¿Cuál es el promedio por pedido?"))

    def test_pipeline_passes_knowledge_and_traces_it(self) -> None:
        from sqlgen_support import FakeInferenceServer

        from ai_service.assembly import build_dev_orchestrator
        from ai_service.config.settings import SQLGEN_TOKEN_VAR, load_service_settings
        from ai_service.orchestrator.ports import Interpretation

        env = {**xiyan_env(), **REAL_ENV, "AI_RAG_INTERPRETER": "v21_familias"}
        settings = load_service_settings(env)
        server = FakeInferenceServer(env[SQLGEN_TOKEN_VAR])
        server.text_for = lambda b: "SELECT COUNT(p.id) AS product_count FROM product AS p"
        orch, _ = build_dev_orchestrator(settings, clock=lambda: NOW, sqlgen_transport=server.transport(),
                                         readonly_connection_factory=Factory(FakeConnection(rows=[(20,)], names=("product_count",))))
        received = {}

        class Interpreter:
            def interpret(self, request, conocimiento=None):
                received["k"] = conocimiento
                return Interpretation(intencion="consulta_financiera", consulta_libre=free())

        orch._interpreter = Interpreter()
        out = orch.handle(payload("¿Cuántos productos tenemos con stock bajo el mínimo?"), authorization=ADMIN, diagnostics=True)
        self.assertEqual(out.body.estado, "respondida")
        self.assertTrue(received["k"])
        self.assertEqual(len(out.knowledge["ids"]), len(received["k"]))
        self.assertIn("rag_interprete", out.body.versiones)

    def test_default_pipeline_calls_interpreter_without_knowledge(self) -> None:
        from sqlgen_support import FakeInferenceServer

        from ai_service.assembly import build_dev_orchestrator
        from ai_service.config.settings import SQLGEN_TOKEN_VAR, load_service_settings
        from ai_service.orchestrator.ports import Interpretation

        env = {**xiyan_env(), **REAL_ENV}
        settings = load_service_settings(env)
        server = FakeInferenceServer(env[SQLGEN_TOKEN_VAR])
        server.text_for = lambda b: "SELECT COUNT(p.id) AS product_count FROM product AS p"
        orch, _ = build_dev_orchestrator(settings, clock=lambda: NOW, sqlgen_transport=server.transport(),
                                         readonly_connection_factory=Factory(FakeConnection(rows=[(20,)], names=("product_count",))))

        class Interpreter:  # firma anterior: sin el parámetro conocimiento
            def interpret(self, request):
                return Interpretation(intencion="consulta_financiera", consulta_libre=free())

        orch._interpreter = Interpreter()
        out = orch.handle(payload("¿Cuántos productos tenemos?"), authorization=ADMIN, diagnostics=True)
        self.assertEqual(out.body.estado, "respondida")
        self.assertIsNone(out.knowledge)
