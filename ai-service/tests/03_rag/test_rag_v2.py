"""Optimización RAG v2: contexto de conocimiento en el prompt de la ruta libre (``AI_RAG_CORPUS``) y reproducción de
interpretaciones grabadas para evaluar (``AI_EVAL_LLM_REPLAY``)."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import json
import tempfile
from pathlib import Path

from guards import GuardedTestCase
from sqlgen_support import FakeInferenceServer, NOW, payload, xiyan_env
from test_free_route import ADMIN, ALLOWLIST, MODULES, free
from test_postgres_executor import REAL_ENV, Factory, FakeConnection

from ai_service.assembly import build_dev_orchestrator
from ai_service.config.settings import SQLGEN_TOKEN_VAR, ServiceConfigError, load_service_settings
from ai_service.llm.provider import Entities, InterpretOutput
from ai_service.orchestrator.ports import ContextDoc, Interpretation
from ai_service.perf.replay import ReplayCache
from ai_service.retrieval.factory import build_local_retriever
from ai_service.retrieval.sql_context import KNOWLEDGE_FILE, SqlContextSelector, load_sql_knowledge, operations
from ai_service.sqlgen.prompt import MAX_USER_CONTENT_CHARS

ROOT = SERVICE_ROOT
DOCS = load_sql_knowledge(ROOT / "knowledge" / KNOWLEDGE_FILE)


def selector(mode: str = "plan", k: int = 4) -> SqlContextSelector:
    retriever, _ = build_local_retriever([d.fragment() for d in DOCS], "lexico")
    return SqlContextSelector(DOCS, retriever, mode=mode, k=k)


class CorpusTests(GuardedTestCase):
    def test_corpus_is_typed_versioned_and_only_names_allowlisted_tables(self) -> None:
        self.assertGreaterEqual(len(DOCS), 50)
        tables = set(ALLOWLIST.roles["contador_demo"])
        for doc in DOCS:
            with self.subTest(doc=doc.id):
                self.assertTrue(doc.fuente and doc.version and doc.texto and doc.evidencia)
                self.assertLessEqual(len(doc.evidencia), 330)
                self.assertTrue(set(doc.tablas) <= tables, doc.tablas)
                self.assertTrue(set(doc.tablas) <= set(MODULES.tables))

    def test_evidence_only_names_existing_columns_of_its_tables(self) -> None:
        import re

        for doc in DOCS:
            for table, column in re.findall(r"\b([a-z_]+)\.([a-z_]+)\b", doc.evidencia):
                if table in MODULES.tables:
                    with self.subTest(doc=doc.id, ref=f"{table}.{column}"):
                        self.assertIn(column, {c.name for c in MODULES.tables[table].columns})

    def test_no_benchmark_question_or_gold_sql_in_corpus(self) -> None:
        text = " ".join(d.texto + d.evidencia for d in DOCS)
        self.assertNotIn("TEST-", text)
        self.assertNotIn("sql_gold", text)


class SelectorTests(GuardedTestCase):
    def test_plan_mode_is_subordinated_to_the_prompt_tables(self) -> None:
        request = {"intent": "aggregate", "metrics": ["total_paid"]}
        docs = selector(k=12).select("cobros por medio de pago yape", ["sales_payment", "payment_type"], request)
        for doc in docs:
            self.assertTrue(set(doc.tablas) <= {"sales_payment", "payment_type"}, doc.id)
        self.assertIn("ventas_cobros_medio", [d.id for d in docs])
        self.assertNotIn("conta_movimientos", [d.id for d in docs])

    def test_plan_modes_respect_k_and_order(self) -> None:
        query, tables, request = "lista de proveedores con su total", ["purchase_invoice", "supplier"], {"intent": "list"}
        prio = selector("plan_prio", k=3).select(query, tables, request)
        self.assertEqual(len(prio), 3)
        self.assertEqual(prio[0].tipo, "restriccion")  # variante descartada: restricciones primero
        plan = selector("plan", k=3).select(query, tables, request)
        self.assertEqual(len(plan), 3)
        for doc in plan:  # mismo filtro que plan_prio: solo tablas del prompt o conocimiento general de la operación
            self.assertTrue(set(doc.tablas) <= set(tables) and (doc.tablas or "list" in doc.operaciones), doc.id)

    def test_naive_mode_ignores_the_plan(self) -> None:
        docs = selector("naive", k=4).select("debe y haber de la cuenta 40", ["product"], {"intent": "list"})
        self.assertEqual(len(docs), 4)
        self.assertTrue(any(set(d.tablas) - {"product"} for d in docs))

    def test_operations_from_request(self) -> None:
        self.assertEqual(operations({"intent": "list", "metrics": ["order_count"], "limit": 3}), {"list", "aggregate", "ranking"})
        self.assertEqual(operations(None), set())


class EvidenceBudgetTests(GuardedTestCase):
    def test_without_context_evidence_is_unchanged(self) -> None:
        grants = ALLOWLIST.roles["contador_demo"]
        tables = ["sales_invoice", "sales_payment", "payment_type"]
        self.assertEqual(MODULES.evidence(tables, grants, "hint"), MODULES.evidence(tables, grants, "hint", (), 700))
        self.assertLessEqual(len(MODULES.evidence(tables, grants)), 700)

    def test_context_is_appended_whole_after_unchanged_v1_evidence(self) -> None:
        grants = ALLOWLIST.roles["contador_demo"]
        v1 = MODULES.evidence(["product"], grants)
        text = MODULES.evidence(["product"], grants, None, ["CONTEXT-RULE ONE.", "x" * 500, "RULE TWO."], len(v1) + 40)
        self.assertTrue(text.startswith(v1))
        self.assertIn("CONTEXT-RULE ONE.", text)
        self.assertNotIn("x" * 10, text)  # un documento que no cabe entero no se corta: se omite
        self.assertIn("RULE TWO.", text)
        self.assertLessEqual(len(text), len(v1) + 40)


def build(sql: str, env_extra: dict, names=("product_count",), rows=((20,),)):
    env = {**xiyan_env(), **REAL_ENV, **env_extra}
    settings = load_service_settings(env)
    server = FakeInferenceServer(env[SQLGEN_TOKEN_VAR])
    server.text_for = lambda b: sql
    orchestrator, _ = build_dev_orchestrator(settings, clock=lambda: NOW, sqlgen_transport=server.transport(),
                                             readonly_connection_factory=Factory(FakeConnection(rows=list(rows), names=names)))

    class Interpreter:
        def interpret(self, request):
            return Interpretation(intencion="consulta_financiera", consulta_libre=free())

    orchestrator._interpreter = Interpreter()
    return orchestrator, server


class FreePromptIntegrationTests(GuardedTestCase):
    SQL = "SELECT COUNT(p.id) AS product_count FROM product AS p"

    def test_v1_default_prompt_has_no_v2_context(self) -> None:
        orch, server = build(self.SQL, {})
        out = orch.handle(payload("¿Cuántos productos tenemos registrados?"), authorization=ADMIN, diagnostics=True)
        self.assertEqual(out.body.estado, "respondida")
        prompt = server.requests[0]["user_content"]
        self.assertNotIn("Return only the requested columns", prompt)
        self.assertEqual(out.prompt["contexto_usado"], [])
        self.assertEqual(out.prompt["ruta"], "libre")

    def test_v2_context_reaches_the_prompt_within_budget(self) -> None:
        orch, server = build(self.SQL, {"AI_RAG_CORPUS": "v2", "AI_RAG_SQL_K": "4"})
        out = orch.handle(payload("¿Cuántos productos tenemos registrados?"), authorization=ADMIN, diagnostics=True)
        self.assertEqual(out.body.estado, "respondida", out.audit.codigos_rechazo)
        prompt = server.requests[0]["user_content"]
        self.assertLessEqual(len(prompt), MAX_USER_CONTENT_CHARS)
        self.assertTrue(out.prompt["contexto_usado"])
        for doc_id in out.prompt["contexto_usado"]:
            evidence = next(d.evidencia for d in DOCS if d.id == doc_id)
            self.assertIn(evidence, prompt)
        self.assertIn("rag_sql", out.body.versiones)

    def test_prompt_too_long_first_drops_the_context_not_a_table(self) -> None:
        from dataclasses import replace

        from ai_service.orchestrator.pipeline import _Run

        orch, _ = build(self.SQL, {"AI_RAG_CORPUS": "v2"})
        run = _Run()
        run.codes.append("PROMPT_TOO_LONG")

        class Trace:
            generated_sql = validated_sql = None

            @staticmethod
            def total_ms() -> int:
                return 0

        from ai_service.orchestrator.ports import QueryPlan

        plan = QueryPlan(kind="libre", cuenta="", periodo=None, tablas=("product", "order_item"),  # type: ignore[arg-type]
                         contexto=(ContextDoc("x", (), "rule"),))
        code, retry = orch._free_retry(plan, run, Trace())  # type: ignore[arg-type]
        self.assertEqual(code, "PROMPT_TOO_LONG")
        self.assertEqual(retry.contexto, ())
        self.assertEqual(retry.tablas, plan.tablas)
        self.assertEqual(replace(retry, contexto=plan.contexto), plan)


class SettingsAndReplayTests(GuardedTestCase):
    def test_flags_are_validated(self) -> None:
        base = {**xiyan_env(), **REAL_ENV}
        self.assertEqual(load_service_settings(base).rag_corpus, "v1")
        for bad in ({"AI_RAG_CORPUS": "v3"}, {"AI_RAG_SQL_K": "0"}, {"AI_RAG_SQL_K": "x"}):
            with self.subTest(env=bad), self.assertRaises(ServiceConfigError):
                load_service_settings({**base, **bad})
        with self.assertRaises(ServiceConfigError):  # la reproducción grabada solo existe en modo evaluación
            load_service_settings({**base, "AI_EVAL_LLM_REPLAY": "x.jsonl"})

    def test_replay_cache_persists_structured_outputs_only(self) -> None:
        output = InterpretOutput(tarea="interpretar", intencion="consulta_financiera", entidades=Entities(), necesita_aclaracion=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "grabado.jsonl"
            first = ReplayCache(path, "interpretacion")
            self.assertIsNone(first.get("k"))
            first.put("k", output)
            first.put("ignored", {"filas": [1]})
            second = ReplayCache(path, "interpretacion")
            self.assertEqual(second.get("k"), output)
            self.assertIsNone(ReplayCache(path, "explicacion").get("k"))
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 1)
            self.assertNotIn("filas", path.read_text(encoding="utf-8"))
