"""Configuración del servicio HTTP de **desarrollo** con fallo seguro (T026).

Variables (solo se leen estas; nunca ``DATABASE_URL`` ni ``DATABASE_URL_READONLY``):

- ``AI_SERVICE_ENV``: debe ser exactamente ``development``. Cualquier otro valor se rechaza, porque
  el servicio solo dispone de componentes simulados.
- ``AI_SERVICE_HOST``: por defecto ``127.0.0.1``; **solo** se admite ``127.0.0.1``.
- ``AI_SERVICE_PORT``: por defecto ``8001``; entre 1024 y 65535.
- ``AI_SERVICE_INTERNAL_TOKEN``: credencial **provisional** entre el proxy del ERP y el servicio
  (P-9 pendiente). Hexadecimal de al menos 64 caracteres (32 bytes), generado con
  ``python -c "import secrets; print(secrets.token_hex(32))"``. Nunca se versiona.
- ``AI_ASSISTANT_AUDIT_HMAC_KEY``: clave de auditoría (B2); debe ser **distinta** del token.

Generador de SQL (Modelo 2, Fase 1):

- ``AI_SQL_GENERATOR``: ``simulado`` (por defecto) o ``xiyansql``. Selección explícita: si el
  servicio XiYanSQL no está disponible, la consulta responde ``503``; nunca se vuelve al simulado.
- Solo con ``xiyansql`` (obligatorias, salvo las que tienen valor por defecto):
  ``AI_SQLGEN_URL`` (exactamente ``http://127.0.0.1:<puerto>``, distinto del puerto de esta API),
  ``AI_SQLGEN_TOKEN`` (hexadecimal de al menos 32 bytes, independiente de las otras credenciales),
  ``AI_SQLGEN_TIMEOUT_S`` (1–300, por defecto 60) y ``AI_SQLGEN_ADAPTER`` (uno de los adaptadores
  conocidos; por defecto ``xiyansql_v17_json_v10_balanced_full``). Las rutas del adaptador y de la
  caché de Hugging Face solo las conoce el servicio de WSL, en tiempo de ejecución.

Executor de SQL:

- ``AI_SQL_EXECUTOR``: ``ficticio`` (por defecto) o ``postgres_readonly``. Activación **explícita**:
  ``DATABASE_URL_READONLY`` solo se lee con ``postgres_readonly`` (nunca se activa por encontrarla),
  y ese modo exige ``AI_SQL_GENERATOR=xiyansql``. La credencial debe ser de solo lectura.

Modelo 1 (interpretación y explicación):

- ``AI_LLM_PROVIDER``: ``simulado`` (por defecto) u ``openai``. Solo con ``openai``:
  ``OPENAI_API_KEY`` (del entorno o, si falta, del archivo ``ai-service/.env`` que indique el
  arranque; de ese archivo solo se leen ``OPENAI_API_KEY`` y ``OPENAI_MODEL``), ``OPENAI_MODEL``
  (por defecto ``gpt-6-luna``), ``AI_LLM_PRICE_INPUT_PER_1K_USD`` y
  ``AI_LLM_PRICE_OUTPUT_PER_1K_USD`` (obligatorios: el precio real no está confirmado, P-22),
  ``AI_LLM_MONTHLY_LIMIT_USD`` (por defecto 1.00, máximo 5.00), ``AI_LLM_MAX_COST_PER_REQUEST_USD``
  (por defecto 0.02: el peor caso de una consulta no puede superarlo), ``AI_LLM_TIMEOUT_S`` (1–60,
  por defecto 20) y ``AI_LLM_REASONING_EFFORT`` (opcional).

Modo evaluación académica (``AI_SERVICE_EVAL_MODE=1``; el ERP en Vercel llega por un túnel HTTPS
temporal a este servicio, que sigue escuchando solo en ``127.0.0.1``):

- Exige los modelos reales y el RAG remoto: ``AI_SQL_GENERATOR=xiyansql``, ``AI_LLM_PROVIDER=openai``
  y ``AI_RAG_MODE=milvus``, y ``AI_ASSISTANT_IDENTITY_KEY`` (P-9) en cada solicitud.
- Por defecto, datos FICTICIOS: exige ``AI_SQL_EXECUTOR=ficticio`` (explícito) y no admite
  ``DATABASE_URL_READONLY`` en el entorno del proceso.
- Datos REALES solo con autorización explícita ``AI_SERVICE_EVAL_REAL_DATA=1`` (cerrada por defecto):
  exige ``AI_SQL_EXECUTOR=postgres_readonly`` (explícito; ``DATABASE_URL_READONLY`` del entorno o de
  ``ai-service/.env``, nunca ``DATABASE_URL``, y distinta de ``DATABASE_URL`` si esta estuviera en el
  entorno) y ``AI_SERVICE_EVAL_ALLOWED_USER_IDS`` (ids del ERP de las cuentas evaluadoras, separados
  por comas; solo esas identidades firmadas pueden consultar).
- ``AI_SERVICE_EVAL_ALLOWED_USER_IDS`` también puede restringir el modo ficticio.
- Peor caso de espera: ``AI_SQLGEN_TIMEOUT_S`` + 2 × ``AI_LLM_TIMEOUT_S`` (+ 5 s del Executor real)
  ≤ 50 s, por debajo del tiempo de espera del proxy de Next.js en Vercel (55 s).

Optimizaciones de rendimiento (reversibles; desactivadas por defecto = comportamiento previo):

- ``AI_PERF_OPT=1``: recuperación RAG en paralelo con la interpretación, conexiones de solo lectura
  reutilizadas (pool), *keep-alive* HTTP de 120 s y calentamiento al arrancar.
- ``AI_PERF_CACHE=1``: cachés deterministas en memoria (interpretación, salida de XiYanSQL y
  explicación); nunca filas ni cifras. El validador, los permisos y el Executor se aplican siempre.
- ``AI_LLM_EXPLAIN_REASONING_EFFORT``: esfuerzo de razonamiento solo para ``explicar`` (por defecto, el
  mismo que ``AI_LLM_REASONING_EFFORT``).
- ``AI_PERF_CONSOLE=1``: bloque ``[PERF]``/``[OPT]`` por consulta en la terminal (tiempos, códigos e id de
  traza; nunca la pregunta ni el SQL). Independiente de ``AI_PERF_OPT`` para medir también la línea base.

Canal MCP (opcional; sin sus tres variables queda desactivado y el servicio se comporta como antes):

- ``AI_MCP_INTERNAL_TOKEN`` y ``AI_MCP_IDENTITY_KEY``: credenciales **propias** del servidor MCP
  (hexadecimal, al menos 32 bytes), distintas entre sí y de todas las demás. El token identifica el canal
  ``mcp``; la clave solo verifica aserciones P-9 con ``iss=polleria-mcp``. Nunca se cruzan con las del proxy.
- ``AI_MCP_ALLOWED_USER_IDS``: ids del ERP que el canal MCP puede representar (lista como la de evaluación).
- Las tres van juntas, exigen ``AI_ASSISTANT_IDENTITY_KEY`` (P-9 activo) y pueden leerse de ``ai-service/.env``.

Ningún mensaje de error ni ``repr`` incluye valores de estas variables.

El token interno **no es autenticación real del ERP**: identifica al proxy, no a los usuarios. Los
roles y usuarios que viajan en CT-B siguen siendo simulados hasta resolver DE-1, DE-2 y P-9.
"""

