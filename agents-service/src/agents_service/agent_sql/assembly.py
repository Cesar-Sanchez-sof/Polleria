"""Composición de los agentes de SQL (Gemini y Groq) con la allowlist financiera y el Executor de solo lectura."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx

from agents_service.execution.postgres_readonly import PostgresReadOnlyExecutor, psycopg_connection_factory
from agents_service.agent_sql.agent import ACCEPTED_ORIGIN, LocalSqlAgent, SqlTextClient
from agents_service.agent_sql.client import GeminiHttpClient, GroqHttpClient
from agents_service.agent_sql.config import GeminiSqlSettings, GroqSqlSettings
from agents_service.sqlgen.modules import load_erp_modules
from agents_service.validation.allowlist import load_allowlist
from agents_service.validation.validator import SqlValidator

SERVICE_ROOT = Path(__file__).resolve().parents[3]  # agents-service/
ALLOWLIST_FILE = "allowlist.readonly_erp.json"  # misma allowlist que el XiYanSQL-QwenCoder-7B-QLoRA con datos reales
ERP_MODULES_FILE = "erp_modules_v1.json"  # módulos del ERP: permisos por usuario


def _assemble(
    client: SqlTextClient, readonly_dsn: str, provider: str, root: Path, connection_factory: Callable[[], object] | None
) -> LocalSqlAgent:
    allowlist = load_allowlist(root / "knowledge" / ALLOWLIST_FILE)
    validator = SqlValidator(allowlist)
    executor = PostgresReadOnlyExecutor(
        connection_factory or psycopg_connection_factory(readonly_dsn),
        validator,
        accepted_origins=frozenset({ACCEPTED_ORIGIN}),
    )
    modules = load_erp_modules(root / "knowledge" / ERP_MODULES_FILE)
    return LocalSqlAgent(client, allowlist, validator, executor, provider=provider, modules=modules)


def build_gemini_sql_agent(
    settings: GeminiSqlSettings,
    *,
    root: Path = SERVICE_ROOT,
    transport: httpx.BaseTransport | None = None,
    connection_factory: Callable[[], object] | None = None,
) -> GeminiSqlAgent:
    """``transport`` y ``connection_factory`` solo se usan en pruebas (sin red ni base de datos)."""
    return _assemble(GeminiHttpClient(settings, transport=transport), settings.readonly_dsn, "gemini", root, connection_factory)


def build_groq_sql_agent(
    settings: GroqSqlSettings,
    *,
    root: Path = SERVICE_ROOT,
    transport: httpx.BaseTransport | None = None,
    connection_factory: Callable[[], object] | None = None,
) -> GeminiSqlAgent:
    """Mismo agente y mismas barreras que Gemini; solo cambia el proveedor que propone el SELECT."""
    return _assemble(GroqHttpClient(settings, transport=transport), settings.readonly_dsn, "groq", root, connection_factory)
