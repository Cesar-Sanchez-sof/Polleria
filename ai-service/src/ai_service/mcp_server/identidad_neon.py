"""Identidad del MCP en Neon (MCP-08): ensayo, contraseña temporal, autorrotación, contingencia y verificación.

Uso (desde ``ai-service/``, con ``.venv-mcp``)::

    $env:PYTHONPATH = "src"
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.identidad_neon ensayo        # solo lectura, antes del admin
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.identidad_neon temporal      # contraseña temporal para el admin
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.identidad_neon rotar         # tras el admin: autorrotación
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.identidad_neon contingencia  # si rotar falla
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.identidad_neon verificar     # permisos efectivos del rol

Garantías:

- ``ensayo`` usa la credencial de solo lectura existente (``DATABASE_URL_READONLY``) en sesiones con
  ``transaction_read_only = on`` y solo ejecuta ``SELECT``/``SHOW``. Ejecuta las comprobaciones previas y la
  consulta de la vista **extraídas de** ``deploy/mcp/mcp_identity.sql``, prueba el endpoint directo con TLS
  verificado y guarda fuera del repositorio una huella de las ACL existentes. No ejecuta DDL.
- La credencial de ``mcp_identity_ro`` usa siempre el **endpoint directo** (no el pooler), con
  ``sslmode=verify-full`` y ``channel_binding=require``.
- Las contraseñas se piden con ``getpass``, se componen con ``sql.Literal`` y nunca se imprimen (salvo la
  temporal, una sola vez, para entregarla al administrador) ni se escriben fuera de ``ai-service/.env``,
  que debe estar ignorado por Git. Los errores se reducen a su tipo y ``SQLSTATE``.
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from ai_service.mcp_server.config import (
    IDENTITY_DSN_VAR,
    IDENTITY_SOURCE_VAR,
    READONLY_DSN_VAR,
    SERVICE_ROOT,
    SOURCE_VIEW,
    McpConfigError,
    dotenv_value,
    load_http_settings,
    load_oauth_settings,
)

ROLE = "mcp_identity_ro"
VIEW = "mcp_identity_v"
SQL_FILE = SERVICE_ROOT / "deploy" / "mcp" / "mcp_identity.sql"
ENV_FILE = SERVICE_ROOT / ".env"
FINGERPRINT_FILE = Path(tempfile.gettempdir()) / "mcp_neon_huella.json"
ROOTS_PEM = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "erp-mcp" / "neon-roots.pem"
# Recuperación local de una rotación interrumpida (perfil del usuario, fuera del repositorio; se borra al terminar).
PENDING_FILE = ROOTS_PEM.parent / "rotacion_pendiente.txt"
RETRY_ATTEMPTS = 6
RETRY_DELAY_S = 2.0
TEMP_PLACEHOLDER = "<<PEGAR_CONTRASENA_TEMPORAL>>"
APP_NAME = "mcp-identidad"
READ_ONLY_PREFIXES = ("select", "show", "with")
# Alcance de lectura de la credencial actual en public, SIN contar la vista nueva (comparación antes/después).
READABLE_SCOPE_SQL = """
    SELECT count(*) FILTER (WHERE has_table_privilege(c.oid, 'SELECT')), count(*)
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm') AND c.relname <> 'mcp_identity_v'"""

Connect = Callable[..., Any]
Row = tuple[str, str, str]  # (prueba, estado OK/FALLO/PENDIENTE/INFO, detalle sin secretos)


class Fallo(Exception):
    """Fallo controlado. El mensaje nunca contiene contraseñas, DSN ni datos personales."""


def safe_error(exc: BaseException) -> str:
    sqlstate = getattr(exc, "sqlstate", None)
    return f"{type(exc).__name__}" + (f" (SQLSTATE {sqlstate})" if sqlstate else "")


# --------------------------------------------------------------------------- SQL del paquete

def section(text: str, name: str) -> str:
    match = re.search(rf"^-- \[{re.escape(name)}\]\n(.*?)^-- \[/{re.escape(name)}\]", text, re.S | re.M)
    if not match:
        raise Fallo(f"Falta la sección [{name}] en mcp_identity.sql")
    return match.group(1).strip()


def _normalized(sql: str) -> str:
    return " ".join(sql.split())


def creation_block(text: str) -> str:
    match = re.search(r"^DO \$mcp\$\n(.*?)^\$mcp\$;", text, re.S | re.M)
    if not match:
        raise Fallo("Falta el bloque DO $mcp$ en mcp_identity.sql")
    return match.group(1)


def _uncommented(text: str) -> str:
    return "\n".join(line.split("--", 1)[0] for line in text.splitlines())