from __future__ import annotations

import hmac
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from ai_service.audit.masking import HMAC_KEY_ENV_VAR, AuditConfigError, load_hmac_key
from ai_service.sqlgen.profile import DEFAULT_ADAPTER, DEFAULT_MAX_NEW_TOKENS, EVAL_ONLY_ADAPTERS, KNOWN_ADAPTERS

ENV_VAR = "AI_SERVICE_ENV"
HOST_VAR = "AI_SERVICE_HOST"
PORT_VAR = "AI_SERVICE_PORT"
TOKEN_VAR = "AI_SERVICE_INTERNAL_TOKEN"
SQL_GENERATOR_VAR = "AI_SQL_GENERATOR"
SQLGEN_URL_VAR = "AI_SQLGEN_URL"
SQLGEN_TOKEN_VAR = "AI_SQLGEN_TOKEN"
SQLGEN_TIMEOUT_VAR = "AI_SQLGEN_TIMEOUT_S"
SQLGEN_ADAPTER_VAR = "AI_SQLGEN_ADAPTER"
SQL_EXECUTOR_VAR = "AI_SQL_EXECUTOR"
READONLY_DSN_VAR = "DATABASE_URL_READONLY"
LLM_PROVIDER_VAR = "AI_LLM_PROVIDER"
OPENAI_KEY_VAR = "OPENAI_API_KEY"
OPENAI_MODEL_VAR = "OPENAI_MODEL"
LLM_PRICE_IN_VAR = "AI_LLM_PRICE_INPUT_PER_1K_USD"
LLM_PRICE_OUT_VAR = "AI_LLM_PRICE_OUTPUT_PER_1K_USD"
LLM_MONTHLY_VAR = "AI_LLM_MONTHLY_LIMIT_USD"
LLM_MAX_REQUEST_COST_VAR = "AI_LLM_MAX_COST_PER_REQUEST_USD"
LLM_TIMEOUT_VAR = "AI_LLM_TIMEOUT_S"
LLM_REASONING_VAR = "AI_LLM_REASONING_EFFORT"
IDENTITY_KEY_VAR = "AI_ASSISTANT_IDENTITY_KEY"
RAG_MODE_VAR = "AI_RAG_MODE"
ZILLIZ_URI_VAR = "ZILLIZ_CLOUD_URI"
ZILLIZ_TOKEN_VAR = "ZILLIZ_CLOUD_TOKEN"
RAG_COLLECTION_VAR = "AI_RAG_MILVUS_COLLECTION"
RAG_APPROVED_CORPUS_VAR = "AI_RAG_REMOTE_CORPUS_SHA256"
RAG_MODEL_EVIDENCE_VAR = "AI_RAG_MODEL_EVIDENCE"
EVAL_MODE_VAR = "AI_SERVICE_EVAL_MODE"
EVAL_REAL_DATA_VAR = "AI_SERVICE_EVAL_REAL_DATA"
EVAL_USERS_VAR = "AI_SERVICE_EVAL_ALLOWED_USER_IDS"
DIAGNOSTICS_VAR = "AI_SERVICE_DIAGNOSTICS"
LLM_EXPLAIN_REASONING_VAR = "AI_LLM_EXPLAIN_REASONING_EFFORT"
PERF_OPT_VAR = "AI_PERF_OPT"
# Mejora 2026-11 (reversibles, desactivadas por defecto): catalogo de metricas y bitacora local de trazas.
METRICS_CATALOG_VAR = "AI_METRICS_CATALOG"
TRACE_FILE_VAR = "AI_TRACE_FILE"
SEMANTIC_REPAIR_VAR = "AI_SEMANTIC_REPAIR"
EXPLAIN_CONTEXT_VAR = "AI_EXPLAIN_CONTEXT"
PERIOD_YEAR_VAR = "AI_PERIOD_YEAR"
# Optimización RAG v2 (reversible, desactivada por defecto): contexto de conocimiento para el prompt de la ruta
# libre de XiYanSQL (``v1`` = comportamiento anterior) y cuántos documentos candidatos se recuperan.
RAG_CORPUS_VAR = "AI_RAG_CORPUS"
# Optimización integral sin entrenamiento (reversible, vacía por defecto): lista separada por comas de
# ``cuentas`` (referencias PCGE ampliadas) y ``proyeccion`` (forma pedida en la ruta de familia).
INTEGRAL_VAR = "AI_INTEGRAL"
INTEGRAL_OPTIONS = frozenset({"cuentas", "proyeccion"})
# Consultas compuestas (reversible, desactivada por defecto): plan tipado de pasos y operaciones.
COMPOSITE_VAR = "AI_COMPOSITE"  # 1 = implementación v1; 2 = v2 (identidad contable, filtros, agrupadas, presupuesto global)
# Intervalos continuos de período ("de agosto a noviembre", "trimestre anterior"…), reversible y desactivado por defecto.
PERIOD_RANGES_VAR = "AI_PERIOD_RANGES"
# Robustez semántica (reversible, vacía por defecto): claves de entidad, estados del ERP, entidades sin movimientos
# y forma de la ruta de métricas.
ROBUST_VAR = "AI_ROBUST"
# 2026-11-30: pedidos (ventas realizadas / pedidos registrados / pendientes), inventario (salidas de inventario frente a
# platos vendidos), jerarquia (cuentas con sus divisionarias, como el Libro Mayor), periodos (fechas del SQL dentro del
# período) y pronosticos (sin predicciones sin metodología verificable).
ROBUST_OPTIONS = frozenset({"claves", "estados", "sin_movimientos", "metricas", "empates",
                            "pedidos", "inventario", "jerarquia", "periodos", "pronosticos"})
