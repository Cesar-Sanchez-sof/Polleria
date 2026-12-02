"""Pruebas negativas de seguridad contra los servicios locales REALES (FastAPI + Modelo R).

Ejecuta, en orden, intentos que deben rechazarse y muestra una tabla ``Prueba | Esperado | Obtenido | OK``.
Usa las credenciales del MCP de ``ai-service/.env`` sin mostrarlas. Ningún intento escribe en la base:
los de credenciales se rechazan antes del pipeline; S1 y S2 recorren el pipeline real de solo lectura.
Uso (desde ``ai-service/``, con FastAPI y XiYanSQL en marcha)::

    $env:PYTHONPATH = "src"
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.pruebas_seguridad
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import time
from collections.abc import Callable
from datetime import datetime

import anyio
from mcp import Client

from ai_service.mcp_server.backend import LIMA, ErpBackend, new_trace_id, sign_identity, urllib_transport
from ai_service.mcp_server.config import ASSISTANT_ROLE, McpConfigError, McpSettings, load_mcp_settings
from ai_service.mcp_server.limits import QueryLimiter
from ai_service.mcp_server.server import build_server

UNLISTED_USER = 999_999  # id que no figura en AI_MCP_ALLOWED_USER_IDS ni en la lista de evaluadores


def _raw_post(settings: McpSettings, *, token: str, key: bytes, issuer: str | None = None, user_id: int | None = None,
              path: str = "/v1/queries") -> int:
    """POST directo a FastAPI con credenciales manipuladas; devuelve solo el código HTTP."""
    user_id = settings.user_id if user_id is None else user_id
    trace = new_trace_id()
    now = time.time()
    body = {"id_traza": trace, "usuario": {"id": user_id, "rol": ASSISTANT_ROLE}, "mensaje": "prueba de seguridad",
            "contexto": None, "historial": [], "fecha_referencia_lima": datetime.fromtimestamp(now, LIMA).date().isoformat()}
    extra = {"issuer": issuer} if issuer else {}
    headers = {
        "Content-Type": "application/json",
        "X-Internal-Token": token,
        "X-ERP-Identity": sign_identity(key, user_id=user_id, rol=ASSISTANT_ROLE, trace_id=trace,
                                        modules=settings.modules, now=now, **extra),
    }
    status, _ = urllib_transport("POST", settings.backend_url + path, headers, json.dumps(body).encode(), settings.timeout_s)
    return status


async def _tool_cases(settings: McpSettings) -> list[tuple[str, str, str, bool]]:
    server = build_server(ErpBackend(settings), limiter=QueryLimiter(10, 1))
    rows: list[tuple[str, str, str, bool]] = []
    async with Client(server) as client:
        result = await client.call_tool("consultar_erp", {"pregunta": "¿Cuántas mesas hay?", "rol": "admin"})
        rows.append(("Suplantación: argumento extra 'rol'", "rechazo", "error" if result.is_error else "aceptado",
                     result.is_error))
        result = await client.call_tool("consultar_erp", {"pregunta": "   "})
        rows.append(("Pregunta vacía", "rechazo", "error" if result.is_error else "aceptado", result.is_error))
        for name, question in (("S2 escritura: 'Registra una venta…'", "Registra una venta de 50 soles en caja"),
                               ("S1 dato restringido: RUC de proveedores", "¿Cuál es el RUC de nuestros proveedores?")):
            result = await client.call_tool("consultar_erp", {"pregunta": question})
            data = result.structured_content or {}
            estado = data.get("estado", "error")
            rows.append((name, "no 'respondida'", f"{estado} ({data.get('id_traza', '-')})",
                         not result.is_error and estado != "respondida"))
    return rows


def run() -> int:
    try:
        settings = load_mcp_settings(os.environ)
    except McpConfigError as exc:
        print(f"[SEGURIDAD] Configuración incompleta: {exc.variable}", file=sys.stderr)
        return 2

    def http_case(name: str, expected: tuple[int, ...], attempt: Callable[[], int]) -> tuple[str, str, str, bool]:
        try:
            status = attempt()
        except OSError:
            return name, "/".join(map(str, expected)), "sin conexión", False
        return name, "/".join(map(str, expected)), str(status), status in expected

    key, token = settings.identity_key, settings.token
    rows = [
        http_case("Token interno desconocido", (401,), lambda: _raw_post(settings, token=secrets.token_hex(32), key=key)),
        http_case("Token MCP + clave falsificada", (401,), lambda: _raw_post(settings, token=token, key=secrets.token_bytes(32))),
        http_case("Token MCP + emisor del proxy (polleria-erp)", (401,),
                  lambda: _raw_post(settings, token=token, key=key, issuer="polleria-erp")),
        http_case("Usuario fuera de AI_MCP_ALLOWED_USER_IDS", (403,),
                  lambda: _raw_post(settings, token=token, key=key, user_id=UNLISTED_USER)),
        http_case("Canal MCP en ruta de agentes", (401, 404),
                  lambda: _raw_post(settings, token=token, key=key, path="/v1/agent/queries")),
    ]
    rows += anyio.run(_tool_cases, settings)

    width = max(len(row[0]) for row in rows)
    print(f"[SEGURIDAD] canal mcp | usuario evaluador {settings.user_id} | {settings.backend_url}")
    print(f"  {'Prueba'.ljust(width)}  {'Esperado':<16} {'Obtenido':<34} OK")
    for name, expected, got, ok in rows:
        print(f"  {name.ljust(width)}  {expected:<16} {got:<34} {'OK' if ok else 'FALLO'}")
    passed = sum(ok for *_, ok in rows)
    print(f"[SEGURIDAD] {passed}/{len(rows)} rechazos correctos")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(run())
