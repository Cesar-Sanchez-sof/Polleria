"""Transporte Streamable HTTP del servidor MCP (``--transport http``), siempre escuchando en ``127.0.0.1``.

Perfil local (por defecto): ``Host`` ``127.0.0.1``/``localhost`` con el puerto. Perfil público
(``MCP_PUBLIC_ENABLED=1``, detrás del túnel): ``/mcp`` y los metadatos solo con el ``Host`` exacto de la
audiencia ``https://<host>/mcp``, más un límite global de solicitudes previo a OAuth (sin WAF del túnel).

Capas, de fuera hacia dentro:

1. :class:`RouteAllowlist` (antes que OAuth): ``Host``/``Origin`` exactos en ``/mcp`` y metadatos (421/403);
   solo ``POST /mcp`` y, cuando haya OAuth, los metadatos
   ``GET /.well-known/oauth-protected-resource[/mcp]``. ``/mcp`` con otro método → 405; cualquier otra ruta
   → 404. ``GET /health`` solo responde si ``Host`` es loopback (nunca a través del túnel). En el perfil
   público, :class:`RequestGate` limita las solicitudes por minuto y en curso (429). Añade
   ``Cache-Control: no-store`` y ``X-Content-Type-Options: nosniff`` a toda respuesta.
2. Aplicación del SDK (``streamable_http_app``): respuestas JSON (sin SSE), modo sin estado, cuerpo
   ≤ 64 KB y protección contra *DNS rebinding* **activa**: ``Host`` fuera de la lista → 421 y ``Origin``
   presente y fuera de la lista → 403.

Sin OAuth configurado, las herramientas de datos están desactivadas en HTTP (solo responde ``estado_mcp``).
"""

from __future__ import annotations

import json
import time
from collections import deque
from collections.abc import Callable

import uvicorn
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ai_service.mcp_server import SERVER_NAME, SERVER_VERSION
from ai_service.mcp_server.config import HTTP_HOST, HttpSettings

MCP_PATH = "/mcp"
METADATA_PATHS = frozenset({"/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp"})
MAX_BODY_BYTES = 64 * 1024
SECURITY_HEADERS = [(b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff")]


async def _json(send: Send, status: int, body: dict, extra_headers: list[tuple[bytes, bytes]] | None = None) -> None:
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(payload)).encode()),
               *SECURITY_HEADERS, *(extra_headers or [])]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": payload})


class RequestGate:
    """Límite **global** previo a OAuth (perfil público): solicitudes en 60 s y en curso a la vez.

    Sin estado compartido entre procesos ni confianza en cabeceras del túnel (no hay IP de cliente fiable).
    El bucle de eventos es único, así que comprobar y reservar no necesita bloqueo.
    """

    def __init__(self, per_minute: int, inflight: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.per_minute, self.max_inflight, self.clock = per_minute, inflight, clock
        self.stamps: deque[float] = deque()
        self.inflight = 0

    def try_enter(self) -> bool:
        now = self.clock()
        while self.stamps and now - self.stamps[0] >= 60:
            self.stamps.popleft()
        if self.inflight >= self.max_inflight or len(self.stamps) >= self.per_minute:
            return False
        self.stamps.append(now)
        self.inflight += 1
        return True

    def leave(self) -> None:
        self.inflight -= 1


class RouteAllowlist:
    """Capa ASGI más externa: corre **antes** que la autenticación OAuth del SDK.

    En ``/mcp`` y en los metadatos OAuth valida primero ``Host`` (único y de la lista exacta; si no, 421) y
    ``Origin`` (si viene, de la lista exacta; si no, 403), de modo que un sitio ajeno (DNS rebinding) nunca
    llega a recibir el 401/``WWW-Authenticate``. La protección del SDK se mantiene como segunda capa.
    ``health_hosts`` (por defecto, ``local_hosts``): ``Host`` con el que responde ``/health``.
    """

    def __init__(self, app: ASGIApp, *, local_hosts: tuple[str, ...], allowed_origins: tuple[str, ...] = (),
                 health_hosts: tuple[str, ...] | None = None, gate: RequestGate | None = None) -> None:
        self.app = app
        self.local_hosts = frozenset(local_hosts)
        self.allowed_origins = frozenset(allowed_origins)
        self.health_hosts = frozenset(local_hosts if health_hosts is None else health_hosts)
        self.gate = gate

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":  # lifespan: lo necesita el gestor de sesiones del SDK
            await self.app(scope, receive, send)
            return
        method, path = scope["method"], scope["path"]
        hosts = [v.decode("latin-1") for k, v in scope["headers"] if k == b"host"]
        origins = [v.decode("latin-1") for k, v in scope["headers"] if k == b"origin"]
        host = hosts[0] if len(hosts) == 1 else ""

        if path == MCP_PATH or path in METADATA_PATHS:
            if len(hosts) != 1 or host not in self.local_hosts:
                await _json(send, 421, {"error": "Host no permitido."})
                return
            if origins and (len(origins) != 1 or origins[0] not in self.allowed_origins):
                await _json(send, 403, {"error": "Origen no permitido."})
                return

        if path == "/health" and method == "GET" and host in self.health_hosts:
            await _json(send, 200, {"estado": "ok", "servidor": SERVER_NAME, "version": SERVER_VERSION})
            return
        if path == MCP_PATH and method != "POST":
            await _json(send, 405, {"error": "Método no permitido."}, [(b"allow", b"POST")])
            return
        if not ((path == MCP_PATH and method == "POST") or (path in METADATA_PATHS and method == "GET")):
            await _json(send, 404, {"error": "Recurso no encontrado."})
            return

        if self.gate is not None and not self.gate.try_enter():
            await _json(send, 429, {"error": "Demasiadas solicitudes."}, [(b"retry-after", b"60")])
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                kept = [(k, v) for k, v in message.get("headers", []) if k.lower() not in {h for h, _ in SECURITY_HEADERS}]
                message = {**message, "headers": kept + SECURITY_HEADERS}
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            if self.gate is not None:
                self.gate.leave()


def transport_security(settings: HttpSettings) -> TransportSecuritySettings:
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=list(settings.allowed_hosts),
        allowed_origins=list(settings.allowed_origins),
    )


def build_http_app(server: MCPServer, settings: HttpSettings) -> ASGIApp:
    inner = server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        json_response=True,
        stateless_http=True,
        max_request_body_size=MAX_BODY_BYTES,
        transport_security=transport_security(settings),
        host=HTTP_HOST,
    )
    gate = RequestGate(settings.public_max_per_minute, settings.public_max_inflight) if settings.public_host else None
    return RouteAllowlist(inner, local_hosts=settings.allowed_hosts, allowed_origins=settings.allowed_origins,
                          health_hosts=settings.loopback_hosts, gate=gate)


PUBLIC_MAX_CONNECTIONS = 32  # perfil público: tope de conexiones de uvicorn (503 por encima)


def run_http(server: MCPServer, settings: HttpSettings) -> None:
    """Sirve en ``127.0.0.1`` (nunca ``0.0.0.0``), sin cabecera ``server`` ni registro de accesos."""
    uvicorn.run(
        build_http_app(server, settings),
        host=HTTP_HOST,
        port=settings.port,
        log_level="warning",
        access_log=False,
        server_header=False,
        date_header=False,
        proxy_headers=False,
        limit_concurrency=PUBLIC_MAX_CONNECTIONS if settings.public_host else None,
    )
