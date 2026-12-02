"""Arranque del servidor MCP (desarrollo local).

Uso (desde ``ai-service/``; nunca con el ``.venv`` de Modelo R)::

    $env:PYTHONPATH = "src"
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server                     # stdio
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server --transport http    # http://127.0.0.1:8100/mcp

- ``stdio``: el usuario evaluador lo fija el operador (``MCP_DEV_USER_ID``, del entorno o de
  ``ai-service/.env.mcp``). El proceso espera a un cliente MCP por ``stdin``; ``Ctrl+C`` lo detiene.
- ``http``: Streamable HTTP solo en ``127.0.0.1``. ``MCP_DEV_USER_ID`` **no** se usa. Sin OAuth, las
  herramientas de datos están desactivadas y solo responde ``estado_mcp``. Con OAuth (``MCP_OAUTH_*``,
  ``MCP_IDENTITY_MAP`` y ``MCP_IDENTITY_DSN``), todo ``/mcp`` exige un Bearer válido y cada consulta usa el
  usuario ERP de ``(iss, sub)``. Cambiar el mapa exige reiniciar el servidor.
- Perfil público (``MCP_PUBLIC_ENABLED=1``, deshabilitado por defecto): audiencia ``https://<host>/mcp`` y
  ``Host`` exacto, fuente ``vista`` obligatoria y límites globales previos a OAuth; sigue escuchando solo en
  ``127.0.0.1`` (el túnel es el único camino desde Internet). Ver :func:`config.load_public_profile`.

Registros solo en ``stderr``. Sin configuración válida del ERP, el servidor arranca igual y sus
herramientas del ERP responden "no configurado" (el motivo, sin valores, queda en el registro).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping

from ai_service.mcp_server import SERVER_NAME, SERVER_VERSION
from ai_service.mcp_server.backend import ErpBackend
from ai_service.mcp_server.config import (
    IDENTITY_KEY_VAR,
    SERVICE_ROOT,
    TOKEN_VAR,
    McpConfigError,
    OAuthSettings,
    dotenv_value,
    load_http_settings,
    load_mcp_settings,
    load_oauth_settings,
    load_public_profile,
)
from ai_service.mcp_server.limits import QueryLimiter
from ai_service.mcp_server.server import LOGGER, build_server, configure_logging, oauth_identity


def config_diagnostics(env: Mapping[str, str], failing: str) -> dict[str, object]:
    """Qué configuración falla y dónde se buscó: solo nombres y booleanos, nunca valores."""
    return {
        "variable": failing,
        "MCP_DEV_USER_ID_en_entorno": bool(env.get("MCP_DEV_USER_ID", "").strip()),
        "MCP_DEV_USER_ID_en_env_mcp": dotenv_value(SERVICE_ROOT / ".env.mcp", "MCP_DEV_USER_ID") is not None,
        f"{TOKEN_VAR}_encontrado": bool(env.get(TOKEN_VAR, "").strip() or dotenv_value(SERVICE_ROOT / ".env", TOKEN_VAR)),
        f"{IDENTITY_KEY_VAR}_encontrada": bool(
            env.get(IDENTITY_KEY_VAR, "").strip() or dotenv_value(SERVICE_ROOT / ".env", IDENTITY_KEY_VAR)
        ),
    }


def run_stdio() -> None:
    pending = limiter = None
    try:
        settings = load_mcp_settings(os.environ)
    except McpConfigError as exc:
        pending = config_diagnostics(os.environ, exc.variable)
        LOGGER.warning("ERP no configurado: %s | diagnostico %s", exc, json.dumps(pending, ensure_ascii=False))
        backend = None
    else:
        LOGGER.info("ERP: %s | canal mcp | usuario evaluador %s | %d modulos | timeout %.0f s | limites %d/min, %d simultanea",
                    settings.backend_url, settings.user_id, len(settings.modules), settings.timeout_s,
                    settings.max_per_minute, settings.max_concurrent)
        backend = ErpBackend(settings)
        limiter = QueryLimiter(settings.max_per_minute, settings.max_concurrent)
    server = build_server(backend, pending=pending, limiter=limiter)
    LOGGER.info("Servidor %s %s iniciado | transporte stdio | esperando cliente MCP", SERVER_NAME, SERVER_VERSION)
    server.run()  # stdio por defecto


def _oauth_server(oauth: OAuthSettings):
    """Servidor HTTP con OAuth: verificador JWKS, identidad ERP en Neon y credenciales MCP → FastAPI.

    Cualquier fallo de configuración o de los metadatos del emisor impide arrancar (fallo cerrado).
    """
    from mcp.server.auth.settings import AuthSettings

    from ai_service.mcp_server.auth import JwksTokenVerifier, discover_jwks_uri, jwks_key_resolver
    from ai_service.mcp_server.erp_identity import ErpIdentityResolver, psycopg_connect

    backend_settings = load_mcp_settings(os.environ, require_dev_user=False)
    allowed = (dotenv_value(SERVICE_ROOT / ".env", "AI_MCP_ALLOWED_USER_IDS") or "").replace(" ", "").split(",")
    unlisted = sorted({uid for uid in oauth.identity_map.values() if str(uid) not in allowed})
    if unlisted:  # FastAPI los rechazaría igualmente (403); se avisa para corregir el mapa o la lista
        LOGGER.warning("Usuarios del mapa fuera de AI_MCP_ALLOWED_USER_IDS: %s", unlisted)
    verifier = JwksTokenVerifier(oauth, jwks_key_resolver(discover_jwks_uri(oauth.issuer)))
    resolver = ErpIdentityResolver(oauth.identity_map, psycopg_connect(oauth.identity_dsn), source=oauth.identity_source)
    if oauth.identity_source != "vista":
        LOGGER.warning("Identidad ERP con credencial TEMPORAL de Modelo R (%s): solo pruebas locales; "
                       "prohibida para exposicion publica (MCP-08)", oauth.identity_source)
    mode = "OAuth + usuario ERP verificado"
    from ai_service.mcp_server.claves_demo import (
        ENABLED_VAR, DemoAwareResolver, DemoAwareVerifier, DemoKeyStore, check_store, demo_enabled, store_path,
    )

    if demo_enabled(dict(os.environ), SERVICE_ROOT / ".env.mcp"):  # método B, adicional y desactivado por defecto
        from ai_service.mcp_server.erp_identity import module_permissions

        store, known = DemoKeyStore(store_path(dict(os.environ))), frozenset(module_permissions())
        errors = check_store(store, set(oauth.identity_map.values()), set(allowed), known)
        if errors:
            raise McpConfigError("Claves demo: " + "; ".join(errors), ENABLED_VAR)
        verifier = DemoAwareVerifier(verifier, store, oauth.resource)
        resolver = DemoAwareResolver(resolver, store, known)
        mode += " | claves demo individuales"
        LOGGER.warning("CLAVES DEMO habilitadas: %d registrada(s), %d activa(s) | almacén fuera del repositorio",
                       len(store.keys()), sum(1 for k in store.keys().values() if store.active(k.id)))
    auth = AuthSettings(issuer_url=oauth.issuer, resource_server_url=oauth.resource, required_scopes=None,
                        validate_token_resource=True)
    return build_server(
        ErpBackend(backend_settings),
        transport="streamable-http",
        limiter=QueryLimiter(backend_settings.max_per_minute, backend_settings.max_concurrent),
        identity=oauth_identity(resolver),
        identity_mode=mode,
        token_verifier=verifier,
        auth=auth,
    )


def run_http() -> int:
    from ai_service.mcp_server.auth import OAuthConfigError
    from ai_service.mcp_server.http_app import MCP_PATH, run_http as serve  # uvicorn solo en modo HTTP

    try:
        http = load_http_settings(os.environ)
        oauth = load_oauth_settings(os.environ, http)
        http = load_public_profile(os.environ, http, oauth)
        server = _oauth_server(oauth) if oauth is not None else build_server(
            None, transport="streamable-http",
            pending={"motivo": "OAuth pendiente: herramientas de datos desactivadas en HTTP"},
        )
    except (McpConfigError, OAuthConfigError) as exc:  # nunca se arranca con OAuth parcial o emisor inaccesible
        LOGGER.error("Configuración HTTP/OAuth inválida: %s", exc)
        return 2
    LOGGER.info("Servidor %s %s iniciado | transporte streamable-http | http://127.0.0.1:%d%s | origenes permitidos: %d",
                SERVER_NAME, SERVER_VERSION, http.port, MCP_PATH, len(http.allowed_origins))
    if oauth is None:
        LOGGER.warning("Sin OAuth: consultar_erp y estado_erp desactivadas en HTTP")
    else:
        LOGGER.info("OAuth: emisor %s | audiencia %s | usuarios mapeados %d | fuente %s", oauth.issuer, oauth.resource,
                    len(oauth.identity_map), oauth.identity_source)
    if http.public_host:
        LOGGER.warning("PERFIL PUBLICO: Host exacto %s | limites globales %d/min y %d en curso | /health solo loopback",
                       http.public_host, http.public_max_per_minute, http.public_max_inflight)
    serve(server, http)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai_service.mcp_server")
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio")
    args = parser.parse_args(argv)
    configure_logging()
    code = 0
    try:
        if args.transport == "http":
            code = run_http()
        else:
            run_stdio()
    except KeyboardInterrupt:
        pass
    LOGGER.info("Servidor %s detenido", SERVER_NAME)
    return code


if __name__ == "__main__":
    sys.exit(main())