def static_sql_checks(text: str) -> list[tuple[str, bool]]:
    """Comprobaciones estáticas del SQL del administrador (también las usan las pruebas)."""
    block = creation_block(text)
    code = _uncommented(block).upper()
    whole = _uncommented(text)
    blocks = re.findall(r"^DO \$", whole, re.M)
    statements = re.sub(r"'[^']*'", "''", _uncommented(block))  # sin literales: 'USAGE WITH GRANT OPTION' no es un GRANT
    grants = re.findall(r"\bGRANT\b[^;]*;", statements, re.I)
    revokes = re.findall(r"\bREVOKE\b[^;]*;", statements, re.I)
    view_select = section(text, "VIEW-SELECT")
    return [
        ("Un único bloque DO de creación (sin otros bloques activos)", len(blocks) == 1),
        ("Bloque atómico: sin COMMIT/ROLLBACK/SAVEPOINT", not re.search(r"\b(COMMIT|ROLLBACK|SAVEPOINT)\b", code)),
        ("Marcador de contraseña con sintaxis inválida en el bloque", TEMP_PLACEHOLDER in block),
        ("El bloque repite exactamente las comprobaciones previas",
         _normalized(section(text, "PRECHECK")) == _normalized(section(text, "PRECHECK-EN-BLOQUE"))),
        ("La vista usa exactamente la consulta ensayada", _normalized(view_select) in _normalized(block)),
        ("La vista no expone columnas sensibles",
         not re.search(r"password|email|username|failed_attempts|employee", view_select, re.I)),
        ("GRANT solo hacia mcp_identity_ro",
         bool(grants) and all(re.search(r"\bTO\s+mcp_identity_ro\s*;", g, re.I) for g in grants)),
        ("REVOKE solo sobre la vista nueva",
         all(re.fullmatch(r"REVOKE ALL ON public\.mcp_identity_v FROM PUBLIC;", " ".join(r.split()), re.I) for r in revokes)),
        ("Sin ALTER TABLE, ALTER DEFAULT PRIVILEGES ni DROP activos",
         not re.search(r"\bALTER\s+(TABLE|DEFAULT\s+PRIVILEGES)\b|\bDROP\b", whole, re.I)),
        ("Comprobaciones previas solo de lectura",
         not re.search(r"\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|GRANT|REVOKE|TRUNCATE)\b",
                       re.sub(r"'[^']*'", "''", section(text, "PRECHECK")), re.I)),  # sin contar literales
    ]


SECRET_PATTERNS = (
    re.compile(r"postgres(ql)?://[^\s/'\"]*:[^\s@'\"]+@", re.I),  # DSN con contraseña
    re.compile(r"npg_[A-Za-z0-9]{8,}"),  # contraseñas de Neon
    re.compile(r"SCRAM-SHA-256\$\d+:"),  # verificadores
    re.compile(r"\b[0-9a-f]{40,}\b"),  # hexadecimales largos
    re.compile(r"PASSWORD\s+'[^'<]{8,}'", re.I),  # contraseñas literales
)


def find_secrets(text: str) -> list[str]:
    return [pattern.pattern for pattern in SECRET_PATTERNS if pattern.search(text)]


# --------------------------------------------------------------------------- contraseñas y conexión

def password_ok(password: str) -> bool:
    """Reglas de Neon (entropía ≥ 60 bits): longitud, variedad y sin 3 caracteres iguales seguidos."""
    return (len(password) >= 20 and re.search(r"[a-z]", password) is not None and re.search(r"[A-Z]", password)
            is not None and re.search(r"[0-9]", password) is not None and not re.search(r"(.)\1\1", password))


def generate_password(nbytes: int = 32) -> str:
    while True:
        candidate = secrets.token_urlsafe(nbytes)  # A-Z a-z 0-9 - _: sin comillas ni caracteres a escapar
        if password_ok(candidate):
            return candidate


@dataclass(frozen=True)
class Endpoint:
    host: str
    port: int
    dbname: str

    @property
    def pooled(self) -> bool:
        return "-pooler." in self.host

    @property
    def direct_host(self) -> str:
        return self.host.replace("-pooler.", ".", 1)


def readonly_credentials(env_file: Path = ENV_FILE) -> tuple[str, Endpoint, str, str]:
    """``(dsn, endpoint, usuario, contraseña)`` de la credencial de solo lectura existente (nunca se imprimen)."""
    dsn = dotenv_value(env_file, READONLY_DSN_VAR)
    if not dsn:
        raise Fallo(f"Falta {READONLY_DSN_VAR} en ai-service/.env")
    parts = urlsplit(dsn)
    if not parts.hostname or not parts.username or parts.password is None:
        raise Fallo(f"{READONLY_DSN_VAR} no tiene el formato postgresql://usuario:clave@host/base")
    endpoint = Endpoint(host=parts.hostname, port=parts.port or 5432, dbname=parts.path.lstrip("/") or "neondb")
    return dsn, endpoint, unquote(parts.username), unquote(parts.password)


