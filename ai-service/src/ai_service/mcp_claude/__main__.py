"""Arranque del MCP Claude (solo stdio; la ejecución de SQL no se publica por HTTP).

    .venv-mcp-claude\\Scripts\\python.exe -m ai_service.mcp_claude              # servidor (lo lanza el cliente MCP)
    .venv-mcp-claude\\Scripts\\python.exe -m ai_service.mcp_claude --verificar  # permisos efectivos del modo activo

El modo sale de ``MCP_CLAUDE_MODE`` (``evaluacion`` por defecto | ``operativo``).
"""

from __future__ import annotations

import json
import os
import sys

from ai_service.mcp_claude.config import OPERATIONAL, load_settings
from ai_service.mcp_claude.server import ALLOWLIST_FILE, SERVER_NAME, build_server, verify_operational_role
from ai_service.mcp_server.config import McpConfigError
from ai_service.mcp_server.server import LOGGER, configure_logging


def verificar(settings) -> int:
    """Solo catálogo (sin datos de negocio): mismos controles que cierran el modo operativo al arrancar."""
    from ai_service.execution.postgres_readonly import psycopg_connection_factory
    from ai_service.validation.allowlist import load_allowlist

    problems = verify_operational_role(psycopg_connection_factory(settings.dsn), load_allowlist(ALLOWLIST_FILE))
    warning = [p for p in problems if p.startswith("LEE_FUERA_DE_ALLOWLIST")] if settings.demo_exception else []
    blocked = [p for p in problems if p not in warning]
    print(json.dumps({"modo": settings.mode, "habilitado": not blocked, "motivos": blocked,
                      "excepcion_demo": settings.demo_exception, "advertencia": warning}, ensure_ascii=False))
    return 0 if not blocked else 1


def main() -> int:
    configure_logging()
    if sys.argv[1:3] == ["--transport", "http"]:  # Claude.ai por el túnel: OAuth + permisos mínimos efectivos
        from ai_service.mcp_claude.http import run_http
        return run_http()
    try:
        settings = load_settings(os.environ)
    except McpConfigError as exc:
        LOGGER.error("Configuración inválida (%s): %s", exc.variable, exc)
        if "--verificar" in sys.argv:
            print(json.dumps({"habilitado": False, "motivos": [f"CONFIGURACION:{exc.variable}"]}, ensure_ascii=False))
        return 2
    if "--verificar" in sys.argv:
        return verificar(settings)
    LOGGER.info("Servidor %s iniciado | transporte stdio | modo %s%s", SERVER_NAME, settings.mode,
                " (Neon, solo lectura)" if settings.mode == OPERATIONAL else "")
    build_server(settings).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