RAG_SQL_K_VAR = "AI_RAG_SQL_K"
RAG_CORPORA = frozenset({"v1", "v2", "v2_naive", "v2_prio", "v21"})  # v2_naive / v2_prio: variantes solo para la ablación
# Conocimiento RAG (corpus v2.1) para el intérprete OpenAI, en la misma llamada (vacío = desactivado).
RAG_INTERPRETER_VAR = "AI_RAG_INTERPRETER"
RAG_INTERPRETER_MODES = frozenset({"", "v21", "v21_familias", "v21_selectivo"})
# Solo evaluación: interpretaciones y explicaciones grabadas para aislar componentes posteriores al intérprete.
EVAL_LLM_REPLAY_VAR = "AI_EVAL_LLM_REPLAY"
# Solo evaluación, con AI_EVAL_LLM_REPLAY: archivo aparte para grabaciones nuevas y cachés en reproducción estricta.
EVAL_LLM_REPLAY_WRITE_VAR = "AI_EVAL_LLM_REPLAY_WRITE"
EVAL_LLM_REPLAY_STRICT_VAR = "AI_EVAL_LLM_REPLAY_STRICT"
PERF_CACHE_VAR = "AI_PERF_CACHE"
PERF_CONSOLE_VAR = "AI_PERF_CONSOLE"
MCP_TOKEN_VAR = "AI_MCP_INTERNAL_TOKEN"
MCP_IDENTITY_KEY_VAR = "AI_MCP_IDENTITY_KEY"
MCP_USERS_VAR = "AI_MCP_ALLOWED_USER_IDS"
EVAL_MAX_WAIT_S = 50
EVAL_DB_TIMEOUT_S = 5  # statement_timeout del PostgresReadOnlyExecutor
_EVAL_USERS_RE = re.compile(r"^[1-9][0-9]{0,9}(,[1-9][0-9]{0,9}){0,9}$")
# Únicas claves que pueden leerse de ai-service/.env (ignorado por Git); el entorno tiene prioridad.
# Nunca se lee DATABASE_URL (conexión principal del ERP).
DOTENV_KEYS = frozenset(
    {
        OPENAI_KEY_VAR, OPENAI_MODEL_VAR, READONLY_DSN_VAR, IDENTITY_KEY_VAR, ZILLIZ_URI_VAR, ZILLIZ_TOKEN_VAR,
        RAG_MODE_VAR, RAG_COLLECTION_VAR, RAG_APPROVED_CORPUS_VAR, RAG_MODEL_EVIDENCE_VAR,
        MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR, MCP_USERS_VAR,  # canal MCP (opcional)
    }
)
RAG_MODES = frozenset({"lexico", "semantico", "milvus"})
# Evidencia para el Modelo 2 (T033): ``relaciones`` (solo relaciones del esquema, comportamiento previo)
# o ``ampliada`` (además reglas y métricas con ``evidencia_modelo`` aprobada).
RAG_MODEL_EVIDENCE_MODES = frozenset({"relaciones", "ampliada"})
_ZILLIZ_URI_RE = re.compile(r"^https://[A-Za-z0-9.-]+(:\d{2,5})?$")
_COLLECTION_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")


@dataclass(frozen=True)
class RagSettings:
    """Recuperación (RAG). ``milvus`` solo con credenciales y la huella del corpus aprobado."""

    mode: str = "lexico"
    milvus_uri: str | None = field(default=None, repr=False)
    milvus_token: str | None = field(default=None, repr=False)
    collection: str = ""  # sin valor por defecto: con Milvus se exige explícita (erp_ai_rag_v1 está obsoleta)
    approved_corpus_sha256: str | None = None
    model_evidence: str = "relaciones"

    def __repr__(self) -> str:
        return (
            f"RagSettings(mode={self.mode!r}, milvus_uri={'***' if self.milvus_uri else None}, "
            f"milvus_token={'***' if self.milvus_token else None}, collection={self.collection!r}, "
            f"model_evidence={self.model_evidence!r})"
        )

DEVELOPMENT = "development"
ALLOWED_HOST = "127.0.0.1"
DEFAULT_PORT = 8001
MIN_TOKEN_BYTES = 32
MAX_BODY_BYTES = 16 * 1024
SIMULATED_GENERATOR = "simulado"
XIYAN_GENERATOR = "xiyansql"
SQL_GENERATORS = frozenset({SIMULATED_GENERATOR, XIYAN_GENERATOR})
FIXTURE_EXECUTOR = "ficticio"
POSTGRES_EXECUTOR = "postgres_readonly"
SQL_EXECUTORS = frozenset({FIXTURE_EXECUTOR, POSTGRES_EXECUTOR})
_DSN_SCHEMES = ("postgresql://", "postgres://")
SIMULATED_LLM = "simulado"
OPENAI_LLM = "openai"
DEFAULT_OPENAI_MODEL = "gpt-6-luna"
MAX_MONTHLY_LIMIT_USD = Decimal("5.00")
# Límites de tokens del Modelo 1 real por tarea (entrada estimada y salida máxima), y margen para las
# instrucciones y el esquema, que la estimación de entrada del gateway no incluye.
LLM_MAX_INPUT_TOKENS = {"interpretar": 1500, "explicar": 600}
LLM_MAX_OUTPUT_TOKENS = {"interpretar": 1200, "explicar": 600}  # incluye consulta_libre y el razonamiento del modelo
# Incluye el menú de familias de consulta (P1, ~19 líneas) y, con la ruta ampliada, el menú de módulos y las
# reglas del negocio del catálogo (~600 tokens) que se añaden a las instrucciones de interpretar.
LLM_INSTRUCTION_ALLOWANCE_TOKENS = {"interpretar": 3800, "explicar": 600}
_OPENAI_MODEL_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
_OPENAI_KEY_RE = re.compile(r"^sk-[A-Za-z0-9_-]{20,}$")
DEFAULT_SQLGEN_TIMEOUT_S = 60
_SQLGEN_URL_RE = re.compile(r"^http://127\.0\.0\.1:([0-9]{4,5})$")


class ServiceConfigError(Exception):
    """Configuración del servicio inválida o insegura. Nunca incluye valores secretos."""


@dataclass(frozen=True)
class SqlGenSettings:
    """Canal hacia el servicio de inferencia XiYanSQL (solo con ``AI_SQL_GENERATOR=xiyansql``)."""

    url: str
    token: str = field(repr=False)
    timeout_s: float = DEFAULT_SQLGEN_TIMEOUT_S
    adapter: str = DEFAULT_ADAPTER
    max_new_tokens: int = DEFAULT_MAX_NEW_TOKENS

    def __repr__(self) -> str:
        return (
            f"SqlGenSettings(url={self.url!r}, token='***', timeout_s={self.timeout_s}, "
            f"adapter={self.adapter!r}, max_new_tokens={self.max_new_tokens})"
        )