def direct_kwargs(endpoint: Endpoint, user: str, password: str, sslrootcert: str) -> dict[str, Any]:
    return {"host": endpoint.direct_host, "port": endpoint.port, "dbname": endpoint.dbname, "user": user,
            "password": password, "sslmode": "verify-full", "sslrootcert": sslrootcert,
            "channel_binding": "require", "connect_timeout": 10, "application_name": APP_NAME}


def identity_dsn(endpoint: Endpoint, password: str, sslrootcert: str) -> str:
    return (f"postgresql://{ROLE}:{quote(password, safe='')}@{endpoint.direct_host}:{endpoint.port}/{endpoint.dbname}"
            f"?sslmode=verify-full&sslrootcert={quote(sslrootcert, safe='')}&channel_binding=require")


def windows_roots_pem(path: Path = ROOTS_PEM) -> str:
    """Exporta las raíces de confianza del almacén ROOT de Windows a un PEM fuera del repositorio."""
    certs = []
    for cert, encoding, trust in ssl.enum_certificates("ROOT"):  # type: ignore[attr-defined]
        if encoding == "x509_asn" and (trust is True or "1.3.6.1.5.5.7.3.1" in trust):
            certs.append(ssl.DER_cert_to_PEM_cert(cert))
    if not certs:
        raise Fallo("El almacén ROOT de Windows no tiene certificados utilizables")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(certs), encoding="ascii")
    return str(path)


def tls_in_use(connection: Any) -> bool:
    """TLS del lado del cliente (libpq). En Neon, ``pg_stat_ssl`` no sirve: el proxy termina TLS."""
    return bool(getattr(getattr(connection, "pgconn", None), "ssl_in_use", False))


def choose_sslrootcert(attempt: Callable[[str], None], fallback: Callable[[], str] = windows_roots_pem) -> str:
    """``system`` si libpq encuentra las raíces del sistema; si no, el PEM del almacén de Windows."""
    try:
        attempt("system")
        return "system"
    except Exception:
        root = fallback()
        attempt(root)  # si también falla, la excepción llega al llamador (sin TLS verificado no se continúa)
        return root


# --------------------------------------------------------------------------- .env (ignorado por Git)

def env_is_ignored(env_file: Path = ENV_FILE) -> bool:
    result = subprocess.run(["git", "-C", str(env_file.parent), "check-ignore", "-q", env_file.name],
                            capture_output=True, check=False)
    return result.returncode == 0


def ensure_env_writable(env_file: Path, ignored: Callable[[Path], bool]) -> None:
    if not ignored(env_file):
        raise Fallo("ai-service/.env no está ignorado por Git: no se escribe ninguna credencial")
    if dotenv_value(env_file, IDENTITY_DSN_VAR):
        raise Fallo(f"{IDENTITY_DSN_VAR} ya existe en ai-service/.env: no se sobrescribe")


def append_identity_dsn(dsn: str, env_file: Path = ENV_FILE, ignored: Callable[[Path], bool] = env_is_ignored) -> None:
    ensure_env_writable(env_file, ignored)
    existing = env_file.read_text(encoding="utf-8") if env_file.exists() else ""
    prefix = "" if not existing or existing.endswith("\n") else "\n"
    with env_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{prefix}# Identidad del MCP (rol mcp_identity_ro, endpoint directo, TLS verificado)\n"
                     f"{IDENTITY_DSN_VAR}={dsn}\n")


# --------------------------------------------------------------------------- huella de ACL preexistentes

