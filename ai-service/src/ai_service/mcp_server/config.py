"""Configuración del servidor MCP con fallo seguro (modo **desarrollo local por stdio**).

Variables (solo se leen estas):

- ``MCP_BACKEND_URL``: FastAPI de Modelo R; por defecto ``http://127.0.0.1:8002``. Solo se admite
  ``http://127.0.0.1:<puerto>``: el MCP nunca habla con un ai-service remoto.
- ``MCP_DEV_USER_ID``: id del usuario del ERP con el que consulta el MCP en desarrollo. Lo fija el
  **operador**, nunca el cliente MCP; debe estar en ``AI_SERVICE_EVAL_ALLOWED_USER_IDS`` de FastAPI.
  Del entorno o, si falta, de ``ai-service/.env.mcp`` (archivo del operador, ignorado por Git), para no
  depender de cómo un cliente como MCP Inspector propaga las variables al proceso.
- ``MCP_DEV_MODULES`` (opcional): subconjunto de módulos del ERP separados por comas; por defecto
  todos los de ``knowledge/erp_modules_v1.json`` (los que firma el proxy para un ADMIN).
- ``MCP_TIMEOUT_S``: espera máxima a FastAPI, 1–60 s (por defecto 55; peor caso del pipeline: 50 s).
- ``MCP_MAX_PER_MINUTE`` (1–60, por defecto 10) y ``MCP_MAX_CONCURRENT`` (1–4, por defecto 1): límites de
  ``consultar_erp`` **por proceso** (no compartidos entre procesos; revisar antes de publicar el servicio).
- Credenciales de **servicio propias del MCP** (nunca las del proxy del ERP): ``AI_MCP_INTERNAL_TOKEN`` y
  ``AI_MCP_IDENTITY_KEY``, del entorno o de ``ai-service/.env``. FastAPI las reconoce como canal ``mcp`` y
  solo acepta aserciones P-9 con ``iss=polleria-mcp`` para los usuarios de ``AI_MCP_ALLOWED_USER_IDS``.

Sin configuración válida, :func:`load_mcp_settings` lanza :class:`McpConfigError` con un mensaje que nunca
incluye valores; el servidor arranca igual, pero las herramientas del ERP responden "no configurado".

Transporte HTTP: :func:`load_http_settings` (puerto y orígenes), :func:`load_oauth_settings` (emisor,
audiencia única, mapa ``(iss, sub) → erp_user_id`` y conexión de identidad) y :func:`load_public_profile`
(perfil público tras el túnel, deshabilitado por defecto); ver su documentación.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[3]  # ai-service/
MODULES_FILE = SERVICE_ROOT / "knowledge" / "erp_modules_v1.json"

ASSISTANT_ROLE = "contador_demo"  # mismo rol que asigna el proxy del ERP a un ADMIN (assistantRoleFor)
DEFAULT_BACKEND_URL = "http://127.0.0.1:8002"
DEFAULT_TIMEOUT_S = 55.0
DEFAULT_MAX_PER_MINUTE = 10
DEFAULT_MAX_CONCURRENT = 1
BACKEND_URL_RE = re.compile(r"^http://127\.0\.0\.1:([0-9]{4,5})$")
TOKEN_VAR = "AI_MCP_INTERNAL_TOKEN"
IDENTITY_KEY_VAR = "AI_MCP_IDENTITY_KEY"


HTTP_HOST = "127.0.0.1"  # el transporte HTTP solo escucha en local; la publicación será por túnel (MCP-08)
DEFAULT_HTTP_PORT = 8100
RESERVED_PORTS = frozenset({8002, 8011})  # FastAPI de Modelo R y XiYanSQL
ORIGIN_RE = re.compile(r"^https?://[A-Za-z0-9.-]+(:[0-9]{2,5})?$")


class McpConfigError(Exception):
    """Configuración ausente o insegura. El mensaje nunca incluye valores; ``variable`` nombra la que falla."""

    def __init__(self, message: str, variable: str) -> None:
        super().__init__(message)
        self.variable = variable


@dataclass(frozen=True)
class McpSettings:
    backend_url: str
    user_id: int | None  # solo stdio (operador); en HTTP el usuario sale de la identidad OAuth de cada solicitud
    modules: tuple[str, ...]
    timeout_s: float
    token: str = field(repr=False)
    identity_key: bytes = field(repr=False)
    max_per_minute: int = DEFAULT_MAX_PER_MINUTE
    max_concurrent: int = DEFAULT_MAX_CONCURRENT

    def __repr__(self) -> str:
        return (
            f"McpSettings(backend_url={self.backend_url!r}, user_id={self.user_id}, modules={self.modules!r}, "
            f"timeout_s={self.timeout_s}, max_per_minute={self.max_per_minute}, "
            f"max_concurrent={self.max_concurrent}, token='***', identity_key='***')"
        )


def dotenv_value(path: Path, name: str) -> str | None:
    """Último valor de ``name`` en un archivo ``.env``; ignora el resto de variables."""
    value = None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        line = line.strip().removeprefix("export ")
        if "=" in line and line.split("=", 1)[0].strip() == name:
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
    return value or None


def known_modules(path: Path = MODULES_FILE) -> tuple[str, ...]:
    return tuple(sorted(json.loads(path.read_text(encoding="utf-8"))["modulos"]))


@dataclass(frozen=True)
class HttpSettings:
    """Transporte Streamable HTTP (``--transport http``). ``host`` siempre es loopback (no configurable).

    Con ``public_host`` (perfil público, :func:`load_public_profile`) el servidor sigue escuchando en
    ``127.0.0.1`` detrás del túnel, pero ``/mcp`` y los metadatos solo aceptan ese ``Host`` exacto.
    """

    port: int = DEFAULT_HTTP_PORT
    allowed_origins: tuple[str, ...] = ()
    host: str = HTTP_HOST
    public_host: str | None = None
    public_max_per_minute: int = 0
    public_max_inflight: int = 0

    @property
    def loopback_hosts(self) -> tuple[str, ...]:
        return (f"{HTTP_HOST}:{self.port}", f"localhost:{self.port}")

    @property
    def allowed_hosts(self) -> tuple[str, ...]:
        return (self.public_host,) if self.public_host else self.loopback_hosts


def load_http_settings(env: Mapping[str, str]) -> HttpSettings:
    """``MCP_HTTP_PORT`` (por defecto 8100) y ``MCP_ALLOWED_ORIGINS`` (lista exacta, opcional, sin comodines).

    Sin ``Origin`` la solicitud se admite (clientes no navegador); un ``Origin`` fuera de la lista recibe 403.
    """
    port = _int_setting(env, "MCP_HTTP_PORT", DEFAULT_HTTP_PORT, 1024, 65535)
    if port in RESERVED_PORTS:
        raise McpConfigError("MCP_HTTP_PORT no puede coincidir con FastAPI (8002) ni XiYanSQL (8011).", "MCP_HTTP_PORT")
    origins = tuple(o.strip() for o in env.get("MCP_ALLOWED_ORIGINS", "").split(",") if o.strip())
    if not all(ORIGIN_RE.match(origin) for origin in origins):
        raise McpConfigError("MCP_ALLOWED_ORIGINS admite solo orígenes exactos http(s)://host[:puerto].",
                             "MCP_ALLOWED_ORIGINS")
    return HttpSettings(port=port, allowed_origins=origins)


def _int_setting(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit() or not low <= int(raw) <= high:
        raise McpConfigError(f"{name} debe ser un entero entre {low} y {high}.", name)
    return int(raw)


def load_mcp_settings(
    env: Mapping[str, str],
    *,
    service_dotenv: Path = SERVICE_ROOT / ".env",
    operator_dotenv: Path = SERVICE_ROOT / ".env.mcp",
    modules_file: Path = MODULES_FILE,
    require_dev_user: bool = True,
) -> McpSettings:
    """``require_dev_user=False`` (transporte HTTP): ``MCP_DEV_USER_ID`` no se lee y ``user_id`` queda en ``None``."""
    backend_url = env.get("MCP_BACKEND_URL", "").strip() or DEFAULT_BACKEND_URL
    match = BACKEND_URL_RE.match(backend_url)
    if not match or not 1024 <= int(match.group(1)) <= 65535:
        raise McpConfigError("MCP_BACKEND_URL debe ser http://127.0.0.1:<puerto>.", "MCP_BACKEND_URL")

    user_id = None
    if require_dev_user:
        raw_user = env.get("MCP_DEV_USER_ID", "").strip() or dotenv_value(operator_dotenv, "MCP_DEV_USER_ID") or ""
        if not raw_user.isdigit() or int(raw_user) <= 0:
            raise McpConfigError(
                "Falta MCP_DEV_USER_ID o no es un entero positivo (entorno o ai-service/.env.mcp).", "MCP_DEV_USER_ID"
            )
        user_id = int(raw_user)

    available = known_modules(modules_file)
    raw_modules = env.get("MCP_DEV_MODULES", "").strip()
    modules = tuple(sorted({m.strip() for m in raw_modules.split(",") if m.strip()})) if raw_modules else available
    if not modules or not set(modules) <= set(available):
        raise McpConfigError("MCP_DEV_MODULES solo admite módulos de erp_modules_v1.json.", "MCP_DEV_MODULES")

    raw_timeout = env.get("MCP_TIMEOUT_S", "").strip()
    try:
        timeout_s = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT_S
    except ValueError:
        raise McpConfigError("MCP_TIMEOUT_S debe ser un número entre 1 y 60.", "MCP_TIMEOUT_S") from None
    if not 1 <= timeout_s <= 60:
        raise McpConfigError("MCP_TIMEOUT_S debe ser un número entre 1 y 60.", "MCP_TIMEOUT_S")

    max_per_minute = _int_setting(env, "MCP_MAX_PER_MINUTE", DEFAULT_MAX_PER_MINUTE, 1, 60)
    max_concurrent = _int_setting(env, "MCP_MAX_CONCURRENT", DEFAULT_MAX_CONCURRENT, 1, 4)

    token = env.get(TOKEN_VAR, "").strip() or dotenv_value(service_dotenv, TOKEN_VAR) or ""
    if len(token) < 64:
        raise McpConfigError(f"Falta {TOKEN_VAR} (entorno o ai-service/.env).", TOKEN_VAR)
    key_hex = env.get(IDENTITY_KEY_VAR, "").strip() or dotenv_value(service_dotenv, IDENTITY_KEY_VAR) or ""
    try:
        identity_key = bytes.fromhex(key_hex)
    except ValueError:
        raise McpConfigError(f"{IDENTITY_KEY_VAR} debe estar en hexadecimal.", IDENTITY_KEY_VAR) from None
    if len(identity_key) < 32:
        raise McpConfigError(f"Falta {IDENTITY_KEY_VAR} (entorno o ai-service/.env).", IDENTITY_KEY_VAR)

    return McpSettings(
        backend_url=backend_url,
        user_id=user_id,
        modules=modules,
        timeout_s=timeout_s,
        token=token,
        identity_key=identity_key,
        max_per_minute=max_per_minute,
        max_concurrent=max_concurrent,
    )


# --------------------------------------------------------------------------- OAuth (solo transporte HTTP)

OAUTH_ISSUER_VAR = "MCP_OAUTH_ISSUER"
OAUTH_RESOURCE_VAR = "MCP_OAUTH_RESOURCE"
IDENTITY_MAP_VAR = "MCP_IDENTITY_MAP"
IDENTITY_DSN_VAR = "MCP_IDENTITY_DSN"
IDENTITY_SOURCE_VAR = "MCP_IDENTITY_SOURCE"
SOURCE_VIEW = "vista"  # rol mcp_identity_ro + vista mcp_identity_v (diseño definitivo)
SOURCE_MODEL_R_TEMP = "modelo_r_temporal"  # DATABASE_URL_READONLY de Modelo R: SOLO pruebas locales (MCP-07)
READONLY_DSN_VAR = "DATABASE_URL_READONLY"
LOOPBACK_HOSTS = frozenset({"127.0.0.1"})
ISSUER_RE = re.compile(r"^https://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
PUBLIC_RESOURCE_RE = re.compile(r"^https://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+/mcp$")
SUB_RE = re.compile(r"^[A-Za-z0-9_-]{3,128}$")
MAX_MAPPED_USERS = 5


@dataclass(frozen=True)
class OAuthSettings:
    """OAuth del transporte HTTP: emisor, **única** audiencia aceptada y mapa ``(iss, sub) → erp_user_id``.

    El mapa lo fija el operador; el email nunca concede acceso. Cambiarlo exige reiniciar el servidor.
    """

    issuer: str
    resource: str
    identity_map: Mapping[tuple[str, str], int]
    identity_dsn: str = field(repr=False)
    identity_source: str = SOURCE_VIEW

    @property
    def is_local(self) -> bool:
        return self.resource.startswith("http://localhost:")

    def __repr__(self) -> str:
        return (f"OAuthSettings(issuer={self.issuer!r}, resource={self.resource!r}, "
                f"usuarios_mapeados={len(self.identity_map)}, identity_source={self.identity_source!r}, "
                f"identity_dsn='***')")


def load_oauth_settings(
    env: Mapping[str, str],
    http: HttpSettings,
    *,
    operator_dotenv: Path = SERVICE_ROOT / ".env.mcp",
    service_dotenv: Path = SERVICE_ROOT / ".env",
) -> OAuthSettings | None:
    """``None`` si no hay ninguna variable OAuth (datos desactivados en HTTP); si falta alguna, error.

    Emisor, recurso, mapa y ``MCP_IDENTITY_SOURCE``: entorno o ``ai-service/.env.mcp``. Audiencia:
    ``http://localhost:<puerto HTTP>/mcp`` (perfil local) o ``https://<host>/mcp`` (perfil público); una sola.

    Fuente de identidad:

    - ``vista`` (por defecto): ``MCP_IDENTITY_DSN`` (rol ``mcp_identity_ro``), del entorno o de ``ai-service/.env``.
    - ``modelo_r_temporal``: ``DATABASE_URL_READONLY`` de Modelo R, leída **solo** de ``ai-service/.env``.
      Únicamente con la audiencia local y escucha en loopback; con un perfil público, el servidor no arranca.
      No puede convivir con ``MCP_IDENTITY_DSN``. Prohibida en MCP-08 (túnel / exposición pública).
    """
    def read(name: str, path: Path) -> str:
        return env.get(name, "").strip() or dotenv_value(path, name) or ""

    source = read(IDENTITY_SOURCE_VAR, operator_dotenv) or SOURCE_VIEW
    raw = {
        OAUTH_ISSUER_VAR: read(OAUTH_ISSUER_VAR, operator_dotenv),
        OAUTH_RESOURCE_VAR: read(OAUTH_RESOURCE_VAR, operator_dotenv),
        IDENTITY_MAP_VAR: read(IDENTITY_MAP_VAR, operator_dotenv),
        IDENTITY_DSN_VAR: read(IDENTITY_DSN_VAR, service_dotenv),
    }
    if not any(raw.values()) and source == SOURCE_VIEW:
        return None
    if source not in (SOURCE_VIEW, SOURCE_MODEL_R_TEMP):
        raise McpConfigError(f"{IDENTITY_SOURCE_VAR} debe ser '{SOURCE_VIEW}' o '{SOURCE_MODEL_R_TEMP}'.",
                             IDENTITY_SOURCE_VAR)
    if source == SOURCE_MODEL_R_TEMP:
        if raw[IDENTITY_DSN_VAR]:
            raise McpConfigError(f"{SOURCE_MODEL_R_TEMP} no admite {IDENTITY_DSN_VAR}: elige una sola fuente.",
                                 IDENTITY_SOURCE_VAR)
        if http.host not in LOOPBACK_HOSTS:
            raise McpConfigError(f"{SOURCE_MODEL_R_TEMP} solo se admite escuchando en loopback.", IDENTITY_SOURCE_VAR)
        if raw[OAUTH_RESOURCE_VAR] and raw[OAUTH_RESOURCE_VAR] != f"http://localhost:{http.port}/mcp":
            raise McpConfigError(f"{SOURCE_MODEL_R_TEMP} solo se admite con la audiencia local "
                                 f"http://localhost:{http.port}/mcp (nunca pública).", IDENTITY_SOURCE_VAR)
        readonly = dotenv_value(service_dotenv, READONLY_DSN_VAR) or ""  # solo del archivo, nunca del cliente
        if not readonly:
            raise McpConfigError(f"{SOURCE_MODEL_R_TEMP} requiere {READONLY_DSN_VAR} en ai-service/.env.",
                                 READONLY_DSN_VAR)
        raw[IDENTITY_DSN_VAR] = readonly
    for name, value in raw.items():
        if not value:
            raise McpConfigError(f"OAuth incompleto: falta {name}.", name)

    issuer = raw[OAUTH_ISSUER_VAR]
    if not ISSUER_RE.match(issuer):
        raise McpConfigError(f"{OAUTH_ISSUER_VAR} debe ser https://<host>, sin ruta ni barra final.", OAUTH_ISSUER_VAR)
    resource = raw[OAUTH_RESOURCE_VAR]
    if resource != f"http://localhost:{http.port}/mcp" and not PUBLIC_RESOURCE_RE.match(resource):
        raise McpConfigError(
            f"{OAUTH_RESOURCE_VAR} debe ser http://localhost:{http.port}/mcp (local) o https://<host>/mcp (público).",
            OAUTH_RESOURCE_VAR,
        )

    identity_map: dict[tuple[str, str], int] = {}
    for entry in raw[IDENTITY_MAP_VAR].split(","):
        sub, sep, user = entry.strip().partition("=")
        if not sep or not SUB_RE.match(sub) or not user.isdigit() or int(user) <= 0 or (issuer, sub) in identity_map:
            raise McpConfigError(f"{IDENTITY_MAP_VAR} debe ser una lista sub=id_usuario_erp sin repeticiones.",
                                 IDENTITY_MAP_VAR)
        identity_map[(issuer, sub)] = int(user)
    if len(identity_map) > MAX_MAPPED_USERS:
        raise McpConfigError(f"{IDENTITY_MAP_VAR} admite como máximo {MAX_MAPPED_USERS} usuarios piloto.",
                             IDENTITY_MAP_VAR)

    dsn = raw[IDENTITY_DSN_VAR]
    dsn_var = READONLY_DSN_VAR if source == SOURCE_MODEL_R_TEMP else IDENTITY_DSN_VAR
    if not dsn.startswith(("postgresql://", "postgres://")) or "sslmode=disable" in dsn:
        raise McpConfigError(f"{dsn_var} debe ser una conexión PostgreSQL con TLS.", dsn_var)
    return OAuthSettings(issuer=issuer, resource=resource, identity_map=identity_map, identity_dsn=dsn,
                         identity_source=source)


# --------------------------------------------------------------------------- perfil público (MCP-08)

PUBLIC_ENABLED_VAR = "MCP_PUBLIC_ENABLED"
PUBLIC_MAX_PER_MINUTE_VAR = "MCP_PUBLIC_MAX_PER_MINUTE"
PUBLIC_MAX_INFLIGHT_VAR = "MCP_PUBLIC_MAX_INFLIGHT"
ALLOWED_USERS_VAR = "AI_MCP_ALLOWED_USER_IDS"
IDENTITY_ROLE = "mcp_identity_ro"
DEFAULT_PUBLIC_MAX_PER_MINUTE = 60
DEFAULT_PUBLIC_MAX_INFLIGHT = 4


def load_public_profile(
    env: Mapping[str, str],
    http: HttpSettings,
    oauth: OAuthSettings | None,
    *,
    operator_dotenv: Path = SERVICE_ROOT / ".env.mcp",
    service_dotenv: Path = SERVICE_ROOT / ".env",
) -> HttpSettings:
    """Perfil público: ``MCP_PUBLIC_ENABLED`` (``0`` por defecto | ``1``), del entorno o de ``.env.mcp``.

    - ``0``: perfil local sin cambios. Una audiencia ``https://`` impide arrancar.
    - ``1``: exige OAuth con audiencia ``https://<host>/mcp`` única y exacta (sin comodines), fuente ``vista``
      con el rol ``mcp_identity_ro`` por TLS verificado (``verify-full`` + ``channel_binding=require``, endpoint
      directo), todos los usuarios del mapa en ``AI_MCP_ALLOWED_USER_IDS`` y orígenes solo ``https://``.
      Devuelve ``HttpSettings`` con ``public_host`` (``Host`` exacto) y los límites globales previos a OAuth
      (``MCP_PUBLIC_MAX_PER_MINUTE``, 10–600, por defecto 60; ``MCP_PUBLIC_MAX_INFLIGHT``, 1–16, por defecto 4).
    """
    raw = env.get(PUBLIC_ENABLED_VAR, "").strip() or dotenv_value(operator_dotenv, PUBLIC_ENABLED_VAR) or "0"
    if raw not in ("0", "1"):
        raise McpConfigError(f"{PUBLIC_ENABLED_VAR} debe ser 0 o 1.", PUBLIC_ENABLED_VAR)
    public_audience = oauth is not None and not oauth.is_local
    if raw == "0":
        if public_audience:
            raise McpConfigError(f"Audiencia pública con el perfil público deshabilitado ({PUBLIC_ENABLED_VAR}=0).",
                                 OAUTH_RESOURCE_VAR)
        return http
    if oauth is None or not public_audience:
        raise McpConfigError(f"{PUBLIC_ENABLED_VAR}=1 exige OAuth con audiencia https://<host>/mcp.", PUBLIC_ENABLED_VAR)
    if oauth.identity_source != SOURCE_VIEW:  # load_oauth_settings ya lo impide; segunda barrera explícita
        raise McpConfigError(f"El perfil público solo admite {IDENTITY_SOURCE_VAR}={SOURCE_VIEW}.", IDENTITY_SOURCE_VAR)
    _check_public_identity_dsn(oauth.identity_dsn)

    allowed = {u for u in (dotenv_value(service_dotenv, ALLOWED_USERS_VAR) or "").replace(" ", "").split(",") if u}
    if any(str(uid) not in allowed for uid in oauth.identity_map.values()):
        raise McpConfigError(f"En el perfil público, todo usuario de {IDENTITY_MAP_VAR} debe estar en "
                             f"{ALLOWED_USERS_VAR} (ai-service/.env).", IDENTITY_MAP_VAR)
    if any(not origin.startswith("https://") for origin in http.allowed_origins):
        raise McpConfigError("En el perfil público, MCP_ALLOWED_ORIGINS solo admite orígenes https://.",
                             "MCP_ALLOWED_ORIGINS")
    host = oauth.resource.removeprefix("https://").removesuffix("/mcp")  # PUBLIC_RESOURCE_RE: sin puerto ni comodín
    return replace(
        http,
        public_host=host,
        public_max_per_minute=_int_setting(env, PUBLIC_MAX_PER_MINUTE_VAR, DEFAULT_PUBLIC_MAX_PER_MINUTE, 10, 600),
        public_max_inflight=_int_setting(env, PUBLIC_MAX_INFLIGHT_VAR, DEFAULT_PUBLIC_MAX_INFLIGHT, 1, 16),
    )


def _check_public_identity_dsn(dsn: str) -> None:
    """La conexión de identidad del perfil público: solo el rol mínimo, endpoint directo y TLS verificado."""
    from psycopg.conninfo import conninfo_to_dict  # psycopg solo está en .venv-mcp; stdio no lo necesita

    try:
        params = conninfo_to_dict(dsn)
    except Exception:  # noqa: BLE001 - el mensaje del analizador podría contener la conexión
        raise McpConfigError(f"{IDENTITY_DSN_VAR} no es una conexión válida.", IDENTITY_DSN_VAR) from None
    if (params.get("user") != IDENTITY_ROLE or params.get("sslmode") != "verify-full"
            or params.get("channel_binding") != "require" or "-pooler." in str(params.get("host", ""))):
        raise McpConfigError(f"En el perfil público, {IDENTITY_DSN_VAR} debe usar {IDENTITY_ROLE} por el endpoint "
                             "directo con sslmode=verify-full y channel_binding=require.", IDENTITY_DSN_VAR)
