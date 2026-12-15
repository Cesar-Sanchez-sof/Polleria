"""Configuración del MCP Claude (fallo seguro). Dos modos explícitos (``MCP_CLAUDE_MODE``):

- ``evaluacion`` (por defecto): ``MCP_CLAUDE_DSN``, BD congelada y aislada en loopback
  (``postgresql://ai_readonly[:...]@127.0.0.1|localhost:<puerto>/<base>``; nunca 5455 ni un host remoto).
- ``operativo``: ``MCP_CLAUDE_DSN_OPERATIVO``, Neon real. Solo el rol de permisos mínimos ``ai_readonly``
  (GRANT por columna desde la allowlist; nunca ``xiyansql_readonly``, el dueño ni credenciales del ERP web),
  host ``*.neon.tech`` y TLS obligatorio. Además, al arrancar se comprueban los permisos efectivos del rol
  (:func:`ai_service.mcp_claude.server.verify_operational_role`); si no son mínimos, el modo queda cerrado.

Excepción temporal de demostración (autorizada por el responsable, sin acceso administrativo a Neon):
``MCP_CLAUDE_EXCEPCION_DEMO=xiyansql_readonly`` reutiliza la conexión de Modelo R (``DATABASE_URL_READONLY``, leída
SOLO de ``ai-service/.env``). Ese rol lee fuera de la allowlist: la allowlist, el validador y la revalidación del
MCP son entonces la barrera efectiva, y la advertencia se muestra siempre (estado y cada resultado).

Ambos valores: del entorno o de ``ai-service/.env.mcp-claude`` (ignorado por Git).
``MCP_CLAUDE_MAX_PER_MINUTE`` (1–60, 20) y ``MCP_CLAUDE_MAX_ROWS`` (1–50, 50).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from ai_service.mcp_server.config import SERVICE_ROOT, McpConfigError, _int_setting, dotenv_value

MODE_VAR = "MCP_CLAUDE_MODE"
EVAL, OPERATIONAL = "evaluacion", "operativo"
DSN_VAR = "MCP_CLAUDE_DSN"
OPERATIONAL_DSN_VAR = "MCP_CLAUDE_DSN_OPERATIVO"
OPERATOR_DOTENV = SERVICE_ROOT / ".env.mcp-claude"
READONLY_USER = "ai_readonly"
DEMO_EXCEPTION_VAR = "MCP_CLAUDE_EXCEPCION_DEMO"
DEMO_ROLE = "xiyansql_readonly"
MODEL_R_DSN_VAR = "DATABASE_URL_READONLY"
SERVICE_DOTENV = SERVICE_ROOT / ".env"
FORBIDDEN_PORTS = frozenset({5455, 8002, 8011})
LOOPBACK = frozenset({"127.0.0.1", "localhost"})
TLS_MODES = frozenset({"require", "verify-ca", "verify-full"})


@dataclass(frozen=True)
class ClaudeMcpSettings:
    dsn: str = field(repr=False)
    max_per_minute: int = 20
    max_rows: int = 50
    mode: str = EVAL
    demo_exception: bool = False


def load_settings(env: Mapping[str, str], *, operator_dotenv: Path = OPERATOR_DOTENV,
                  service_dotenv: Path = SERVICE_DOTENV) -> ClaudeMcpSettings:
    from psycopg.conninfo import conninfo_to_dict

    def read(name: str) -> str:
        return env.get(name, "").strip() or dotenv_value(operator_dotenv, name) or ""

    mode = read(MODE_VAR) or EVAL
    if mode not in (EVAL, OPERATIONAL):
        raise McpConfigError(f"{MODE_VAR} debe ser '{EVAL}' u '{OPERATIONAL}'.", MODE_VAR)
    exception = read(DEMO_EXCEPTION_VAR)
    if exception and (mode != OPERATIONAL or exception != DEMO_ROLE):
        raise McpConfigError(f"{DEMO_EXCEPTION_VAR} solo admite '{DEMO_ROLE}' y solo en modo operativo.", DEMO_EXCEPTION_VAR)
    var = OPERATIONAL_DSN_VAR if mode == OPERATIONAL else DSN_VAR
    dsn = read(var)
    if exception:  # credencial de Modelo R, solo del archivo del servicio (nunca del cliente ni del entorno)
        var, dsn = MODEL_R_DSN_VAR, dotenv_value(service_dotenv, MODEL_R_DSN_VAR) or ""
    if not dsn:
        raise McpConfigError(f"Falta {var} (entorno o ai-service/.env.mcp-claude).", var)
    try:
        params = conninfo_to_dict(dsn)
    except Exception:  # noqa: BLE001 - el mensaje podría contener la conexión
        raise McpConfigError(f"{var} no es una conexión válida.", var) from None
    host, user = str(params.get("host") or ""), params.get("user")
    if mode == EVAL:
        port = str(params.get("port") or "5432")
        if host not in LOOPBACK or not port.isdigit() or int(port) in FORBIDDEN_PORTS or user != READONLY_USER:
            raise McpConfigError(f"{var} debe usar {READONLY_USER} en una BD local aislada (nunca 5455 ni Neon).", var)
    elif user != (DEMO_ROLE if exception else READONLY_USER) or not host.endswith(".neon.tech") or params.get("sslmode") not in TLS_MODES:
        raise McpConfigError(f"{var} debe usar el rol {READONLY_USER} en *.neon.tech con TLS (sslmode=require o superior).",
                             var)
    return ClaudeMcpSettings(
        dsn=dsn,
        max_per_minute=_int_setting(env, "MCP_CLAUDE_MAX_PER_MINUTE", 20, 1, 60),
        max_rows=_int_setting(env, "MCP_CLAUDE_MAX_ROWS", 50, 1, 50),
        mode=mode,
        demo_exception=bool(exception),
    )
