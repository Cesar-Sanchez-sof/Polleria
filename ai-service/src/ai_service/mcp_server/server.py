"""Construcción del servidor MCP (``MCPServer`` del SDK v2) y sus herramientas.

- ``estado_mcp``: estado del propio servidor; no contacta al ERP.
- ``estado_erp``: ``GET /v1/health`` de FastAPI y su latencia.
- ``consultar_erp``: una pregunta en lenguaje natural a Modelo R v1.7 por ``POST /v1/queries``.

Ninguna herramienta acepta usuario, rol ni módulos, y todas rechazan argumentos no declarados
(``additionalProperties: false``). La identidad la da un *proveedor* del servidor en cada llamada: el
usuario fijado por el operador (stdio) o la identidad OAuth verificada y resuelta en el ERP (HTTP,
:func:`oauth_identity`). Sin proveedor, las herramientas de datos están desactivadas. Los errores llegan
al cliente como ``ToolError`` con mensajes genéricos. Cada llamada deja una línea JSON en el logger
``ai_service.mcp.audit`` (``stderr``) con códigos y tiempos; en ``consultar_erp``, también el ``id_traza``
(``mcp-…``) aunque la consulta falle, para correlacionarla con FastAPI. Nunca la pregunta, la respuesta,
tokens ni el usuario.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections.abc import Callable
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.tools import Tool
from mcp.types import ToolAnnotations
from pydantic import ConfigDict, Field

from ai_service.mcp_server import SERVER_NAME, SERVER_VERSION
from ai_service.mcp_server.backend import BackendError, ErpBackend, new_trace_id
from ai_service.mcp_server.config import DEFAULT_MAX_CONCURRENT, DEFAULT_MAX_PER_MINUTE
from ai_service.mcp_server.erp_identity import ErpIdentity, ErpIdentityResolver, IdentityDenied, IdentityUnavailable
from ai_service.mcp_server.limits import LimitExceeded, QueryLimiter

# Devuelve la identidad ERP de la llamada en curso y la clave de su límite por usuario; lanza
# IdentityDenied / IdentityUnavailable si no hay un usuario autorizado.
IdentityProvider = Callable[[], tuple[ErpIdentity, str]]

LOGGER = logging.getLogger("ai_service.mcp")
AUDIT_LOGGER = logging.getLogger("ai_service.mcp.audit")
LOG_FORMAT = "%(asctime)s [MCP] %(levelname)s %(message)s"
MAX_QUESTION_CHARS = 1000  # mismo límite que CT-B (QueryRequest.mensaje)

INSTRUCTIONS = (
    "Servidor MCP del ERP de la pollería. Da acceso de solo lectura al asistente Modelo R v1.7; "
    "la identidad y los permisos los determina el servidor, nunca el cliente."
)
NOT_CONFIGURED = "El servidor MCP no tiene configurado el acceso al ERP."
ACCESS_DENIED = "Acceso no permitido."
IDENTITY_UNAVAILABLE = "No se pudo verificar tu identidad en el ERP; inténtalo más tarde."
LIMIT_MESSAGES = {
    "BUSY": "Hay otra consulta en curso; inténtalo cuando termine.",
    "RATE_LIMITED": "Demasiadas consultas; inténtalo de nuevo en un minuto.",
}
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=False, open_world_hint=False)

Pregunta = Annotated[
    str,
    Field(min_length=1, max_length=MAX_QUESTION_CHARS, description="Pregunta en lenguaje natural sobre el negocio."),
]


def configure_logging(level: int = logging.INFO) -> None:
    """Registros a ``stderr``: con ``stdio``, ``stdout`` es exclusivo del protocolo.

    Se configura antes de crear ``MCPServer``, cuyo ``logging.basicConfig`` deja de tener efecto.
    """
    logging.basicConfig(level=level, format=LOG_FORMAT, stream=sys.stderr, force=True)


def _audit(tool: str, started: float, **fields: Any) -> None:
    entry = {"evento": "herramienta_mcp", "herramienta": tool, **fields, "ms": int((time.perf_counter() - started) * 1000)}
    AUDIT_LOGGER.info(json.dumps(entry, ensure_ascii=False))


def _strict(tool: Tool) -> Tool:
    """Rechaza argumentos no declarados (p. ej. ``usuario`` o ``rol``) en la validación y lo anuncia en el esquema."""
    base = tool.fn_metadata.arg_model
    tool.fn_metadata.arg_model = type(base.__name__, (base,), {"model_config": ConfigDict(extra="forbid", arbitrary_types_allowed=True)})
    tool.parameters = {**tool.parameters, "additionalProperties": False}
    return tool


def static_identity(user_id: int, modules: tuple[str, ...]) -> IdentityProvider:
    """stdio: el usuario evaluador fijado por el operador (``MCP_DEV_USER_ID``)."""
    identity = ErpIdentity(user_id=user_id, modules=modules)
    return lambda: (identity, "stdio")


def oauth_identity(resolver: ErpIdentityResolver) -> IdentityProvider:
    """HTTP: ``(iss, sub)`` del access token ya verificado por el SDK → usuario ERP comprobado en Neon."""

    def current() -> tuple[ErpIdentity, str]:
        token = get_access_token()
        if token is None or not token.subject:
            raise IdentityDenied("NO_TOKEN")
        issuer = (token.claims or {}).get("iss")
        return resolver.resolve(issuer, token.subject), f"{issuer}|{token.subject}"

    return current


def build_tools(
    backend: ErpBackend | None,
    *,
    transport: str = "stdio",
    pending: dict[str, Any] | None = None,
    limiter: QueryLimiter | None = None,
    identity: IdentityProvider | None = None,
    identity_mode: str = "fijada por el operador (desarrollo)",
) -> list[Tool]:
    limiter = limiter or QueryLimiter(DEFAULT_MAX_PER_MINUTE, DEFAULT_MAX_CONCURRENT)
    enabled = backend is not None and identity is not None

    def current_identity(tool: str, started: float, **trace: str) -> tuple[ErpIdentity, str]:
        if not enabled:
            _audit(tool, started, **trace, codigo="NOT_CONFIGURED")
            raise ToolError(NOT_CONFIGURED)
        try:
            return identity()  # type: ignore[misc]
        except IdentityDenied as exc:
            _audit(tool, started, **trace, codigo=f"IDENTITY_{exc.code}")
            raise ToolError(ACCESS_DENIED) from None
        except IdentityUnavailable:
            _audit(tool, started, **trace, codigo="IDENTITY_UNAVAILABLE")
            raise ToolError(IDENTITY_UNAVAILABLE) from None

    def estado_mcp() -> dict[str, Any]:
        """Estado del servidor MCP del ERP (no consulta datos)."""
        started = time.perf_counter()
        _audit("estado_mcp", started)
        status: dict[str, Any] = {
            "servidor": SERVER_NAME,
            "version": SERVER_VERSION,
            "transporte": transport,
            "erp_configurado": enabled,
            "identidad": identity_mode,
            "acceso": "solo lectura",
        }
        if not enabled and pending:
            status["configuracion_pendiente"] = pending  # solo nombres y booleanos, nunca valores
        return status

    def estado_erp() -> dict[str, Any]:
        """Comprueba que el servicio de Modelo R (FastAPI) responde y mide su latencia."""
        started = time.perf_counter()
        current_identity("estado_erp", started)
        try:
            latency = backend.health()
        except BackendError as exc:
            _audit("estado_erp", started, http=exc.status, codigo=exc.code)
            raise ToolError(str(exc)) from None
        _audit("estado_erp", started, http=200)
        return {"fastapi": "accesible", "latencia_ms": latency}

    def consultar_erp(pregunta: Pregunta) -> dict[str, Any]:
        """Responde una pregunta sobre el negocio con Modelo R v1.7 (SQL de solo lectura validado).

        Ejemplo: "¿Cuántas mesas tiene el restaurante?". No registra ni modifica datos.
        """
        started = time.perf_counter()
        trace_id = new_trace_id()  # antes de cualquier rechazo: toda salida queda en la auditoría con su id_traza
        user, rate_key = current_identity("consultar_erp", started, id_traza=trace_id)
        if not pregunta.strip():
            _audit("consultar_erp", started, id_traza=trace_id, codigo="INVALID_QUESTION")
            raise ToolError("La pregunta no puede estar vacía.")
        try:
            with limiter.acquire(rate_key):
                result = backend.query(pregunta.strip(), user_id=user.user_id, modules=user.modules,  # type: ignore[union-attr]
                                       trace_id=trace_id)
        except LimitExceeded as exc:
            _audit("consultar_erp", started, id_traza=trace_id, codigo=exc.code)
            raise ToolError(LIMIT_MESSAGES[exc.code]) from None
        except BackendError as exc:
            _audit("consultar_erp", started, id_traza=trace_id, http=exc.status, codigo=exc.code)
            raise ToolError(str(exc)) from None
        _audit("consultar_erp", started, id_traza=result.id_traza, http=result.http, estado=result.estado,
               backend_ms=result.ms)
        return {"estado": result.estado, "texto": result.texto, "cifras": result.cifras, "id_traza": result.id_traza}

    functions: list[tuple[Callable[..., Any], str]] = [
        (estado_mcp, "Estado del servidor MCP"),
        (estado_erp, "Estado del ERP (Modelo R)"),
        (consultar_erp, "Consultar el ERP"),
    ]
    return [_strict(Tool.from_function(fn, title=title, annotations=READ_ONLY)) for fn, title in functions]


def build_server(
    backend: ErpBackend | None = None,
    *,
    transport: str = "stdio",
    pending: dict[str, Any] | None = None,
    limiter: QueryLimiter | None = None,
    identity: IdentityProvider | None = None,
    identity_mode: str | None = None,
    token_verifier: TokenVerifier | None = None,
    auth: AuthSettings | None = None,
) -> MCPServer:
    """``token_verifier`` + ``auth`` (solo HTTP): todo ``/mcp`` exige un Bearer válido y el SDK publica los
    metadatos RFC 9728. Para compatibilidad con stdio, un ``backend`` sin ``identity`` usa el usuario del
    operador de su configuración."""
    if identity is None and backend is not None and transport == "stdio" and backend.dev_user is not None:
        identity = static_identity(*backend.dev_user)
    if identity_mode is None:
        identity_mode = "fijada por el operador (desarrollo)" if transport == "stdio" else "OAuth (pendiente)"
    return MCPServer(
        name=SERVER_NAME,
        title="ERP Pollería · Modelo R v1.7",
        version=SERVER_VERSION,
        instructions=INSTRUCTIONS,
        log_level="WARNING",
        tools=build_tools(backend, transport=transport, pending=pending, limiter=limiter, identity=identity,
                          identity_mode=identity_mode),
        token_verifier=token_verifier,
        auth=auth,
    )
