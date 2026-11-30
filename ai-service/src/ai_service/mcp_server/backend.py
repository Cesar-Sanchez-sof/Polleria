"""Cliente del MCP hacia FastAPI (``POST /v1/queries``): el mismo camino de seguridad que el proxy del ERP.

Cada consulta lleva el token interno **del MCP** (canal ``mcp``), una aserción P-9 HS256 de 60 s firmada
con la clave del MCP (``iss=polleria-mcp``) y ligada a su ``id_traza`` (``mcp-…``) con el rol del
asistente y los módulos, y el cuerpo CT-B. El cliente MCP solo aporta la
pregunta: usuario, rol y módulos salen de la configuración del servidor (:mod:`.config`).

Solo biblioteca estándar (``urllib``), sin dependencias nativas nuevas. Los errores se reducen a
:class:`BackendError` con un código fijo y un mensaje genérico: nunca cuerpos, tokens ni detalles de
FastAPI.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from ai_service.mcp_server.config import ASSISTANT_ROLE, McpSettings

MCP_ISSUER = "polleria-mcp"  # igual que ai_service.auth.identity.MCP_ISSUER (comprobado en las pruebas)
LIMA = timezone(timedelta(hours=-5), "America/Lima")  # Perú no aplica horario de verano
IDENTITY_TTL_S = 60
MAX_RESPONSE_BYTES = 1_000_000

# (método, url, cabeceras, cuerpo, timeout) -> (estado HTTP, cuerpo). Inyectable en pruebas.
Transport = Callable[[str, str, dict[str, str], bytes | None, float], tuple[int, bytes]]

MESSAGES = {
    "INVALID_QUESTION": "La pregunta no es válida.",
    "UNAUTHORIZED": "No autorizado.",
    "FORBIDDEN": "Acceso no permitido.",
    "RATE_LIMITED": "Demasiadas consultas; inténtalo de nuevo en unos minutos.",
    "TIMEOUT": "El ERP tardó demasiado en responder.",
    "UNAVAILABLE": "El ERP no está disponible por el momento.",
    "BAD_RESPONSE": "El ERP devolvió una respuesta inesperada.",
}


class BackendError(Exception):
    """Fallo controlado al consultar FastAPI. ``str(error)`` es seguro para el cliente MCP."""

    def __init__(self, code: str, status: int | None = None) -> None:
        super().__init__(MESSAGES[code])
        self.code = code
        self.status = status


@dataclass(frozen=True)
class QueryResult:
    id_traza: str
    http: int
    estado: str
    texto: str
    cifras: list[dict[str, str]]
    ms: int


def urllib_transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float) -> tuple[int, bytes]:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (URL validada: 127.0.0.1)
            return response.status, response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:  # 4xx/5xx: el cuerpo de error de FastAPI es genérico
        with exc:
            return exc.code, exc.read(MAX_RESPONSE_BYTES + 1)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def sign_identity(key: bytes, *, user_id: int, rol: str, trace_id: str, modules: tuple[str, ...], now: float,
                  issuer: str = MCP_ISSUER) -> str:
    """Aserción P-9 con el formato de ``lib/ai-assistant/identity.ts`` (HS256, 60 s, ligada a la traza), firmada
    con la clave propia del MCP y su emisor ``polleria-mcp`` (FastAPI no la acepta en el canal del proxy).
    ``issuer`` solo se cambia en las pruebas de seguridad, para comprobar que FastAPI rechaza otro emisor."""
    issued = int(now)
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    claims = {"rol": rol, "mod": list(modules), "iss": issuer, "aud": "ai-service", "sub": str(user_id),
              "jti": trace_id, "iat": issued, "exp": issued + IDENTITY_TTL_S}
    payload = _b64(json.dumps(claims, separators=(",", ":")).encode())
    signature = hmac.new(key, f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64(signature)}"


def new_trace_id() -> str:
    return f"mcp-{secrets.token_hex(8)}"


def _status_error(status: int) -> BackendError:
    if status in (400, 413, 415):
        return BackendError("INVALID_QUESTION", status)
    if status == 401:
        return BackendError("UNAUTHORIZED", status)
    if status == 403:
        return BackendError("FORBIDDEN", status)
    if status == 429:
        return BackendError("RATE_LIMITED", status)
    if status == 504:
        return BackendError("TIMEOUT", status)
    return BackendError("UNAVAILABLE", status)


class ErpBackend:
    def __init__(self, settings: McpSettings, transport: Transport = urllib_transport,
                 clock: Callable[[], float] = time.time) -> None:
        self._settings = settings
        self._transport = transport
        self._clock = clock

    @property
    def dev_user(self) -> tuple[int, tuple[str, ...]] | None:
        """Usuario y módulos fijados por el operador (solo stdio); ``None`` en HTTP."""
        if self._settings.user_id is None:
            return None
        return self._settings.user_id, self._settings.modules

    def _send(self, method: str, path: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
        try:
            status, raw = self._transport(method, self._settings.backend_url + path, headers, body, self._settings.timeout_s)
        except TimeoutError:
            raise BackendError("TIMEOUT") from None
        except urllib.error.URLError as exc:  # urlopen envuelve el timeout de conexión en URLError
            raise BackendError("TIMEOUT" if isinstance(exc.reason, TimeoutError) else "UNAVAILABLE") from None
        except OSError:
            raise BackendError("UNAVAILABLE") from None
        if len(raw) > MAX_RESPONSE_BYTES:
            raise BackendError("BAD_RESPONSE", status)
        return status, raw

    def health(self) -> int:
        """Comprueba ``GET /v1/health``; devuelve la latencia en ms."""
        started = time.perf_counter()
        status, raw = self._send("GET", "/v1/health", {"Accept": "application/json"}, None)
        if status != 200:
            raise _status_error(status)
        try:
            if json.loads(raw) != {"estado": "ok"}:
                raise BackendError("BAD_RESPONSE", status)
        except ValueError:
            raise BackendError("BAD_RESPONSE", status) from None
        return int((time.perf_counter() - started) * 1000)

    def query(self, pregunta: str, *, user_id: int, modules: tuple[str, ...], trace_id: str | None = None) -> QueryResult:
        """``user_id`` y ``modules`` los determina el servidor (operador en stdio, identidad OAuth+ERP en HTTP)."""
        settings = self._settings
        trace_id = trace_id or new_trace_id()
        now = self._clock()
        body = {
            "id_traza": trace_id,
            "usuario": {"id": user_id, "rol": ASSISTANT_ROLE},
            "mensaje": pregunta,
            "contexto": None,
            "historial": [],
            "fecha_referencia_lima": datetime.fromtimestamp(now, LIMA).date().isoformat(),
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Internal-Token": settings.token,
            "X-ERP-Identity": sign_identity(
                settings.identity_key, user_id=user_id, rol=ASSISTANT_ROLE, trace_id=trace_id,
                modules=modules, now=now,
            ),
        }
        started = time.perf_counter()
        status, raw = self._send("POST", "/v1/queries", headers, json.dumps(body, ensure_ascii=False).encode("utf-8"))
        ms = int((time.perf_counter() - started) * 1000)
        if status != 200:
            raise _status_error(status)
        return _parse_answer(raw, trace_id, status, ms)


def _parse_answer(raw: bytes, trace_id: str, status: int, ms: int) -> QueryResult:
    """Solo lo que el proxy muestra al usuario: estado, texto y cifras etiquetadas (nunca diagnóstico ni SQL)."""
    try:
        data: Any = json.loads(raw)
        estado, texto = data["estado"], data["texto"]
        if data["id_traza"] != trace_id or not isinstance(estado, str) or not isinstance(texto, str):
            raise ValueError
        labels = {item["marcador"]: item["etiqueta"] for item in ((data.get("detalle") or {}).get("etiquetas") or [])}
        cifras = [
            {"etiqueta": str(labels.get(figure["marcador"], figure["marcador"])), "valor": str(figure["valor"]),
             "unidad": str(figure["unidad"])}
            for figure in data.get("cifras") or []
        ]
    except (ValueError, TypeError, KeyError, AttributeError):
        raise BackendError("BAD_RESPONSE", status) from None
    return QueryResult(id_traza=trace_id, http=status, estado=estado, texto=texto, cifras=cifras, ms=ms)
