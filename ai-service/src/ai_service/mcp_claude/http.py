"""ERP Claude por Streamable HTTP (Claude.ai mediante el túnel de Cloudflare), con OAuth de WorkOS.

Reutiliza SIN cambios la capa HTTP del MCP Modelo R (``mcp_server.config``/``http_app``/``auth``/``erp_identity``):
mismo emisor, mapa ``(iss, sub) → usuario ERP`` y vista de identidad; solo cambian el puerto y la audiencia.
Variables propias (entorno o ``ai-service/.env.mcp-claude``):

- ``MCP_CLAUDE_HTTP_PORT`` (8101), ``MCP_CLAUDE_OAUTH_RESOURCE`` (``http://localhost:8101/mcp`` o
  ``https://<host>/mcp``), ``MCP_CLAUDE_PUBLIC_ENABLED`` (0 por defecto; 1 = detrás del túnel, con autorización).
- ``MCP_CLAUDE_REMOTO_MODO``: ``evaluacion`` (por defecto, ``MCP_CLAUDE_DSN_REMOTO`` = copia ANONIMIZADA local) u
  ``operativo`` (Neon con ``ai_readonly``). En ambos casos el arranque exige permisos mínimos EFECTIVOS sin excepción:
  con el rol de Modelo R (``xiyansql_readonly``, lee fuera de la allowlist) el servidor NO arranca.
"""

from __future__ import annotations

import os
from pathlib import Path

from ai_service.mcp_claude.config import (
    EVAL, OPERATIONAL, OPERATOR_DOTENV, load_settings,
)
from ai_service.mcp_claude.server import ALLOWLIST_FILE, SERVER_NAME, build_server, verify_operational_role
from ai_service.mcp_server.config import (
    SERVICE_ROOT, McpConfigError, dotenv_value, load_http_settings, load_oauth_settings, load_public_profile,
)
from ai_service.mcp_server.limits import QueryLimiter
from ai_service.mcp_server.server import LOGGER, oauth_identity

DEFAULT_PORT = "8101"
DEMO_STORE = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "erp-mcp" / "claude" / "claves_demo.json"
SERVICE_DOTENV = SERVICE_ROOT / ".env"
MODEL_R_PORT = 8100