FINGERPRINT_QUERIES = {
    "rel": """SELECT n.nspname || '.' || c.relname || ':' || c.relkind::text,
                     COALESCE(c.relacl, acldefault(CASE WHEN c.relkind = 'S' THEN 's'::"char" ELSE 'r'::"char" END,
                                                   c.relowner))::text[]
              FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
              WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                AND n.nspname NOT LIKE 'pg_temp%' AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S')""",
    "col": """SELECT n.nspname || '.' || c.relname || '.' || a.attname, a.attacl::text[]
              FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
              WHERE a.attacl IS NOT NULL AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                AND n.nspname NOT LIKE 'pg_toast%'""",
    "nsp": """SELECT nspname, COALESCE(nspacl, acldefault('n'::"char", nspowner))::text[] FROM pg_namespace
              WHERE nspname NOT LIKE 'pg_toast%' AND nspname NOT LIKE 'pg_temp%'""",
    "db": """SELECT datname, COALESCE(datacl, acldefault('d'::"char", datdba))::text[] FROM pg_database
             WHERE datname = current_database()""",
    "proc": """SELECT n.nspname || '.' || p.proname || '(' || pg_get_function_identity_arguments(p.oid) || '):'
                      || p.prosecdef::text,
                      COALESCE(p.proacl, acldefault('f'::"char", p.proowner))::text[]
               FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
               WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')""",
    "defacl": """SELECT pg_get_userbyid(defaclrole) || ':' || defaclnamespace::regnamespace::text || ':' || defaclobjtype::text,
                        defaclacl::text[] FROM pg_default_acl""",
    "rol": """SELECT rolname, ARRAY[rolsuper::text, rolinherit::text, rolcreaterole::text, rolcreatedb::text,
                     rolcanlogin::text, rolreplication::text, rolbypassrls::text, rolconnlimit::text,
                     COALESCE(rolvaliduntil::text, '')]
              FROM pg_roles WHERE rolname NOT LIKE 'pg\\_%'""",
    "miembro": """SELECT r.rolname || '>' || m.rolname, ARRAY[COALESCE(g.rolname, ''), am.admin_option::text]
                  FROM pg_auth_members am JOIN pg_roles r ON r.oid = am.roleid JOIN pg_roles m ON m.oid = am.member
                  LEFT JOIN pg_roles g ON g.oid = am.grantor""",
}


def _acl_role(item: str) -> tuple[str, str]:
    grantee, _, rest = item.partition("=")
    return grantee.strip('"'), rest.rpartition("/")[2].strip('"')


def filter_preexisting(kind: str, key: str, values: Iterable[str] | None) -> tuple[str, list[str]] | None:
    """Quita todo lo que crea la intervención (la vista, el rol y sus entradas de ACL o membresías)."""
    values = list(values or [])
    if kind in ("rel", "col") and (key.startswith(f"public.{VIEW}:") or key.startswith(f"public.{VIEW}.")):
        return None
    if kind == "rol" and key == ROLE:
        return None
    if kind == "miembro" and ROLE in key.split(">"):
        return None
    if kind in ("rel", "col", "nsp", "db", "proc", "defacl"):
        values = sorted(v for v in values if ROLE not in _acl_role(v))
    return f"{kind}:{key}", values


def compute_fingerprint(cursor: Any) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for kind, query in FINGERPRINT_QUERIES.items():
        cursor.execute(query)
        for key, values in cursor.fetchall():
            kept = filter_preexisting(kind, str(key), values)
            if kept is not None:
                result[kept[0]] = kept[1]
    return result


def fingerprint_hash(fingerprint: dict[str, list[str]]) -> str:
    return hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def fingerprint_diff(before: dict[str, list[str]], after: dict[str, list[str]]) -> list[str]:
    keys = set(before) | set(after)
    return sorted(k for k in keys if before.get(k) != after.get(k))


# --------------------------------------------------------------------------- informes

def print_rows(title: str, rows: list[Row], out: Callable[[str], None] = print) -> int:
    width = max(len(name) for name, *_ in rows)
    out(f"[IDENTIDAD] {title}")
    for name, status, detail in rows:
        out(f"  {name.ljust(width)}  {status:<9} {detail}")
    failures = sum(1 for _, status, _ in rows if status == "FALLO")
    pending = sum(1 for _, status, _ in rows if status == "PENDIENTE")
    out(f"[IDENTIDAD] {len(rows) - failures - pending} OK/INFO | {failures} FALLO | {pending} PENDIENTE")
    return 1 if failures else 0


def _ro_execute(cursor: Any, sql: str) -> Any:
    if not sql.lstrip().lower().startswith(READ_ONLY_PREFIXES):
        raise Fallo("Sentencia no permitida en el ensayo (solo SELECT/SHOW)")
    cursor.execute(sql)
    return cursor


# --------------------------------------------------------------------------- ensayo (solo lectura)