@dataclass(frozen=True)
class LlmSettings:
    """Modelo 1 real (solo con ``AI_LLM_PROVIDER=openai``). Precios en USD por 1000 tokens."""

    api_key: str = field(repr=False)
    model: str
    price_input_per_1k: Decimal
    price_output_per_1k: Decimal
    monthly_limit: Decimal
    max_cost_per_request: Decimal
    timeout_s: int
    reasoning_effort: str | None = None
    explain_reasoning_effort: str | None = None

    def __repr__(self) -> str:
        return (
            f"LlmSettings(api_key='***', model={self.model!r}, monthly_limit={self.monthly_limit}, "
            f"max_cost_per_request={self.max_cost_per_request}, timeout_s={self.timeout_s})"
        )

    def worst_case_request_cost(self) -> Decimal:
        """Coste máximo de una consulta (interpretar + explicar) con los límites de tokens."""
        total = Decimal("0")
        for task in LLM_MAX_INPUT_TOKENS:
            input_tokens = LLM_MAX_INPUT_TOKENS[task] + LLM_INSTRUCTION_ALLOWANCE_TOKENS[task]
            total += (
                Decimal(input_tokens) * self.price_input_per_1k
                + Decimal(LLM_MAX_OUTPUT_TOKENS[task]) * self.price_output_per_1k
            ) / Decimal(1000)
        return total


@dataclass(frozen=True)
class ServiceSettings:
    environment: str
    host: str
    port: int
    internal_token: str = field(repr=False)
    audit_hmac_key: bytes = field(repr=False)
    max_body_bytes: int = MAX_BODY_BYTES
    sql_generator: str = SIMULATED_GENERATOR
    sqlgen: SqlGenSettings | None = None
    sql_executor: str = FIXTURE_EXECUTOR
    readonly_dsn: str | None = field(default=None, repr=False)
    llm_provider: str = SIMULATED_LLM
    llm: LlmSettings | None = None
    identity_key: bytes | None = field(default=None, repr=False)
    rag: RagSettings = field(default_factory=RagSettings)
    eval_mode: bool = False
    eval_real_data: bool = False
    # Ids del ERP autorizados en evaluación (identidad firmada P-9); ``None`` = sin restricción adicional.
    eval_allowed_user_ids: frozenset[int] | None = None
    # Modo diagnóstico: traza técnica en la respuesta, solo para identidades P-9 verificadas que la
    # pidan con la cabecera del proxy (y, en evaluación, solo cuentas evaluadoras).
    diagnostics: bool = False
    # Optimizaciones de rendimiento (``AI_PERF_OPT``) y cachés (``AI_PERF_CACHE``); ambas reversibles.
    perf_opt: bool = False
    perf_cache: bool = False
    perf_console: bool = False
    metrics_catalog: bool = False
    trace_file: str | None = None
    semantic_repair: bool = False
    explain_context: bool = False
    period_year: bool = False
    rag_corpus: str = "v1"
    rag_sql_k: int = 4
    rag_interpreter: str = ""
    eval_llm_replay: str | None = None
    eval_llm_replay_write: str | None = None
    eval_llm_replay_strict: frozenset[str] = frozenset()
    integral: frozenset[str] = frozenset()
    composite: int = 0
    period_ranges: bool = False
    robust: frozenset[str] = frozenset()
    # Canal MCP (opcional; desactivado sin sus tres variables): credenciales propias, nunca las del proxy.
    mcp_token: str | None = field(default=None, repr=False)
    mcp_identity_key: bytes | None = field(default=None, repr=False)
    mcp_allowed_user_ids: frozenset[int] | None = None

    def __repr__(self) -> str:
        return (
            f"ServiceSettings(environment={self.environment!r}, host={self.host!r}, port={self.port}, "
            f"internal_token='***', audit_hmac_key='***', max_body_bytes={self.max_body_bytes}, "
            f"sql_generator={self.sql_generator!r}, sqlgen={self.sqlgen!r}, "
            f"sql_executor={self.sql_executor!r}, readonly_dsn={'***' if self.readonly_dsn else None}, "
            f"llm_provider={self.llm_provider!r}, llm={self.llm!r}, "
            f"identity_key={'***' if self.identity_key else None}, rag={self.rag!r}, eval_mode={self.eval_mode}, "
            f"eval_real_data={self.eval_real_data}, eval_allowed_user_ids={sorted(self.eval_allowed_user_ids or ())}, "
            f"diagnostics={self.diagnostics}, perf_opt={self.perf_opt}, perf_cache={self.perf_cache}, "
            f"perf_console={self.perf_console}, mcp={'activo' if self.mcp_token else 'inactivo'})"
        )

    def token_matches(self, provided: str | None) -> bool:
        """Comparación en tiempo constante del token interno."""
        if not provided:
            return False
        return hmac.compare_digest(provided.encode("utf-8"), self.internal_token.encode("utf-8"))

    def channel_for(self, provided: str | None) -> Literal["proxy", "mcp"] | None:
        """Canal del token recibido (comparaciones en tiempo constante); ``None`` si no coincide con ninguno."""
        if not provided:
            return None
        value = provided.encode("utf-8")
        if hmac.compare_digest(value, self.internal_token.encode("utf-8")):
            return "proxy"
        if self.mcp_token is not None and hmac.compare_digest(value, self.mcp_token.encode("utf-8")):
            return "mcp"
        return None


def _read(env: Mapping[str, str], name: str, default: str = "") -> str:
    value = env.get(name, default)
    return value.strip() if isinstance(value, str) else ""


def read_dotenv_keys(path: Path, keys: frozenset[str] = DOTENV_KEYS) -> dict[str, str]:
    """Lee **solo** ``keys`` de un archivo ``.env`` (``CLAVE=valor``); ignora todo lo demás.

    Nunca devuelve ni registra otras variables y no modifica ``os.environ``.
    """
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.removeprefix("export ").strip()
        if name in keys:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[name] = value
    return values


