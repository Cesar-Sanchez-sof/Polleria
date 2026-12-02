"""Identidad ERP de cada solicitud HTTP: ``(iss, sub)`` verificados → usuario real del ERP y sus módulos.

1. El token ya fue verificado (:mod:`.auth`). ``(iss, sub)`` debe estar en el mapa del operador
   (``MCP_IDENTITY_MAP``); el email nunca concede acceso. Cambiar el mapa exige reiniciar el servidor.
2. En **cada** consulta, sin caché, se lee ``public.mcp_identity_v`` en Neon con el rol ``mcp_identity_ro``
   (solo puede leer esa vista; ``deploy/mcp/mcp_identity.sql``) en una transacción de solo lectura. Con la
   fuente ``modelo_r_temporal`` (solo pruebas locales) se usa :data:`BASE_TABLES_QUERY`, la misma proyección.
3. Se exige usuario activo y no bloqueado, rol activo y rol ``ADMIN`` (la misma regla que
   ``assistantRoleFor`` del proxy). Los módulos salen de los ``permisos`` de ``erp_modules_v1.json``:
   coincidencia exacta del código, o todos si el rol es de sistema (más restrictivo que el proxy, nunca más).

Cualquier fallo (mapa, vista, Neon caído, datos inesperados) deniega el acceso; nunca hay un valor por
defecto que lo conceda. Los errores no incluyen la cadena de conexión, el ``sub`` ni datos del usuario.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ai_service.mcp_server.config import MODULES_FILE, SOURCE_MODEL_R_TEMP, SOURCE_VIEW

LOGGER = logging.getLogger("ai_service.mcp.identity")
ERP_ADMIN_ROLE = "ADMIN"
# Diseño definitivo: vista mínima limitada a los pilotos (rol mcp_identity_ro; deploy/mcp/mcp_identity.sql).
QUERY = (
    "SELECT user_active, user_locked, role_name, role_active, role_is_system, permission_codes "
    "FROM public.mcp_identity_v WHERE user_id = %s"
)
# Alternativa TEMPORAL (solo pruebas locales de MCP-07, credencial de Modelo R): la misma proyección que la
# vista, fija y parametrizada; solo columnas de estado, rol y códigos de permiso (nunca password, email,
# username ni failed_attempts), y solo para ids del mapa del operador (segundo parámetro).
BASE_TABLES_QUERY = (
    "SELECT u.active, u.locked, r.name, r.active, r.is_system, "
    "COALESCE(array_agg(p.code ORDER BY p.code) FILTER (WHERE p.code IS NOT NULL), '{}')::text[] "
    "FROM public.app_user u JOIN public.role r ON r.id = u.role_id "
    "LEFT JOIN public.role_permission rp ON rp.role_id = r.id "
    "LEFT JOIN public.permission p ON p.id = rp.permission_id "
    "WHERE u.id = %s AND u.id = ANY(%s) "
    "GROUP BY u.id, u.active, u.locked, r.name, r.active, r.is_system"
)

Connect = Callable[[], Any]  # devuelve una conexión DB-API con .cursor(); inyectable en pruebas


class IdentityDenied(Exception):
    """La identidad no corresponde a un usuario autorizado del ERP. ``code`` es fijo y sin datos."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class IdentityUnavailable(Exception):
    """No se pudo comprobar la identidad (Neon o la vista no responden): se deniega el acceso."""


@dataclass(frozen=True)
class ErpIdentity:
    user_id: int
    modules: tuple[str, ...]


def module_permissions(path: Path = MODULES_FILE) -> dict[str, frozenset[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))["modulos"]
    return {name: frozenset(module["permisos"]) for name, module in data.items()}


def allowed_modules(codes: frozenset[str], is_system: bool, permissions: Mapping[str, frozenset[str]]) -> tuple[str, ...]:
    return tuple(sorted(name for name, needed in permissions.items() if is_system or needed & codes))


STRICT_SSLMODES = frozenset({"require", "verify-ca", "verify-full"})


def psycopg_connect(dsn: str) -> Connect:
    """Conexión de solo lectura. Exige TLS: respeta ``verify-full``/``verify-ca`` del DSN (nunca los rebaja) y
    solo impone ``require`` si el DSN no pide TLS (los argumentos de psycopg prevalecen sobre el DSN)."""

    def connect() -> Any:
        import psycopg  # solo en .venv-mcp y solo con OAuth configurado
        from psycopg.conninfo import conninfo_to_dict

        extra = {} if conninfo_to_dict(dsn).get("sslmode") in STRICT_SSLMODES else {"sslmode": "require"}
        connection = psycopg.connect(dsn, connect_timeout=5, application_name="mcp-identity", **extra)
        connection.read_only = True
        return connection

    return connect


class ErpIdentityResolver:
    def __init__(self, identity_map: Mapping[tuple[str, str], int], connect: Connect,
                 permissions: Mapping[str, frozenset[str]] | None = None, source: str = SOURCE_VIEW) -> None:
        if source not in (SOURCE_VIEW, SOURCE_MODEL_R_TEMP):
            raise ValueError("Fuente de identidad desconocida.")
        self._map = dict(identity_map)
        self._connect = connect
        self._permissions = dict(permissions) if permissions is not None else module_permissions()
        self._source = source
        self._pilots = sorted(set(self._map.values()))

    def resolve(self, issuer: str | None, subject: str | None) -> ErpIdentity:
        user_id = self._map.get((issuer or "", subject or ""))
        if user_id is None:
            LOGGER.warning("Identidad OAuth sin usuario ERP en MCP_IDENTITY_MAP: %s",
                           json.dumps({"iss": issuer, "sub": subject}))  # el operador lo necesita para mapear
            raise IdentityDenied("NOT_MAPPED")
        row = self._read(user_id)
        if row is None:
            raise IdentityDenied("NOT_IN_VIEW")
        try:
            active, locked, role_name, role_active, is_system, codes = row
            codes = frozenset(str(code) for code in (codes or ()))
        except (TypeError, ValueError):
            raise IdentityUnavailable() from None
        if active is not True or locked is not False or role_active is not True:
            raise IdentityDenied("INACTIVE")
        if role_name != ERP_ADMIN_ROLE:
            raise IdentityDenied("ROLE")
        modules = allowed_modules(codes, is_system is True, self._permissions)
        if not modules:
            raise IdentityDenied("NO_MODULES")
        return ErpIdentity(user_id=user_id, modules=modules)

    def _read(self, user_id: int) -> tuple | None:
        try:
            connection = self._connect()
            try:
                with connection.cursor() as cursor:
                    if self._source == SOURCE_MODEL_R_TEMP:
                        cursor.execute(BASE_TABLES_QUERY, (user_id, self._pilots))
                    else:
                        cursor.execute(QUERY, (user_id,))
                    rows = cursor.fetchall()
            finally:
                connection.close()
        except Exception as exc:  # psycopg.Error, red o vista ausente: denegar, sin detalles
            LOGGER.error("Identidad ERP no disponible (%s)", type(exc).__name__)
            raise IdentityUnavailable() from None
        if len(rows) > 1:
            raise IdentityUnavailable()
        return rows[0] if rows else None