def ensayo(connect: Connect | None = None, env_file: Path = ENV_FILE, sql_file: Path = SQL_FILE,
           fingerprint_file: Path = FINGERPRINT_FILE,
           choose_root: Callable[[Callable[[str], None]], str] = choose_sslrootcert) -> list[Row]:
    connect = connect or _psycopg_connect()
    rows: list[Row] = []
    text = sql_file.read_text(encoding="utf-8")
    for name, ok in static_sql_checks(text):
        rows.append((f"SQL: {name}", "OK" if ok else "FALLO", ""))
    found = find_secrets(text) + find_secrets((sql_file.parent / "ADMIN_NEON.md").read_text(encoding="utf-8"))
    rows.append(("Paquete sin secretos (SQL + guía)", "OK" if not found else "FALLO", f"{len(found)} patrones"))

    dsn, endpoint, ro_user, ro_password = readonly_credentials(env_file)
    rows.append(("Credencial de solo lectura (Modelo R)", "INFO", "pooler" if endpoint.pooled else "directo"))
    with connect(dsn, connect_timeout=10, application_name=APP_NAME) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            read_only = _ro_execute(cur, "SHOW transaction_read_only").fetchone()[0]
            rows.append(("Sesión de ensayo en solo lectura", "OK" if read_only == "on" else "FALLO", read_only))
            if read_only != "on":
                return rows
            for _, name, ok in _ro_execute(cur, section(text, "PRECHECK")).fetchall():
                rows.append((f"Previa: {name}", "OK" if ok else "FALLO", ""))
            count = _ro_execute(cur, f"SELECT count(*) FROM ({section(text, 'VIEW-SELECT')}) v").fetchone()[0]
            rows.append(("Consulta de la vista contra tablas reales", "OK" if count == 1 else "FALLO", f"{count} fila(s)"))
            admins = _ro_execute(cur, "SELECT count(*) FROM pg_roles WHERE rolcreaterole AND rolcanlogin").fetchone()[0]
            rows.append(("Existe un rol con CREATEROLE para el administrador", "OK" if admins else "FALLO", f"{admins}"))
            readable, total = _ro_execute(cur, READABLE_SCOPE_SQL).fetchone()
            rows.append(("Credencial de Modelo R (referencia, no se modifica)", "INFO", f"{readable}/{total} legibles"))
            fingerprint = compute_fingerprint(cur)
            fingerprint_file.write_text(json.dumps({"huella": fingerprint, "legibles_modelo_r": [readable, total]},
                                                   sort_keys=True), encoding="utf-8")
            rows.append(("Huella de ACL preexistentes guardada (fuera del repo)", "OK",
                         f"{len(fingerprint)} entradas, sha256 {fingerprint_hash(fingerprint)}"))
        conn.rollback()

    def attempt(root: str) -> None:
        # Neon termina TLS en su proxy (pg_stat_ssl informa ssl=false): se comprueba en el cliente, donde
        # verify-full exige un certificado válido para el host del endpoint directo.
        with connect(**direct_kwargs(endpoint, ro_user, ro_password, root)) as direct:
            direct.read_only = True
            if not tls_in_use(direct):
                raise Fallo("Sesión directa sin TLS")
            with direct.cursor() as cur:
                if _ro_execute(cur, "SHOW transaction_read_only").fetchone()[0] != "on":
                    raise Fallo("Sesión directa sin solo lectura")
            direct.rollback()

    try:
        root = choose_root(attempt)
        rows.append(("Endpoint directo + TLS verify-full + channel_binding", "OK",
                     "raíces del sistema" if root == "system" else "raíces de Windows (PEM local)"))
    except Exception as exc:
        rows.append(("Endpoint directo + TLS verify-full + channel_binding", "FALLO", safe_error(exc)))
    rows.append(("CREATE VIEW / CREATE ROLE / GRANT / ALTER ROLE", "PENDIENTE",
                 "no ejecutables sin privilegios; gramática revisada a mano"))
    return rows


# --------------------------------------------------------------------------- temporal / rotar / contingencia

def temporal(out: Callable[[str], None] = print) -> None:
    password = generate_password(24)
    out("[IDENTIDAD] Contraseña TEMPORAL para el administrador (válida solo hasta la autorrotación).")
    out("[IDENTIDAD] Pídele que sustituya en mcp_identity.sql la línea del marcador por esta (entera):")
    out(f"    v_temporal text := '{password}';")
    out("[IDENTIDAD] Envíala por un canal seguro. No se guarda en ningún archivo.")
    del password


def _role_connect(connect: Connect, endpoint: Endpoint, password: str, root: str) -> Any:
    return connect(**direct_kwargs(endpoint, ROLE, password, root), autocommit=True)


def _retry(check: Callable[[], bool], attempts: int = RETRY_ATTEMPTS, delay: float = RETRY_DELAY_S,
           sleep: Callable[[float], None] = time.sleep) -> bool:
    """Reintentos breves y limitados (la propagación de una contraseña nueva puede tardar unos segundos)."""
    for attempt in range(attempts):
        try:
            if check():
                return True
        except Exception:
            pass
        if attempt < attempts - 1:
            sleep(delay)
    return False