def load_service_settings(env: Mapping[str, str], *, dotenv_path: Path | None = None) -> ServiceSettings:
    """Valida la configuración leyendo solo las variables del módulo; falla de forma segura.

    ``dotenv_path`` (opcional): de ese archivo solo se toman las claves de :data:`DOTENV_KEYS`, y cada
    una solo cuando la función que la usa está activa; las variables del entorno tienen prioridad.
    """
    from_file = read_dotenv_keys(dotenv_path) if dotenv_path is not None else {}
    environment = _read(env, ENV_VAR)
    if environment != DEVELOPMENT:
        raise ServiceConfigError(
            f"{ENV_VAR} debe ser '{DEVELOPMENT}': el servicio solo dispone de componentes simulados."
        )

    host = _read(env, HOST_VAR, ALLOWED_HOST)
    if host != ALLOWED_HOST:
        raise ServiceConfigError(f"El servicio de desarrollo solo puede escuchar en {ALLOWED_HOST}.")

    port_text = _read(env, PORT_VAR, str(DEFAULT_PORT))
    if not port_text.isdigit() or not 1024 <= int(port_text) <= 65535:
        raise ServiceConfigError(f"{PORT_VAR} debe ser un número de puerto entre 1024 y 65535.")

    token = _read(env, TOKEN_VAR)
    if not token:
        raise ServiceConfigError(f"Falta {TOKEN_VAR}; el servicio no arranca sin credencial interna.")
    try:
        token_bytes = bytes.fromhex(token)
    except ValueError as exc:
        raise ServiceConfigError(f"{TOKEN_VAR} debe ser hexadecimal.") from exc
    if len(token_bytes) < MIN_TOKEN_BYTES:
        raise ServiceConfigError(f"{TOKEN_VAR} debe tener al menos {MIN_TOKEN_BYTES} bytes.")

    try:
        audit_key = load_hmac_key(env)
    except AuditConfigError as exc:
        raise ServiceConfigError(f"Configuración de auditoría inválida ({HMAC_KEY_ENV_VAR}).") from exc
    if hmac.compare_digest(audit_key, token_bytes):
        raise ServiceConfigError(f"{TOKEN_VAR} y {HMAC_KEY_ENV_VAR} deben ser independientes.")

    generator = _read(env, SQL_GENERATOR_VAR, SIMULATED_GENERATOR)
    if generator not in SQL_GENERATORS:
        raise ServiceConfigError(f"{SQL_GENERATOR_VAR} debe ser '{SIMULATED_GENERATOR}' o '{XIYAN_GENERATOR}'.")
    sqlgen = (
        _load_sqlgen_settings(env, service_port=int(port_text), other_secrets=(token_bytes, audit_key))
        if generator == XIYAN_GENERATOR
        else None
    )

    executor = _read(env, SQL_EXECUTOR_VAR, FIXTURE_EXECUTOR)
    if executor not in SQL_EXECUTORS:
        raise ServiceConfigError(f"{SQL_EXECUTOR_VAR} debe ser '{FIXTURE_EXECUTOR}' o '{POSTGRES_EXECUTOR}'.")
    readonly_dsn = None
    if executor == POSTGRES_EXECUTOR:
        if generator != XIYAN_GENERATOR:
            raise ServiceConfigError(f"{SQL_EXECUTOR_VAR}={POSTGRES_EXECUTOR} requiere {SQL_GENERATOR_VAR}={XIYAN_GENERATOR}.")
        # Solo se lee con activación explícita; nunca DATABASE_URL.
        readonly_dsn = _read(env, READONLY_DSN_VAR) or from_file.get(READONLY_DSN_VAR, "").strip()
        if not readonly_dsn.startswith(_DSN_SCHEMES):
            raise ServiceConfigError(f"{READONLY_DSN_VAR} falta o no es una conexión PostgreSQL válida.")

    identity_key = _load_identity_key(
        _read(env, IDENTITY_KEY_VAR) or from_file.get(IDENTITY_KEY_VAR, "").strip(),
        other_secrets=(token_bytes, audit_key, *((bytes.fromhex(sqlgen.token),) if sqlgen else ())),
    )
    if executor == POSTGRES_EXECUTOR and identity_key is None:
        raise ServiceConfigError(f"{SQL_EXECUTOR_VAR}={POSTGRES_EXECUTOR} requiere {IDENTITY_KEY_VAR} (P-9).")

    llm_provider = _read(env, LLM_PROVIDER_VAR, SIMULATED_LLM)
    if llm_provider not in (SIMULATED_LLM, OPENAI_LLM):
        raise ServiceConfigError(f"{LLM_PROVIDER_VAR} debe ser '{SIMULATED_LLM}' u '{OPENAI_LLM}'.")
    llm = _load_llm_settings(env, from_file) if llm_provider == OPENAI_LLM else None
    rag = _load_rag_settings(env, from_file)

    eval_text = _read(env, EVAL_MODE_VAR)
    if eval_text not in ("", "0", "1"):
        raise ServiceConfigError(f"{EVAL_MODE_VAR} debe ser '1' o no definirse.")
    eval_mode = eval_text == "1"
    if sqlgen is not None and sqlgen.adapter in EVAL_ONLY_ADAPTERS and not eval_mode:
        raise ServiceConfigError(f"{SQLGEN_ADAPTER_VAR}: el modelo base sin adaptador solo se admite con {EVAL_MODE_VAR}=1.")
    real_text = _read(env, EVAL_REAL_DATA_VAR)
    if real_text not in ("", "0", "1"):
        raise ServiceConfigError(f"{EVAL_REAL_DATA_VAR} debe ser '1' o no definirse.")
    eval_real_data = real_text == "1"
    users_text = _read(env, EVAL_USERS_VAR).replace(" ", "")
    if users_text and not _EVAL_USERS_RE.match(users_text):
        raise ServiceConfigError(f"{EVAL_USERS_VAR} debe ser una lista de ids enteros separados por comas.")
    eval_users = frozenset(int(v) for v in users_text.split(",")) if users_text else None
    if (eval_real_data or eval_users is not None) and not eval_mode:
        raise ServiceConfigError(f"{EVAL_REAL_DATA_VAR} y {EVAL_USERS_VAR} solo se admiten con {EVAL_MODE_VAR}=1.")
    if eval_mode:
        _check_eval_profile(
            env, generator, executor, llm_provider, rag.mode, identity_key, sqlgen, llm,
            real_data=eval_real_data, allowed_users=eval_users, readonly_dsn=readonly_dsn,
        )

    diagnostics_text = _read(env, DIAGNOSTICS_VAR)
    if diagnostics_text not in ("", "0", "1"):
        raise ServiceConfigError(f"{DIAGNOSTICS_VAR} debe ser '1' o no definirse.")
    diagnostics = diagnostics_text == "1"
    if diagnostics and identity_key is None:
        raise ServiceConfigError(f"{DIAGNOSTICS_VAR}=1 exige {IDENTITY_KEY_VAR} (P-9): solo identidades verificadas.")
    if diagnostics and eval_mode and eval_users is None:
        raise ServiceConfigError(f"{DIAGNOSTICS_VAR}=1 en evaluación exige {EVAL_USERS_VAR} (cuentas evaluadoras).")
    perf_opt, perf_cache, perf_console = (_flag(env, v) for v in (PERF_OPT_VAR, PERF_CACHE_VAR, PERF_CONSOLE_VAR))
    metrics_catalog = _flag(env, METRICS_CATALOG_VAR)
    trace_file = _read(env, TRACE_FILE_VAR) or None
    semantic_repair = _flag(env, SEMANTIC_REPAIR_VAR)
    explain_context = _flag(env, EXPLAIN_CONTEXT_VAR)
    period_year = _flag(env, PERIOD_YEAR_VAR)
    integral = frozenset(p.strip() for p in (_read(env, INTEGRAL_VAR) or "").split(",") if p.strip())
    if not integral <= INTEGRAL_OPTIONS:
        raise ServiceConfigError(f"{INTEGRAL_VAR} admite solo: {', '.join(sorted(INTEGRAL_OPTIONS))}.")
    composite_text = _read(env, COMPOSITE_VAR)
    if composite_text not in ("", "0", "1", "2"):
        raise ServiceConfigError(f"{COMPOSITE_VAR} debe ser '0', '1' o '2'.")
    composite = int(composite_text or "0")
    period_ranges = _flag(env, PERIOD_RANGES_VAR)
    robust = frozenset(p.strip() for p in (_read(env, ROBUST_VAR) or "").split(",") if p.strip())
    if not robust <= ROBUST_OPTIONS:
        raise ServiceConfigError(f"{ROBUST_VAR} admite solo: {', '.join(sorted(ROBUST_OPTIONS))}.")
    rag_corpus = _read(env, RAG_CORPUS_VAR) or "v1"
    if rag_corpus not in RAG_CORPORA:
        raise ServiceConfigError(f"{RAG_CORPUS_VAR} debe ser 'v1', 'v2', 'v2_naive', 'v2_prio' o 'v21'.")
    k_text = _read(env, RAG_SQL_K_VAR) or "4"
    if not k_text.isdigit() or not 1 <= int(k_text) <= 12:
        raise ServiceConfigError(f"{RAG_SQL_K_VAR} debe ser un entero entre 1 y 12.")
    rag_interpreter = _read(env, RAG_INTERPRETER_VAR)
    if rag_interpreter not in RAG_INTERPRETER_MODES:
        raise ServiceConfigError(f"{RAG_INTERPRETER_VAR} debe ser 'v21', 'v21_familias', 'v21_selectivo' o no definirse.")
    eval_llm_replay = _read(env, EVAL_LLM_REPLAY_VAR) or None
    if eval_llm_replay and not eval_mode:
        raise ServiceConfigError(f"{EVAL_LLM_REPLAY_VAR} solo se admite con {EVAL_MODE_VAR}=1.")
    eval_llm_replay_write = _read(env, EVAL_LLM_REPLAY_WRITE_VAR) or None
    eval_llm_replay_strict = frozenset(p.strip() for p in (_read(env, EVAL_LLM_REPLAY_STRICT_VAR) or "").split(",") if p.strip())
    if (eval_llm_replay_write or eval_llm_replay_strict) and not eval_llm_replay:
        raise ServiceConfigError(f"{EVAL_LLM_REPLAY_WRITE_VAR}/{EVAL_LLM_REPLAY_STRICT_VAR} exigen {EVAL_LLM_REPLAY_VAR}.")
    if not eval_llm_replay_strict <= {"interpretacion", "explicacion"}:
        raise ServiceConfigError(f"{EVAL_LLM_REPLAY_STRICT_VAR} admite interpretacion y/o explicacion.")
    mcp_token, mcp_identity_key, mcp_users = _load_mcp_channel(
        env,
        from_file,
        identity_key=identity_key,
        other_secrets=(
            token_bytes, audit_key, *((identity_key,) if identity_key else ()),
            *((bytes.fromhex(sqlgen.token),) if sqlgen else ()),
        ),
    )

    return ServiceSettings(
        environment=environment,
        host=host,
        port=int(port_text),
        internal_token=token,
        audit_hmac_key=audit_key,
        sql_generator=generator,
        sqlgen=sqlgen,
        sql_executor=executor,
        readonly_dsn=readonly_dsn,
        llm_provider=llm_provider,
        llm=llm,
        identity_key=identity_key,
        rag=rag,
        eval_mode=eval_mode,
        eval_real_data=eval_real_data,
        eval_allowed_user_ids=eval_users,
        diagnostics=diagnostics,
        perf_opt=perf_opt,
        perf_cache=perf_cache,
        perf_console=perf_console,
        metrics_catalog=metrics_catalog,
        trace_file=trace_file,
        semantic_repair=semantic_repair,
        explain_context=explain_context,
        period_year=period_year,
        rag_corpus=rag_corpus,
        rag_sql_k=int(k_text),
        rag_interpreter=rag_interpreter,
        eval_llm_replay=eval_llm_replay,
        eval_llm_replay_write=eval_llm_replay_write,
        eval_llm_replay_strict=eval_llm_replay_strict,
        integral=integral,
        composite=composite,
        period_ranges=period_ranges,
        robust=robust,
        mcp_token=mcp_token,
        mcp_identity_key=mcp_identity_key,
        mcp_allowed_user_ids=mcp_users,
    )


