"""Configuración del agente Gemini (se activa con su clave; falla de forma segura).

Variables (del entorno o, si faltan, de ``agents-service/.env``; nunca ``DATABASE_URL``):

- ``GEMINI_API_KEY``: clave de la API de Gemini. **Activa el agente**: sin ella no se lee ninguna otra variable y la
  ruta no existe; con ella, el resto de la configuración es obligatoria y una clave mal formada impide arrancar.
- ``DATABASE_URL_READONLY``: conexión del rol ``ai_readonly`` (solo ``SELECT``); distinta de ``DATABASE_URL``.
- ``AI_ASSISTANT_IDENTITY_KEY`` (P-9) es obligatoria: sin identidad firmada del ERP no hay agente.
- ``AI_GEMINI_SQL_TIMEOUT_S`` (1–40, por defecto 20): espera máxima a Gemini.

Groq usa el mismo agente con ``GROQ_API_KEY`` (la activa) y ``AI_GROQ_SQL_TIMEOUT_S``; comparte
``DATABASE_URL_READONLY`` y ``AI_ASSISTANT_IDENTITY_KEY``. El modelo lo elige el ERP y llega en la identidad firmada.

Ningún mensaje de error ni ``repr`` incluye valores de estas variables.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

GEMINI_KEY_VAR = "GEMINI_API_KEY"
GEMINI_TIMEOUT_VAR = "AI_GEMINI_SQL_TIMEOUT_S"
READONLY_DSN_VAR = "DATABASE_URL_READONLY"
IDENTITY_KEY_VAR = "AI_ASSISTANT_IDENTITY_KEY"
GROQ_KEY_VAR = "GROQ_API_KEY"
GROQ_TIMEOUT_VAR = "AI_GROQ_SQL_TIMEOUT_S"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_TIMEOUT_S = 20
MAX_TIMEOUT_S = 40
_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]{20,200}$")
_DSN_SCHEMES = ("postgresql://", "postgres://")


class GeminiSqlConfigError(Exception):
    """Configuración inválida o insegura del agente. Nunca incluye valores secretos."""


@dataclass(frozen=True)
class GeminiSqlSettings:
    api_key: str = field(repr=False)
    readonly_dsn: str = field(repr=False)
    model: str = DEFAULT_GEMINI_MODEL
    timeout_s: int = DEFAULT_TIMEOUT_S

    def __repr__(self) -> str:
        return f"GeminiSqlSettings(api_key='***', readonly_dsn='***', model={self.model!r}, timeout_s={self.timeout_s})"


def load_gemini_sql_settings(
    env: Mapping[str, str], from_file: Mapping[str, str], *, identity_key_configured: bool
) -> GeminiSqlSettings | None:
    """``None`` si no hay ``GEMINI_API_KEY``; error si el agente se activa con una configuración insegura."""

    def read(name: str) -> str:
        return env.get(name, "").strip() or from_file.get(name, "").strip()

    api_key = read(GEMINI_KEY_VAR)
    if not api_key:
        return None
    if not identity_key_configured:
        raise GeminiSqlConfigError(f"{GEMINI_KEY_VAR} exige {IDENTITY_KEY_VAR} (P-9).")
    if not _KEY_RE.match(api_key):
        raise GeminiSqlConfigError(f"{GEMINI_KEY_VAR} falta o no tiene un formato válido.")
    dsn = read(READONLY_DSN_VAR)
    if not dsn.startswith(_DSN_SCHEMES):
        raise GeminiSqlConfigError(f"{READONLY_DSN_VAR} falta o no es una conexión PostgreSQL válida.")
    write_dsn = env.get("DATABASE_URL", "").strip()
    if write_dsn and write_dsn == dsn:
        raise GeminiSqlConfigError(f"{READONLY_DSN_VAR} debe ser distinta de la conexión del ERP.")
    timeout_text = env.get(GEMINI_TIMEOUT_VAR, "").strip() or str(DEFAULT_TIMEOUT_S)
    if not timeout_text.isdigit() or not 1 <= int(timeout_text) <= MAX_TIMEOUT_S:
        raise GeminiSqlConfigError(f"{GEMINI_TIMEOUT_VAR} debe estar entre 1 y {MAX_TIMEOUT_S}.")
    return GeminiSqlSettings(api_key=api_key, readonly_dsn=dsn, model=DEFAULT_GEMINI_MODEL, timeout_s=int(timeout_text))


@dataclass(frozen=True)
class GroqSqlSettings:
    api_key: str = field(repr=False)
    readonly_dsn: str = field(repr=False)
    model: str = DEFAULT_GROQ_MODEL
    timeout_s: int = DEFAULT_TIMEOUT_S

    def __repr__(self) -> str:
        return f"GroqSqlSettings(api_key='***', readonly_dsn='***', model={self.model!r}, timeout_s={self.timeout_s})"


def load_groq_sql_settings(
    env: Mapping[str, str], from_file: Mapping[str, str], *, identity_key_configured: bool
) -> GroqSqlSettings | None:
    """Igual que Gemini: ``None`` si no hay ``GROQ_API_KEY``; error si el agente se activa con configuración insegura."""

    def read(name: str) -> str:
        return env.get(name, "").strip() or from_file.get(name, "").strip()

    api_key = read(GROQ_KEY_VAR)
    if not api_key:
        return None
    if not identity_key_configured:
        raise GeminiSqlConfigError(f"{GROQ_KEY_VAR} exige {IDENTITY_KEY_VAR} (P-9).")
    if not _KEY_RE.match(api_key):
        raise GeminiSqlConfigError(f"{GROQ_KEY_VAR} falta o no tiene un formato válido.")
    dsn = read(READONLY_DSN_VAR)
    if not dsn.startswith(_DSN_SCHEMES):
        raise GeminiSqlConfigError(f"{READONLY_DSN_VAR} falta o no es una conexión PostgreSQL válida.")
    write_dsn = env.get("DATABASE_URL", "").strip()
    if write_dsn and write_dsn == dsn:
        raise GeminiSqlConfigError(f"{READONLY_DSN_VAR} debe ser distinta de la conexión del ERP.")
    timeout_text = env.get(GROQ_TIMEOUT_VAR, "").strip() or str(DEFAULT_TIMEOUT_S)
    if not timeout_text.isdigit() or not 1 <= int(timeout_text) <= MAX_TIMEOUT_S:
        raise GeminiSqlConfigError(f"{GROQ_TIMEOUT_VAR} debe estar entre 1 y {MAX_TIMEOUT_S}.")
    return GroqSqlSettings(api_key=api_key, readonly_dsn=dsn, model=DEFAULT_GROQ_MODEL, timeout_s=int(timeout_text))