def _dsn_works(connect: Connect, dsn: str) -> bool:
    with connect(dsn, connect_timeout=10, application_name=APP_NAME, autocommit=True) as conn:
        return conn.execute("SELECT current_user").fetchone()[0] == ROLE and tls_in_use(conn)


def _recover_pending(connect: Connect, env_file: Path, ignored: Callable[[Path], bool], pending_file: Path,
                     sleep: Callable[[float], None]) -> list[Row] | None:
    """Rotación interrumpida tras el COMMIT: la contraseña nueva está en el archivo de recuperación local."""
    if not pending_file.exists():
        return None
    pending = pending_file.read_text(encoding="utf-8").strip()
    if dotenv_value(env_file, IDENTITY_DSN_VAR) == pending:  # ya se había guardado; solo faltaba limpiar
        pending_file.unlink()
        return [("Rotación anterior ya completada (archivo de recuperación eliminado)", "OK", "")]
    if _retry(lambda: _dsn_works(connect, pending), sleep=sleep):
        append_identity_dsn(pending, env_file, ignored)
        pending_file.unlink()
        return [("Rotación interrumpida recuperada: contraseña nueva guardada en ai-service/.env", "OK", "")]
    pending_file.unlink()  # nunca llegó a aplicarse en Neon: se descarta y se rota de nuevo
    return [("Rotación pendiente descartada (no se había aplicado en Neon)", "INFO", "")]


def rotar(connect: Connect | None = None, ask: Callable[[str], str] = getpass.getpass, env_file: Path = ENV_FILE,
          ignored: Callable[[Path], bool] = env_is_ignored,
          choose_root: Callable[[Callable[[str], None]], str] = choose_sslrootcert,
          pending_file: Path = PENDING_FILE, sleep: Callable[[float], None] = time.sleep) -> list[Row]:
    connect = connect or _psycopg_connect()
    rows: list[Row] = []
    _, endpoint, _, _ = readonly_credentials(env_file)
    recovered = _recover_pending(connect, env_file, ignored, pending_file, sleep)
    if recovered and recovered[0][1] == "OK":
        return recovered
    rows += recovered or []
    ensure_env_writable(env_file, ignored)
    rows.append(("ai-service/.env ignorado y sin MCP_IDENTITY_DSN previo", "OK", ""))
    temp = ask(f"Contraseña temporal de {ROLE} (no se muestra): ")

    def attempt(root: str) -> None:
        with _role_connect(connect, endpoint, temp, root) as probe:
            if probe.execute("SELECT current_user").fetchone()[0] != ROLE or not tls_in_use(probe):
                raise Fallo("La sesión no corresponde a mcp_identity_ro o no usa TLS")

    root = choose_root(attempt)
    rows.append(("Conexión con la temporal (directo, TLS verificado)", "OK", ""))
    new = generate_password()
    new_dsn = identity_dsn(endpoint, new, root)
    pending_file.parent.mkdir(parents=True, exist_ok=True)
    pending_file.write_text(new_dsn, encoding="utf-8")  # recuperación local ANTES del cambio (fuera del repo)
    conn = _role_connect(connect, endpoint, temp, root)
    try:
        try:
            from psycopg import sql

            conn.execute("BEGIN READ WRITE")  # default_transaction_read_only=on: transacción de escritura explícita
            conn.execute(sql.SQL("ALTER ROLE CURRENT_USER PASSWORD {}").format(sql.Literal(new)))
            conn.execute("COMMIT")
        except Exception as exc:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            pending_file.unlink(missing_ok=True)  # no se aplicó: nada que recuperar
            rows.append(("Autorrotación (ALTER ROLE CURRENT_USER)", "FALLO",
                         f"{safe_error(exc)}: usar 'contingencia' en esta misma sesión"))
            return rows
    finally:
        conn.close()
    rows.append(("Autorrotación (ALTER ROLE CURRENT_USER)", "OK", ""))
    append_identity_dsn(new_dsn, env_file, ignored)
    pending_file.unlink(missing_ok=True)
    rows.append(("MCP_IDENTITY_DSN guardado en ai-service/.env", "OK", ""))
    new_ok = _retry(lambda: _dsn_works(connect, new_dsn), sleep=sleep)
    rows.append(("La contraseña nueva conecta (DSN guardado)", "OK" if new_ok else "FALLO", ""))

    def temp_rejected() -> bool:
        try:
            with _role_connect(connect, endpoint, temp, root):
                return False
        except Exception:
            return True

    temp_gone = _retry(temp_rejected, sleep=sleep)
    rows.append(("La contraseña temporal ya no conecta", "OK" if temp_gone else "FALLO",
                 "" if temp_gone else "sigue siendo válida"))
    del new, new_dsn, temp
    return rows