def _load_mcp_channel(
    env: Mapping[str, str],
    from_file: Mapping[str, str],
    *,
    identity_key: bytes | None,
    other_secrets: tuple[bytes, ...],
) -> tuple[str | None, bytes | None, frozenset[int] | None]:
    """Canal MCP: las tres variables juntas o ninguna (desactivado). Fallo seguro sin mostrar valores."""
    names = (MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR, MCP_USERS_VAR)
    raw = {name: _read(env, name) or from_file.get(name, "").strip() for name in names}
    if not any(raw.values()):
        return None, None, None
    if not all(raw.values()):
        raise ServiceConfigError(f"{MCP_TOKEN_VAR}, {MCP_IDENTITY_KEY_VAR} y {MCP_USERS_VAR} deben definirse juntas.")
    if identity_key is None:
        raise ServiceConfigError(f"El canal MCP exige {IDENTITY_KEY_VAR} (P-9 activo).")
    secrets: list[bytes] = []
    for name in (MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR):
        try:
            value = bytes.fromhex(raw[name])
        except ValueError:
            raise ServiceConfigError(f"{name} debe ser hexadecimal.") from None
        if len(value) < MIN_TOKEN_BYTES:
            raise ServiceConfigError(f"{name} debe tener al menos {MIN_TOKEN_BYTES} bytes.")
        if any(hmac.compare_digest(value, other) for other in (*other_secrets, *secrets)):
            raise ServiceConfigError(f"{name} debe ser independiente de las demás credenciales.")
        secrets.append(value)
    users_text = raw[MCP_USERS_VAR].replace(" ", "")
    if not _EVAL_USERS_RE.match(users_text):
        raise ServiceConfigError(f"{MCP_USERS_VAR} debe ser una lista de ids enteros separados por comas.")
    return raw[MCP_TOKEN_VAR], secrets[1], frozenset(int(v) for v in users_text.split(","))


