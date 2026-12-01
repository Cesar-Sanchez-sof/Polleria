"""Composición del orquestador de **desarrollo** (T027).

Une los componentes reales de B1–B4 con las simulaciones de B3:

- **Reales**: SQL Validator con la allowlist **ficticia** (B2), motor financiero (B1),
  ``BudgetGuard``/``UsageLog`` con precios **simulados** (B1), auditoría con la clave HMAC de la
  configuración (B2) y recuperador léxico en memoria sobre el corpus de ``knowledge/`` (B4).
- **Simulados**: proveedor del Modelo 1, generador de SQL por plantillas y Executor con el dataset
  ficticio ``fixtures/dev_dataset.json``.

No hay bases de datos, modelos, proveedores comerciales ni red. Las cifras son ficticias y no
representan información financiera real. Las trazas quedan en memoria (no es auditoría de
producción, P-10).

Con ``AI_SQL_GENERATOR=xiyansql`` (Fase 1 del Modelo 2) cambian solo tres piezas:

- generador: :class:`~ai_service.sqlgen.generator.XiYanSqlGenerator` contra el servicio de
  inferencia de WSL (sin *fallback* al simulado: si no está disponible, ``503``);
- datos ficticios con los nombres del patrón entrenado (``allowlist.dev_erp.json`` y
  ``dev_dataset_erp.json``) y Executor ficticio estricto;
- cifras de saldo desde los totales devueltos con las primitivas de B1, sin datos inventados.

El SQL Validator, el prefiltro, el presupuesto y la auditoría no cambian.

Con ``AI_SQL_EXECUTOR=postgres_readonly`` se activa además el catálogo de **familias de consulta
entrenadas** (P1, ``knowledge/query_families_v1.json``): ventas, cobros, platos, compras, pagos y
totales contables, además del saldo de una cuenta. El Modelo 1 elige la familia de una lista
cerrada; XiYanSQL genera el SQL; el validador, el Executor de solo lectura y el motor no cambian.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

from ai_service.audit.masking import Pseudonymizer
from ai_service.config.settings import (
    LLM_MAX_INPUT_TOKENS,
    LLM_MAX_OUTPUT_TOKENS,
    OPENAI_LLM,
    POSTGRES_EXECUTOR,
    XIYAN_GENERATOR,
    ServiceSettings,
)
from ai_service.llm.provider import LlmProvider
from ai_service.finance.engine import DeterministicFinanceEngine
from ai_service.knowledge.corpus import build_corpus, load_json
from ai_service.llm.budget import BudgetGuard, BudgetPolicy, ModelPrice, UsageLog
from ai_service.orchestrator.model_calls import LlmBackedExplainer, LlmBackedInterpreter, ModelGateway
from ai_service.orchestrator.pipeline import Orchestrator
from ai_service.orchestrator.ports import FinanceEngine, SqlExecutor, SqlGenerator
from ai_service.retrieval.embedder import Embedder
from ai_service.retrieval.factory import TOP_K, build_retriever
from ai_service.simulation.components import InMemoryAuditSink, TemplateSqlGenerator, build_fixture_executor
from ai_service.sqlgen.families import FamilyCatalog, load_family_catalog
from ai_service.sqlgen.free_result import FreeResultAdapter
from ai_service.sqlgen.modules import ErpModules, load_erp_modules
from ai_service.retrieval.factory import build_local_retriever
from ai_service.simulation.llm import MockLlmProvider
from ai_service.validation.allowlist import load_allowlist
from ai_service.validation.validator import SqlValidator

if TYPE_CHECKING:
    import httpx

SERVICE_ROOT = Path(__file__).resolve().parents[2]  # ai-service/

# Valores SIMULADOS (no corresponden a ningún proveedor ni presupuesto real; ver P-22).
SIM_PRICING = {MockLlmProvider.model: ModelPrice(input_per_1k=Decimal("0.010"), output_per_1k=Decimal("0.030"))}
DEV_MAX_INPUT = {"interpretar": 2000, "explicar": 1000}
DEV_MAX_OUTPUT = {"interpretar": 300, "explicar": 400}
DEV_MONTHLY_LIMIT = Decimal("1.00")
# Orígenes de autorización con los que la base REAL acepta generar y ejecutar SQL: solo la identidad
# verificada con la aserción firmada por el proxy a partir de sesionActual() (P-9).
REAL_DB_ACCEPTED_ORIGINS: frozenset[str] = frozenset({"erp-session"})  # P-9: solo identidad verificada
FICTITIOUS_ACCEPTED_ORIGINS: frozenset[str] = frozenset({"ct-b-provisional", "erp-session"})
FAMILY_CATALOG_FILE = "query_families_v1.json"
# Vida de las conexiones HTTP inactivas con AI_PERF_OPT=1 (httpx cierra a los 5 s por defecto).
PERF_KEEPALIVE_S = 120.0
ERP_MODULES_FILE = "erp_modules_v1.json"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class PerfComponents:
    """Referencias que ``build_dev_orchestrator`` rellena para el calentamiento y los registros ``[OPT]``."""

    retriever: object | None = None
    module_retriever: object | None = None
    embedder: object | None = None
    executor: object | None = None
    provider: object | None = None
    caches: list = field(default_factory=list)
    active: list[str] = field(default_factory=list)


def _composite_fingerprint(level: int = 1) -> str:
    """Huella de las instrucciones y del esquema del plan compuesto: cambia el espacio de claves de las
    interpretaciones grabadas o en caché cuando cambian (``AI_COMPOSITE``)."""
    import hashlib
    import json

    from ai_service.composite.plan import INSTRUCTIONS, schema

    from ai_service.composite.plan import instructions

    text = instructions(level) if level >= 2 else INSTRUCTIONS  # v1: misma huella que antes
    return hashlib.sha256((text + json.dumps(schema(), sort_keys=True)).encode("utf-8")).hexdigest()[:8]


def build_dev_orchestrator(
    settings: ServiceSettings,
    *,
    root: Path = SERVICE_ROOT,
    clock: Callable[[], datetime] = _utc_now,
    budget_policy: BudgetPolicy | None = None,
    sqlgen_transport: httpx.BaseTransport | None = None,
    readonly_connection_factory: Callable[[], object] | None = None,
    llm_transport: httpx.BaseTransport | None = None,
    rag_embedder: Embedder | None = None,
    milvus_client_factory: Callable[[], object] | None = None,
    perf: PerfComponents | None = None,
) -> tuple[Orchestrator, InMemoryAuditSink]:
    """Devuelve el orquestador de desarrollo y su almacén de trazas en memoria.

    ``sqlgen_transport`` y ``readonly_connection_factory`` solo se usan en pruebas (transporte y
    conexión simulados, sin red).
    """
    xiyan = settings.sql_generator == XIYAN_GENERATOR
    real_db = settings.sql_executor == POSTGRES_EXECUTOR
    if settings.eval_mode and not settings.eval_real_data and (real_db or readonly_connection_factory is not None):
        # Defensa en profundidad: sin autorización explícita de datos reales, la evaluación nunca
        # ensambla el Executor real.
        raise ValueError("El modo evaluación sin datos reales autorizados solo admite el Executor ficticio.")
    dataset_file, allowlist_file = (
        ("dev_dataset_erp.json", "allowlist.dev_erp.json") if xiyan else ("dev_dataset.json", "allowlist.example.json")
    )
    if real_db:
        allowlist_file = "allowlist.readonly_erp.json"  # esquema real public (provisional, P-14)
    dev = json.loads((root / "fixtures" / dataset_file).read_text(encoding="utf-8"))
    allowlist = load_allowlist(root / "knowledge" / allowlist_file)
    validator = SqlValidator(allowlist)

    metadata = load_json(root / "knowledge" / "erp_schema_metadata.json")
    corpus = build_corpus(
        metadata,
        load_json(root / "knowledge" / "glossary_v1.json"),
        load_json(root / "knowledge" / "rules_v1.json"),
        load_json(root / "knowledge" / "metrics_v1.json"),
        load_json(root / "knowledge" / "sql_examples_v1.json"),
    )
    perf = perf if perf is not None else PerfComponents()
    if rag_embedder is None and settings.rag.mode != "lexico" and settings.perf_opt:
        # Un solo modelo E5 para el corpus de Milvus y el catálogo de módulos (antes, dos cargas de ONNX).
        from ai_service.retrieval.e5_embedder import E5OnnxEmbedder

        rag_embedder = E5OnnxEmbedder()
        perf.active.append("E5_SHARED")
    perf.embedder = rag_embedder
    retriever, rag_version = build_retriever(
        settings.rag, corpus, embedder=rag_embedder, milvus_client_factory=milvus_client_factory
    )
    perf.retriever = retriever
    keepalive_s = PERF_KEEPALIVE_S if settings.perf_opt else None
    caches = None
    if settings.perf_cache:
        from ai_service.perf.cache import TtlCache

        caches = {name: TtlCache(name) for name in ("interpretacion", "generacion_sql", "explicacion")}
        perf.caches = list(caches.values())
        perf.active.append("CACHE")
    if settings.eval_llm_replay:
        # Solo evaluación: interpretaciones y explicaciones grabadas (aislar componentes posteriores al intérprete).
        from ai_service.perf.replay import ReplayCache

        caches = dict(caches or {})
        for name in ("interpretacion", "explicacion"):
            caches[name] = ReplayCache(settings.eval_llm_replay, name, write_path=settings.eval_llm_replay_write,
                                       strict=name in settings.eval_llm_replay_strict)
        perf.caches = list(caches.values())
        perf.active.append("LLM_REPLAY")
    versions = {
        "pipeline": "b3-sim", "api": "t028-dev", "allowlist": allowlist.version, "dataset": dev["version"],
        "rag": rag_version,
    }

    families: FamilyCatalog | None = None
    modules: ErpModules | None = None
    module_retriever = None
    sql_context = None
    interp_knowledge = None
    if xiyan:
        from ai_service.sqlgen.client import XiYanHttpClient
        from ai_service.sqlgen.dev_fixtures import SaldoFixtureExecutor
        from ai_service.sqlgen.evidence import EVIDENCE_POLICY_SETS, EVIDENCE_VERSION, EvidenceBuilder
        from ai_service.sqlgen.family_result import FamilyResultAdapter, PlanFinanceRouter
        from ai_service.sqlgen.generator import XiYanSqlGenerator
        from ai_service.sqlgen.mschema import MSchemaBuilder
        from ai_service.sqlgen.profile import PROFILE_ID
        from ai_service.sqlgen.result_adapter import XiYanSaldoFinanceAdapter

        if settings.sqlgen is None:
            raise ValueError("Falta la configuración del generador XiYanSQL.")
        if real_db:
            # P1: familias de consulta entrenadas. Solo con datos reales: el Executor ficticio solo
            # reconoce el patrón de saldo y respondería "no disponible" a cualquier otra consulta.
            families = load_family_catalog(root / "knowledge" / FAMILY_CATALOG_FILE)
            # Ruta ampliada: módulos del ERP (verificados contra Neon) y su RAG local.
            modules = load_erp_modules(root / "knowledge" / ERP_MODULES_FILE)
            module_retriever, module_rag_version = build_local_retriever(
                modules.fragments(), settings.rag.mode, embedder=rag_embedder
            )
            versions["modules"] = modules.version
            versions["modules_rag"] = module_rag_version
            if settings.rag_interpreter and families is not None:
                # Conocimiento v2.1 (+ fichas de las consultas entrenadas) para el intérprete, en la misma llamada.
                from ai_service.retrieval.interp_context import InterpreterKnowledge, family_docs
                from ai_service.retrieval.sql_context import load_sql_knowledge as _load_docs

                kdocs = _load_docs(root / "knowledge" / "rag_v21_knowledge.json")
                if settings.rag_interpreter != "v21":
                    kdocs = kdocs + family_docs(families)
                kretriever, k_version = build_local_retriever(
                    InterpreterKnowledge.fragments(kdocs), settings.rag.mode, embedder=rag_embedder
                )
                interp_knowledge = InterpreterKnowledge(kdocs, kretriever, mode=settings.rag_interpreter, k=4)
                versions["rag_interprete"] = f"{kdocs[0].version}|{settings.rag_interpreter}|{k_version}"[:80]
            if settings.rag_corpus != "v1":
                # RAG v2 (experimental, reversible): conocimiento para el prompt de la ruta libre.
                from ai_service.retrieval.sql_context import KNOWLEDGE_FILE, SqlContextSelector, load_sql_knowledge

                sql_docs = load_sql_knowledge(root / "knowledge" / (
                    "rag_v21_knowledge.json" if settings.rag_corpus == "v21" else KNOWLEDGE_FILE))
                sql_retriever, sql_rag_version = build_local_retriever(
                    [d.fragment() for d in sql_docs], settings.rag.mode, embedder=rag_embedder
                )
                mode = {"v2_naive": "naive", "v2_prio": "plan_prio"}.get(settings.rag_corpus, "plan")
                sql_context = SqlContextSelector(sql_docs, sql_retriever, mode=mode, k=settings.rag_sql_k)
                versions["rag_sql"] = f"{sql_docs[0].version}|{mode}|k{settings.rag_sql_k}|{sql_rag_version}"[:80]
        sqlgen_client = XiYanHttpClient(settings.sqlgen, transport=sqlgen_transport, keepalive_s=keepalive_s)
        if caches is not None and "generacion_sql" in caches:  # la reproducción de evaluación no cachea XiYanSQL
            from ai_service.perf.cache import CachingGenerationClient

            sqlgen_client = CachingGenerationClient(
                sqlgen_client, caches["generacion_sql"], f"{settings.sqlgen.adapter}|{settings.sqlgen.max_new_tokens}"
            )
        generator: SqlGenerator = XiYanSqlGenerator(
            sqlgen_client,
            allowlist,
            MSchemaBuilder(allowlist, metadata),
            EvidenceBuilder(
                (model["table"] for model in metadata["models"]),
                # Bandera T033: ``relaciones`` (por defecto) o ``ampliada`` (+ evidencia_modelo aprobada).
                policies=EVIDENCE_POLICY_SETS[settings.rag.model_evidence],
            ),
            # Datos reales: solo identidad verificada (P-9). Ficticios: también el rol provisional.
            accepted_origins=REAL_DB_ACCEPTED_ORIGINS if real_db else FICTITIOUS_ACCEPTED_ORIGINS,
            data_source="real" if real_db else "ficticio",
            families=families,
            modules=modules,
            coalesce_totals=settings.semantic_repair,
            robust=settings.robust,
        )
        executor: SqlExecutor
        if real_db:
            from ai_service.execution.postgres_readonly import PostgresReadOnlyExecutor, psycopg_connection_factory

            if not settings.readonly_dsn:
                raise ValueError("Falta la conexión de solo lectura.")
            executor = PostgresReadOnlyExecutor(
                readonly_connection_factory or psycopg_connection_factory(settings.readonly_dsn),
                validator,
                accepted_origins=REAL_DB_ACCEPTED_ORIGINS,
                pool=settings.perf_opt,
            )
            perf.executor = executor
            if settings.perf_opt:
                perf.active.append("NEON_POOL")
            versions["executor"] = "postgres-readonly"
        else:
            executor = SaldoFixtureExecutor(dev["dataset"], dev["accounts"])
        finance: FinanceEngine = PlanFinanceRouter(
            XiYanSaldoFinanceAdapter(), FamilyResultAdapter(families) if families else None,
            FreeResultAdapter() if modules else None,
        )
        if families:
            versions["families"] = families.version
        versions.update(
            {
                "sqlgen": f"xiyansql:{settings.sqlgen.adapter}",
                "prompt": PROFILE_ID,
                "evidence": EVIDENCE_VERSION
                if settings.rag.model_evidence == "relaciones"
                else f"{EVIDENCE_VERSION}+{settings.rag.model_evidence}",
            }
        )
    else:
        generator = TemplateSqlGenerator()
        executor = build_fixture_executor(dev["dataset"], validator, dev["role"])
        finance = DeterministicFinanceEngine()

    if settings.llm_provider == OPENAI_LLM:
        from ai_service.llm.openai_provider import OpenAiResponsesProvider

        if settings.llm is None:
            raise ValueError("Falta la configuración del Modelo 1.")
        llm = settings.llm
        price = ModelPrice(input_per_1k=llm.price_input_per_1k, output_per_1k=llm.price_output_per_1k)
        provider: LlmProvider = OpenAiResponsesProvider(
            api_key=llm.api_key,
            model=llm.model,
            price=price,
            account_catalog=dev["account_keywords"],  # metadatos del catálogo, nunca cifras
            reasoning_effort=llm.reasoning_effort,
            transport=llm_transport,
            families=families,
            modules=modules,
            explain_reasoning_effort=llm.explain_reasoning_effort,
            keepalive_s=keepalive_s,
            explain_context=settings.explain_context,
            rag_interpreter=bool(settings.rag_interpreter),
            composite=settings.composite,
        )
        perf.provider = provider
        if llm.explain_reasoning_effort != llm.reasoning_effort:
            perf.active.append(f"EXPLAIN_EFFORT={llm.explain_reasoning_effort}")
        model_name, pricing = llm.model, {llm.model: price}
        max_in, max_out, timeout_ms = LLM_MAX_INPUT_TOKENS, LLM_MAX_OUTPUT_TOKENS, llm.timeout_s * 1000
        # Contador en memoria (R-06): el crédito prepago sin recarga automática es el tope externo.
        default_policy = BudgetPolicy(
            monthly_limit=llm.monthly_limit, max_input_tokens=max_in, max_output_tokens=max_out,
            require_external_verification=False,
        )
        versions["llm"] = f"openai:{llm.model}"
    else:
        provider = MockLlmProvider(dev["account_keywords"], families=frozenset(families.ids) if families else frozenset())
        model_name, pricing = MockLlmProvider.model, SIM_PRICING
        max_in, max_out, timeout_ms = DEV_MAX_INPUT, DEV_MAX_OUTPUT, 8000
        default_policy = BudgetPolicy(
            monthly_limit=DEV_MONTHLY_LIMIT, max_input_tokens=max_in, max_output_tokens=max_out,
            require_external_verification=False,  # simulación: no hay proveedor real que verificar
        )
    guard = BudgetGuard(budget_policy or default_policy, pricing, UsageLog(), clock)
    gateway = ModelGateway(
        provider, guard, model=model_name, max_input_tokens=max_in, max_output_tokens=max_out, timeout_ms=timeout_ms
    )
    audit_sink = InMemoryAuditSink()
    effort = settings.llm.reasoning_effort if settings.llm else None
    explain_effort = settings.llm.explain_reasoning_effort if settings.llm else None
    interpreter = LlmBackedInterpreter(
        gateway, cache=caches["interpretacion"] if caches else None, namespace=f"{model_name}|{effort}" + (f"|compuesta-{_composite_fingerprint(settings.composite)}" if settings.composite else "")
    )
    explainer = LlmBackedExplainer(
        gateway, cache=caches["explicacion"] if caches else None, namespace=f"{model_name}|{explain_effort}"
    )
    if keepalive_s is not None:
        perf.active.append(f"KEEPALIVE_{int(keepalive_s)}S")
    if settings.perf_opt:
        perf.active.append("RAG_PARALLEL")
    perf.module_retriever = module_retriever
    orchestrator = Orchestrator(
        interpreter=interpreter,
        retriever=retriever,
        retrieval_k=TOP_K,  # recuperación top-5 antes de generar SQL
        generator=generator,
        validator=validator,
        executor=executor,
        finance=finance,
        explainer=explainer,
        audit_sink=audit_sink,
        pseudonymizer=Pseudonymizer(settings.audit_hmac_key),
        allowed_roles=frozenset(allowlist.roles),
        clock=clock,
        versions=versions,
        account_names=dev.get("account_names", {}),
        families=families,
        modules=modules,
        module_retriever=module_retriever,
        parallel_retrieval=settings.perf_opt,
        metrics_catalog=settings.metrics_catalog,
        semantic_repair=settings.semantic_repair,
        explain_context=settings.explain_context,
        sql_context=sql_context,
        interp_knowledge=interp_knowledge,
        integral=settings.integral,
        composite=settings.composite,
        robust=settings.robust,
    )
    for option in sorted(settings.robust):
        perf.active.append(f"ROBUST_{option.upper()}")
    if settings.composite:
        perf.active.append("COMPOSITE")
    for option in sorted(settings.integral):
        perf.active.append(f"INTEGRAL_{option.upper()}")
    if sql_context is not None:
        perf.active.append(f"RAG_SQL_{settings.rag_corpus.upper()}")
    if interp_knowledge is not None:
        perf.active.append(f"RAG_INTERPRETE_{settings.rag_interpreter.upper()}")
    if settings.metrics_catalog:
        perf.active.append("METRICS_CATALOG")
    if settings.semantic_repair:
        perf.active.append("SEMANTIC_REPAIR")
    if settings.explain_context:
        perf.active.append("EXPLAIN_CONTEXT")
    from ai_service.orchestrator.periods import YEAR_PERIODS

    from ai_service.orchestrator.periods import RANGE_PERIODS

    RANGE_PERIODS["enabled"] = settings.period_ranges  # intervalos continuos ("de agosto a noviembre")
    if settings.period_ranges:
        perf.active.append("PERIOD_RANGES")
    YEAR_PERIODS["enabled"] = settings.period_year  # año explícito ("ejercicio 2026") como período completo
    if settings.period_year:
        perf.active.append("PERIOD_YEAR")
    return orchestrator, audit_sink