def contingencia(connect: Connect | None = None, ask: Callable[[str], str] = getpass.getpass,
                 env_file: Path = ENV_FILE, ignored: Callable[[Path], bool] = env_is_ignored,
                 choose_root: Callable[[Callable[[str], None]], str] = choose_sslrootcert) -> list[Row]:
    connect = connect or _psycopg_connect()
    rows: list[Row] = []
    _, endpoint, _, _ = readonly_credentials(env_file)
    ensure_env_writable(env_file, ignored)
    definitive = ask(f"Contraseña DEFINITIVA de {ROLE} entregada por el administrador (no se muestra): ")

    def attempt(root: str) -> None:
        with _role_connect(connect, endpoint, definitive, root) as probe:
            if probe.execute("SELECT current_user").fetchone()[0] != ROLE or not tls_in_use(probe):
                raise Fallo("La sesión no corresponde a mcp_identity_ro o no usa TLS")

    root = choose_root(attempt)
    rows.append(("Conexión con la definitiva (directo, TLS verificado)", "OK", ""))
    dsn = identity_dsn(endpoint, definitive, root)
    append_identity_dsn(dsn, env_file, ignored)
    rows.append(("MCP_IDENTITY_DSN guardado en ai-service/.env", "OK", ""))
    rows.append(("El DSN guardado conecta", "OK" if _retry(lambda: _dsn_works(connect, dsn)) else "FALLO", ""))
    del definitive, dsn
    return rows


# --------------------------------------------------------------------------- verificar