def _flag(env: Mapping[str, str], name: str) -> bool:
    text = _read(env, name)
    if text not in ("", "0", "1"):
        raise ServiceConfigError(f"{name} debe ser '0' o '1'.")
    return text == "1"


def _check_eval_profile(
    env: Mapping[str, str],
    generator: str,
    executor: str,
    llm_provider: str,
    rag_mode: str,
    identity_key: bytes | None,
    sqlgen: SqlGenSettings | None,
    llm: LlmSettings | None,
    *,
    real_data: bool,
    allowed_users: frozenset[int] | None,
    readonly_dsn: str | None,
) -> None:
    """Perfil de evaluación: modelos reales + Milvus y P-9 obligatorio.

    Executor ficticio por defecto; el real solo con ``AI_SERVICE_EVAL_REAL_DATA=1`` y cuentas
    evaluadoras explícitas. Cualquier combinación intermedia falla al arrancar.
    """
    if real_data:
        if executor != POSTGRES_EXECUTOR or _read(env, SQL_EXECUTOR_VAR) != POSTGRES_EXECUTOR:
            raise ServiceConfigError(f"{EVAL_REAL_DATA_VAR}=1 exige {SQL_EXECUTOR_VAR}={POSTGRES_EXECUTOR} (explícito).")
        if allowed_users is None:
            raise ServiceConfigError(f"{EVAL_REAL_DATA_VAR}=1 exige {EVAL_USERS_VAR} (cuentas evaluadoras).")
        write_dsn = _read(env, "DATABASE_URL")
        if not readonly_dsn or (write_dsn and hmac.compare_digest(write_dsn.encode(), readonly_dsn.encode())):
            raise ServiceConfigError(f"{EVAL_REAL_DATA_VAR}=1 exige una {READONLY_DSN_VAR} distinta de la conexión del ERP.")
    else:
        # Sin autorización explícita, los datos financieros reales son imposibles en evaluación.
        if executor != FIXTURE_EXECUTOR or _read(env, SQL_EXECUTOR_VAR) != FIXTURE_EXECUTOR:
            raise ServiceConfigError(f"{EVAL_MODE_VAR}=1 exige {SQL_EXECUTOR_VAR}={FIXTURE_EXECUTOR} (explícito).")
        if READONLY_DSN_VAR in env:
            raise ServiceConfigError(f"{EVAL_MODE_VAR}=1 no admite {READONLY_DSN_VAR} en el entorno del proceso.")
    if generator != XIYAN_GENERATOR or llm_provider != OPENAI_LLM or rag_mode != "milvus":
        raise ServiceConfigError(
            f"{EVAL_MODE_VAR}=1 exige {SQL_GENERATOR_VAR}={XIYAN_GENERATOR}, {LLM_PROVIDER_VAR}={OPENAI_LLM} "
            f"y {RAG_MODE_VAR}=milvus."
        )
    if identity_key is None:
        raise ServiceConfigError(f"{EVAL_MODE_VAR}=1 exige {IDENTITY_KEY_VAR} (P-9).")
    if sqlgen is None or llm is None:
        raise ServiceConfigError(f"{EVAL_MODE_VAR}=1 exige la configuración completa de ambos modelos.")
    if sqlgen.timeout_s + 2 * llm.timeout_s + (EVAL_DB_TIMEOUT_S if real_data else 0) > EVAL_MAX_WAIT_S:
        raise ServiceConfigError(
            f"{EVAL_MODE_VAR}=1 exige {SQLGEN_TIMEOUT_VAR} + 2 × {LLM_TIMEOUT_VAR} "
            f"(+ {EVAL_DB_TIMEOUT_S} s con datos reales) ≤ {EVAL_MAX_WAIT_S} s."
        )


def _load_rag_settings(env: Mapping[str, str], from_file: Mapping[str, str]) -> RagSettings:
    def read(name: str, default: str = "") -> str:
        # Entorno primero; después ai-service/.env (solo claves de DOTENV_KEYS); por último el valor por defecto.
        return _read(env, name) or from_file.get(name, "").strip() or default

    mode = read(RAG_MODE_VAR, "lexico")
    if mode not in RAG_MODES:
        raise ServiceConfigError(f"{RAG_MODE_VAR} debe ser 'lexico', 'semantico' o 'milvus'.")
    model_evidence = read(RAG_MODEL_EVIDENCE_VAR, "relaciones")
    if model_evidence not in RAG_MODEL_EVIDENCE_MODES:
        raise ServiceConfigError(f"{RAG_MODEL_EVIDENCE_VAR} debe ser 'relaciones' o 'ampliada'.")
    if mode != "milvus":
        return RagSettings(mode=mode, model_evidence=model_evidence)
    # Recuperación REMOTA: deshabilitada salvo credenciales y aprobación explícita del corpus.
    uri = read(ZILLIZ_URI_VAR)
    token = read(ZILLIZ_TOKEN_VAR)
    if not _ZILLIZ_URI_RE.match(uri) or not token:
        raise ServiceConfigError(f"{RAG_MODE_VAR}=milvus requiere {ZILLIZ_URI_VAR} (https) y {ZILLIZ_TOKEN_VAR}.")
    # Sin valor por defecto (2026-11-30): antes, una configuración incompleta usaba en silencio erp_ai_rag_v1, cuyos
    # vectores están desfasados. La colección va siempre junto con su huella aprobada (AI_RAG_REMOTE_CORPUS_SHA256).
    collection = read(RAG_COLLECTION_VAR)
    if not collection:
        raise ServiceConfigError(f"{RAG_MODE_VAR}=milvus requiere {RAG_COLLECTION_VAR} explícita (sin valor por defecto).")
    if not _COLLECTION_RE.match(collection):
        raise ServiceConfigError(f"{RAG_COLLECTION_VAR} no es un nombre de colección válido.")
    approved = read(RAG_APPROVED_CORPUS_VAR).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", approved):
        raise ServiceConfigError(f"{RAG_MODE_VAR}=milvus requiere {RAG_APPROVED_CORPUS_VAR} (huella del corpus aprobado).")
    return RagSettings(
        mode=mode, milvus_uri=uri, milvus_token=token, collection=collection, approved_corpus_sha256=approved,
        model_evidence=model_evidence,
    )