def _read(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or dotenv_value(OPERATOR_DOTENV, name) or default


def run_http() -> int:
    from mcp.server.auth.settings import AuthSettings

    from ai_service.execution.postgres_readonly import psycopg_connection_factory
    from ai_service.mcp_server.auth import JwksTokenVerifier, OAuthConfigError, discover_jwks_uri, jwks_key_resolver
    from ai_service.mcp_server.erp_identity import ErpIdentityResolver, psycopg_connect
    from ai_service.mcp_server.http_app import MCP_PATH, run_http as serve
    from ai_service.validation.allowlist import load_allowlist

    port = _read("MCP_CLAUDE_HTTP_PORT", DEFAULT_PORT)
    env = {**os.environ, "MCP_HTTP_PORT": port,
           "MCP_OAUTH_RESOURCE": _read("MCP_CLAUDE_OAUTH_RESOURCE", f"http://localhost:{port}/mcp"),
           "MCP_PUBLIC_ENABLED": _read("MCP_CLAUDE_PUBLIC_ENABLED", "0"),
           "MCP_ALLOWED_ORIGINS": _read("MCP_CLAUDE_ALLOWED_ORIGINS")}
    remote_mode = _read("MCP_CLAUDE_REMOTO_MODO", EVAL)
    try:
        http = load_http_settings(env)
        if http.port == MODEL_R_PORT:
            raise McpConfigError("MCP_CLAUDE_HTTP_PORT no puede ser el puerto del MCP Modelo R (8100).", "MCP_CLAUDE_HTTP_PORT")
        oauth = load_oauth_settings(env, http)
        if oauth is None:  # ERP Claude nunca se sirve por HTTP sin OAuth
            raise McpConfigError("OAuth obligatorio para ERP Claude por HTTP (MCP_OAUTH_* en .env.mcp).", "MCP_OAUTH_ISSUER")
        http = load_public_profile(env, http, oauth)
        if remote_mode == OPERATIONAL:
            settings = load_settings({"MCP_CLAUDE_MODE": OPERATIONAL, "MCP_CLAUDE_EXCEPCION_DEMO": "",
                                      "MCP_CLAUDE_DSN_OPERATIVO": _read("MCP_CLAUDE_DSN_OPERATIVO")})
        elif remote_mode == EVAL:
            settings = load_settings({"MCP_CLAUDE_MODE": EVAL, "MCP_CLAUDE_EXCEPCION_DEMO": "",
                                      "MCP_CLAUDE_DSN": _read("MCP_CLAUDE_DSN_REMOTO")})
        else:
            raise McpConfigError("MCP_CLAUDE_REMOTO_MODO debe ser 'evaluacion' u 'operativo'.", "MCP_CLAUDE_REMOTO_MODO")
        if settings.demo_exception:
            raise McpConfigError("La excepción de demostración (rol de Modelo R) está prohibida por HTTP.",
                                 "MCP_CLAUDE_EXCEPCION_DEMO")
        problems = verify_operational_role(psycopg_connection_factory(settings.dsn), load_allowlist(ALLOWLIST_FILE))
        if problems:  # sin aislamiento efectivo en la BD no se expone ejecutar_sql
            raise McpConfigError("El rol de la BD no cumple permisos mínimos: " + ", ".join(problems), "MCP_CLAUDE_DSN_REMOTO")
        verifier = JwksTokenVerifier(oauth, jwks_key_resolver(discover_jwks_uri(oauth.issuer)))
        resolver = ErpIdentityResolver(oauth.identity_map, psycopg_connect(oauth.identity_dsn), source=oauth.identity_source)
        if _read("MCP_CLAUDE_DEMO_KEYS_ENABLED", "0") == "1":  # claves demo (mismo mecanismo que Modelo R)
            from pathlib import Path

            from ai_service.mcp_server.claves_demo import (
                DEFAULT_STORE, DemoAwareResolver, DemoAwareVerifier, DemoKeyStore, check_store,
            )
            from ai_service.mcp_server.erp_identity import module_permissions

            store_file = Path(_read("MCP_CLAUDE_DEMO_KEYS_FILE", str(DEMO_STORE)))
            if store_file.resolve() == DEFAULT_STORE.resolve():  # almacén PROPIO: una clave de Modelo R no abre ERP Claude
                raise McpConfigError("ERP Claude no puede compartir el almacén de claves de Modelo R.", "MCP_CLAUDE_DEMO_KEYS_FILE")
            store, known = DemoKeyStore(store_file), frozenset(module_permissions())
            allowed = set((dotenv_value(SERVICE_DOTENV, "AI_MCP_ALLOWED_USER_IDS") or "").replace(" ", "").split(","))
            errors = check_store(store, set(oauth.identity_map.values()), allowed, known)
            if errors:
                raise McpConfigError("Claves demo: " + "; ".join(errors), "MCP_CLAUDE_DEMO_KEYS_ENABLED")
            verifier, resolver = DemoAwareVerifier(verifier, store, oauth.resource), DemoAwareResolver(resolver, store, known)
            LOGGER.warning("CLAVES DEMO de ERP Claude habilitadas: %d activa(s) | almacén propio fuera del repositorio",
                           sum(1 for k in store.keys().values() if store.active(k.id)))
        auth = AuthSettings(issuer_url=oauth.issuer, resource_server_url=oauth.resource, required_scopes=None,
                            validate_token_resource=True)
        label = ("Neon (ai_readonly, permisos mínimos)" if remote_mode == OPERATIONAL
                 else "copia restringida de Neon sincronizada cada minuto (solo columnas autorizadas)"
                 if "erp_mcp_claude_vivo" in settings.dsn else "copia anonimizada (no es Neon)")
        server = build_server(settings, identity=oauth_identity(resolver), remote=True, db_label=label,
                              limiter=QueryLimiter(settings.max_per_minute, 2), token_verifier=verifier, auth=auth)
    except (McpConfigError, OAuthConfigError) as exc:
        LOGGER.error("ERP Claude HTTP no arranca (fallo cerrado): %s", exc)
        return 2
    LOGGER.info("Servidor %s | streamable-http | http://127.0.0.1:%d%s | datos: %s | audiencia %s%s", SERVER_NAME,
                http.port, MCP_PATH, label, oauth.resource, " | PERFIL PUBLICO" if http.public_host else "")
    serve(server, http)
    return 0