def verificar(connect: Connect | None = None, env_file: Path = ENV_FILE,
              fingerprint_file: Path = FINGERPRINT_FILE, environ: dict[str, str] | None = None,
              operator_dotenv: Path = SERVICE_ROOT / ".env.mcp",
              identity_connect: Callable[[str], Any] | None = None) -> list[Row]:
    from ai_service.mcp_server.erp_identity import ErpIdentityResolver, IdentityDenied, IdentityUnavailable, psycopg_connect

    connect = connect or _psycopg_connect()
    identity_connect = identity_connect or psycopg_connect
    rows: list[Row] = []
    dsn = dotenv_value(env_file, IDENTITY_DSN_VAR)
    if not dsn:
        return [(f"{IDENTITY_DSN_VAR} en ai-service/.env", "FALLO", "ejecute antes 'rotar' o 'contingencia'")]
    params = urlsplit(dsn)
    rows.append(("DSN al endpoint directo con verify-full + channel_binding",
                 "OK" if "-pooler." not in (params.hostname or "") and "sslmode=verify-full" in params.query
                 and "channel_binding=require" in params.query else "FALLO", ""))
    environ = dict(os.environ if environ is None else environ)
    try:
        oauth = load_oauth_settings({**environ, IDENTITY_SOURCE_VAR: SOURCE_VIEW}, load_http_settings(environ),
                                    operator_dotenv=operator_dotenv, service_dotenv=env_file)
    except McpConfigError as exc:
        return rows + [("Configuración OAuth/identidad del MCP con fuente 'vista'", "FALLO", exc.variable)]
    pilots = sorted(set(oauth.identity_map.values())) if oauth else []
    rows.append(("Configuración del MCP compatible con la fuente 'vista'", "OK" if oauth else "FALLO",
                 f"{len(pilots)} usuario(s) mapeado(s)"))
    if oauth is None:
        return rows

    with connect(dsn, connect_timeout=10, application_name=APP_NAME) as conn:
        with conn.cursor() as cur:
            user = cur.execute("SELECT current_user").fetchone()[0]
            rows.append(("Conectado como mcp_identity_ro con TLS verificado",
                         "OK" if user == ROLE and tls_in_use(conn) else "FALLO", ""))
            read_only = cur.execute("SHOW transaction_read_only").fetchone()[0]
            rows.append(("Sesión de solo lectura por defecto", "OK" if read_only == "on" else "FALLO", read_only))
            count, only_pilots = cur.execute(f"SELECT count(*), COALESCE(bool_and(user_id = ANY(%s)), false) "
                                             f"FROM public.{VIEW}", (pilots,)).fetchone()
            rows.append(("Lee mcp_identity_v (solo usuarios piloto)", "OK" if count >= 1 and only_pilots else "FALLO",
                         f"{count} fila(s)"))
            conn.rollback()
            for table in ("app_user", "role", "permission", "role_permission"):
                try:
                    cur.execute(f"SELECT 1 FROM public.{table} LIMIT 1")
                    rows.append((f"Acceso denegado a {table}", "FALLO", "lectura permitida"))
                except Exception as exc:
                    denied = getattr(exc, "sqlstate", None) == "42501"
                    rows.append((f"Acceso denegado a {table}", "OK" if denied else "FALLO", safe_error(exc)))
                conn.rollback()
            others, writable, creates, definers, members, attrs = cur.execute("""
                SELECT
                  (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                   WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                     AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S') AND c.relname <> 'mcp_identity_v'
                     AND has_schema_privilege(n.oid, 'USAGE')
                     AND (has_table_privilege(c.oid, 'SELECT') OR has_any_column_privilege(c.oid, 'SELECT'))),
                  (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                   WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%'
                     AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
                     AND has_table_privilege(c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE')),
                  has_schema_privilege('public', 'CREATE') OR has_database_privilege(current_database(), 'CREATE'),
                  (SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                   WHERE p.prosecdef AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                     AND has_schema_privilege(n.oid, 'USAGE') AND has_function_privilege(p.oid, 'EXECUTE')),
                  (SELECT count(*) FROM pg_auth_members m WHERE m.member = (SELECT oid FROM pg_roles
                   WHERE rolname = current_user)),
                  (SELECT rolsuper OR rolinherit OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls
                   FROM pg_roles WHERE rolname = current_user)""").fetchone()
            rows.append(("Ningún otro objeto legible", "OK" if others == 0 else "FALLO", f"{others}"))
            rows.append(("Sin privilegios de escritura", "OK" if writable == 0 else "FALLO", f"{writable}"))
            rows.append(("No puede crear objetos (esquema/base)", "OK" if not creates else "FALLO", ""))
            rows.append(("Sin SECURITY DEFINER ejecutables", "OK" if definers == 0 else "FALLO", f"{definers}"))
            rows.append(("Sin membresías ni atributos amplios", "OK" if members == 0 and not attrs else "FALLO", ""))
        conn.rollback()

    resolver = ErpIdentityResolver(oauth.identity_map, identity_connect(dsn), source=SOURCE_VIEW)
    for (issuer, subject), user_id in oauth.identity_map.items():
        try:
            identity = resolver.resolve(issuer, subject)
            rows.append((f"Usuario piloto {user_id} resuelto por el MCP (vista)", "OK", f"{len(identity.modules)} módulos"))
        except (IdentityDenied, IdentityUnavailable) as exc:
            rows.append((f"Usuario piloto {user_id} resuelto por el MCP (vista)", "FALLO", type(exc).__name__))

    try:
        saved = json.loads(fingerprint_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rows.append(("Huella de ACL preexistentes sin cambios", "FALLO", "no hay huella del ensayo"))
        return rows
    ro_dsn, _, _, _ = readonly_credentials(env_file)
    with connect(ro_dsn, connect_timeout=10, application_name=APP_NAME) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            current = compute_fingerprint(cur)
            readable = list(_ro_execute(cur, READABLE_SCOPE_SQL).fetchone())
        conn.rollback()
    changed = fingerprint_diff(saved["huella"], current)
    rows.append(("Huella de ACL preexistentes sin cambios", "OK" if not changed else "FALLO",
                 f"{len(changed)} diferencia(s)" + (f": {', '.join(changed[:5])}" if changed else "")))
    expected = list(saved.get("legibles_modelo_r", []))
    rows.append(("Credencial de Modelo R sin cambios de alcance", "OK" if readable == expected else "FALLO",
                 f"{readable[0]}/{readable[1]} legibles (antes {expected[0]}/{expected[1]})"))
    return rows


# --------------------------------------------------------------------------- CLI

def _psycopg_connect() -> Connect:
    import psycopg

    return psycopg.connect


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai_service.mcp_server.identidad_neon")
    parser.add_argument("orden", choices=("ensayo", "temporal", "rotar", "contingencia", "verificar"))
    args = parser.parse_args(argv)
    try:
        if args.orden == "temporal":
            temporal()
            return 0
        runner = {"ensayo": ensayo, "rotar": rotar, "contingencia": contingencia, "verificar": verificar}[args.orden]
        code = print_rows(args.orden, runner())
        if args.orden in ("rotar", "contingencia") and code == 0:
            code = print_rows("verificar", verificar())  # no hay éxito sin conexión y privilegios confirmados
        return code
    except Fallo as exc:
        print(f"[IDENTIDAD] FALLO: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # nunca el mensaje: puede contener datos de conexión
        print(f"[IDENTIDAD] FALLO: {safe_error(exc)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