def _load_identity_key(raw: str, *, other_secrets: tuple[bytes, ...]) -> bytes | None:
    """Clave HS256 compartida con el proxy del ERP (P-9). Opcional salvo con el Executor real."""
    if not raw:
        return None
    try:
        key = bytes.fromhex(raw)
    except ValueError:
        raise ServiceConfigError(f"{IDENTITY_KEY_VAR} debe ser hexadecimal.") from None
    if len(key) < MIN_TOKEN_BYTES:
        raise ServiceConfigError(f"{IDENTITY_KEY_VAR} debe tener al menos {MIN_TOKEN_BYTES} bytes.")
    if any(hmac.compare_digest(key, secret) for secret in other_secrets):
        raise ServiceConfigError(f"{IDENTITY_KEY_VAR} debe ser independiente de las demás credenciales.")
    return key


def _decimal(env: Mapping[str, str], name: str, default: str | None = None) -> Decimal:
    text = _read(env, name, default or "")
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise ServiceConfigError(f"{name} es obligatorio y debe ser un número decimal.") from None
    if not value.is_finite() or value < 0:
        raise ServiceConfigError(f"{name} debe ser un número no negativo.")
    return value


def _load_llm_settings(env: Mapping[str, str], from_file: Mapping[str, str]) -> LlmSettings:
    api_key = _read(env, OPENAI_KEY_VAR) or from_file.get(OPENAI_KEY_VAR, "").strip()
    if not _OPENAI_KEY_RE.match(api_key):
        raise ServiceConfigError(f"Falta {OPENAI_KEY_VAR} o no tiene un formato válido.")
    model = _read(env, OPENAI_MODEL_VAR) or from_file.get(OPENAI_MODEL_VAR, "").strip() or DEFAULT_OPENAI_MODEL
    if not _OPENAI_MODEL_RE.match(model):
        raise ServiceConfigError(f"{OPENAI_MODEL_VAR} no es un identificador de modelo válido.")

    price_in = _decimal(env, LLM_PRICE_IN_VAR)
    price_out = _decimal(env, LLM_PRICE_OUT_VAR)
    monthly = _decimal(env, LLM_MONTHLY_VAR, "1.00")
    if not Decimal("0") < monthly <= MAX_MONTHLY_LIMIT_USD:
        raise ServiceConfigError(f"{LLM_MONTHLY_VAR} debe estar entre 0 y {MAX_MONTHLY_LIMIT_USD}.")
    max_request = _decimal(env, LLM_MAX_REQUEST_COST_VAR, "0.02")
    timeout_text = _read(env, LLM_TIMEOUT_VAR, "20")
    if not timeout_text.isdigit() or not 1 <= int(timeout_text) <= 60:
        raise ServiceConfigError(f"{LLM_TIMEOUT_VAR} debe ser un número de segundos entre 1 y 60.")
    effort = _read(env, LLM_REASONING_VAR) or None
    if effort is not None and effort not in ("minimal", "low", "medium", "high"):
        raise ServiceConfigError(f"{LLM_REASONING_VAR} no es válido.")
    explain_effort = _read(env, LLM_EXPLAIN_REASONING_VAR) or effort
    if explain_effort is not None and explain_effort not in ("minimal", "low", "medium", "high"):
        raise ServiceConfigError(f"{LLM_EXPLAIN_REASONING_VAR} no es válido.")

    settings = LlmSettings(
        api_key=api_key,
        model=model,
        price_input_per_1k=price_in,
        price_output_per_1k=price_out,
        monthly_limit=monthly,
        max_cost_per_request=max_request,
        timeout_s=int(timeout_text),
        reasoning_effort=effort,
        explain_reasoning_effort=explain_effort,
    )
    if settings.worst_case_request_cost() > max_request:
        raise ServiceConfigError(
            f"El coste máximo por consulta supera {LLM_MAX_REQUEST_COST_VAR}; reduce precios o tokens."
        )
    return settings


def _load_sqlgen_settings(
    env: Mapping[str, str], *, service_port: int, other_secrets: tuple[bytes, ...]
) -> SqlGenSettings:
    url = _read(env, SQLGEN_URL_VAR)
    match = _SQLGEN_URL_RE.match(url)
    if not match or not 1024 <= int(match.group(1)) <= 65535:
        raise ServiceConfigError(f"{SQLGEN_URL_VAR} debe ser exactamente http://127.0.0.1:<puerto 1024-65535>.")
    if int(match.group(1)) == service_port:
        raise ServiceConfigError(f"{SQLGEN_URL_VAR} no puede usar el puerto de esta API.")

    token = _read(env, SQLGEN_TOKEN_VAR)
    if not token:
        raise ServiceConfigError(f"Falta {SQLGEN_TOKEN_VAR}; el generador XiYanSQL no se habilita sin credencial.")
    try:
        token_bytes = bytes.fromhex(token)
    except ValueError as exc:
        raise ServiceConfigError(f"{SQLGEN_TOKEN_VAR} debe ser hexadecimal.") from exc
    if len(token_bytes) < MIN_TOKEN_BYTES:
        raise ServiceConfigError(f"{SQLGEN_TOKEN_VAR} debe tener al menos {MIN_TOKEN_BYTES} bytes.")
    if any(hmac.compare_digest(token_bytes, secret) for secret in other_secrets):
        raise ServiceConfigError(f"{SQLGEN_TOKEN_VAR} debe ser independiente de las demás credenciales.")

    timeout_text = _read(env, SQLGEN_TIMEOUT_VAR, str(DEFAULT_SQLGEN_TIMEOUT_S))
    if not timeout_text.isdigit() or not 1 <= int(timeout_text) <= 300:
        raise ServiceConfigError(f"{SQLGEN_TIMEOUT_VAR} debe ser un número de segundos entre 1 y 300.")

    adapter = _read(env, SQLGEN_ADAPTER_VAR, DEFAULT_ADAPTER)
    if adapter not in KNOWN_ADAPTERS | EVAL_ONLY_ADAPTERS:
        raise ServiceConfigError(f"{SQLGEN_ADAPTER_VAR} no es un adaptador conocido.")

    return SqlGenSettings(url=url, token=token, timeout_s=float(timeout_text), adapter=adapter)
