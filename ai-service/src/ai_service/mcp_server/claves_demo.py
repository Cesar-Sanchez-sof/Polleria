"""Claves individuales de demostración: método de autenticación ADICIONAL a WorkOS OAuth (mismo MCP y URL).

- Desactivado por defecto: solo se instala con ``MCP_DEMO_KEYS_ENABLED=1`` (entorno o ``.env.mcp``).
- El cliente envía ``Authorization: Bearer erpmcp_demo_…`` (Claude.ai: «No sign-in» + Request header
  ``authorization``). Cualquier otro Bearer sigue **sin cambios** por el verificador JWKS de WorkOS.
- El almacén (``%LOCALAPPDATA%\\erp-mcp\\claves_demo.json``, fuera del repositorio) guarda solo el SHA-256 de cada
  clave, su identidad de demostración (usuario sintético ≠ pilotos ADMIN), módulos y estado. El valor original
  vive en un archivo propio con ACL solo para el usuario de Windows y nunca se imprime ni se registra.
- El estado (activa/inactiva/caducada/revocada) se relee en cada solicitud y en cada herramienta: activar,
  desactivar o revocar surte efecto sin reiniciar el MCP. Límites por clave (``iss|sub`` propios) y bloqueo
  temporal ante ráfagas de claves incorrectas.

Administración: ``python -m ai_service.mcp_server.claves_demo listar|crear|activar|desactivar|revocar|copiar``.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import logging
import os
import secrets
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger("ai_service.mcp.claves_demo")
DEMO_ISSUER = "urn:erp-mcp:claves-demo"
PREFIX = "erpmcp_demo_"
ENABLED_VAR = "MCP_DEMO_KEYS_ENABLED"
STORE_VAR = "MCP_DEMO_KEYS_FILE"
BASE_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "erp-mcp"
DEFAULT_STORE = BASE_DIR / "claves_demo.json"
MAX_FAILURES, FAILURE_WINDOW_S, LOCKOUT_S = 20, 60.0, 60.0
ID_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789-")
ACTIVE, INACTIVE, REVOKED = "activa", "inactiva", "revocada"


def _now() -> float:
    return time.time()


def _iso(ts: float | None) -> str | None:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds") if ts else None


def digest(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DemoKey:
    id: str
    etiqueta: str
    usuario_erp: int
    modulos: tuple[str, ...]
    sha256: str
    estado: str
    ttl_horas: float | None
    activada_en: float | None
    expira_en: float | None
    creada_en: float

    def efectivo(self, now: float) -> str:
        if self.estado == REVOKED or not self.sha256:
            return REVOKED
        if self.estado != ACTIVE:
            return INACTIVE
        if self.expira_en is not None and now >= self.expira_en:
            return "caducada"
        return ACTIVE

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "DemoKey":
        return DemoKey(id=str(d["id"]), etiqueta=str(d.get("etiqueta", "")), usuario_erp=int(d["usuario_erp"]),
                       modulos=tuple(d.get("modulos") or ()), sha256=str(d.get("sha256") or ""),
                       estado=str(d.get("estado", INACTIVE)), ttl_horas=d.get("ttl_horas"),
                       activada_en=d.get("activada_en"), expira_en=d.get("expira_en"), creada_en=float(d["creada_en"]))


class DemoKeyStore:
    """Lectura del almacén con caché por fecha de modificación (los cambios del operador se ven al instante)."""

    def __init__(self, path: Path = DEFAULT_STORE, clock=_now) -> None:
        self.path, self._clock = Path(path), clock
        self._cache: tuple[float, dict[str, DemoKey]] | None = None
        self._lock = threading.Lock()

    def keys(self) -> dict[str, DemoKey]:
        with self._lock:
            try:
                mtime = self.path.stat().st_mtime
            except OSError:
                return {}
            if self._cache and self._cache[0] == mtime:
                return self._cache[1]
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                keys = {d["id"]: DemoKey.from_dict(d) for d in data.get("claves", [])}
            except (OSError, ValueError, KeyError, TypeError):
                LOGGER.error("Almacén de claves demo ilegible: se deniegan todas las claves")
                return {}
            self._cache = (mtime, keys)
            return keys

    def match(self, token: str) -> DemoKey | None:
        """Clave cuyo hash coincide (comparación en tiempo constante), solo si está activa y vigente."""
        h, found = digest(token), None
        for key in self.keys().values():
            if key.sha256 and hmac.compare_digest(key.sha256, h):
                found = key
        return found if found and found.efectivo(self._clock()) == ACTIVE else None

    def active(self, key_id: str) -> DemoKey | None:
        key = self.keys().get(key_id)
        return key if key and key.efectivo(self._clock()) == ACTIVE else None


class DemoAwareVerifier:
    """``TokenVerifier``: Bearer con prefijo de clave demo → almacén; cualquier otro → verificador OAuth intacto."""

    def __init__(self, oauth_verifier: Any, store: DemoKeyStore, resource: str, clock=_now) -> None:
        self._oauth, self._store, self._resource, self._clock = oauth_verifier, store, resource, clock
        self._failures: deque[float] = deque()
        self._locked_until = 0.0
        self._lock = threading.Lock()

    async def verify_token(self, token: str):
        if not isinstance(token, str) or not token.startswith(PREFIX):
            return await self._oauth.verify_token(token)  # WorkOS OAuth: exactamente como antes
        return self._verify_demo(token)

    def _verify_demo(self, token: str):
        from mcp.server.auth.provider import AccessToken

        now = self._clock()
        with self._lock:
            if now < self._locked_until:
                LOGGER.warning("Clave demo rechazada: bloqueo temporal por intentos fallidos")
                return None
        key = self._store.match(token) if len(token) <= 200 else None
        if key is None:
            with self._lock:
                self._failures.append(now)
                while self._failures and now - self._failures[0] > FAILURE_WINDOW_S:
                    self._failures.popleft()
                if len(self._failures) >= MAX_FAILURES:
                    self._locked_until = now + LOCKOUT_S
                    self._failures.clear()
                    LOGGER.warning("Claves demo bloqueadas %.0f s tras %d intentos fallidos", LOCKOUT_S, MAX_FAILURES)
            LOGGER.warning("Clave demo rechazada: incorrecta, inactiva, caducada o revocada")  # nunca el valor
            return None
        expires = int(min(key.expira_en or now + 300, now + 300))  # vida corta: se revalida cada 5 min como mucho
        return AccessToken(token=f"clave-demo:{key.id}", client_id="clave-demo", scopes=[], expires_at=expires,
                           resource=self._resource, subject=f"demo:{key.id}", claims={"iss": DEMO_ISSUER})


class DemoAwareResolver:
    """Identidad: claves demo → su identidad de demostración (revalidada); OAuth → resolutor Neon intacto."""

    def __init__(self, oauth_resolver: Any, store: DemoKeyStore, known_modules: frozenset[str]) -> None:
        self._oauth, self._store, self._known = oauth_resolver, store, known_modules

    def resolve(self, issuer: str | None, subject: str | None):
        from ai_service.mcp_server.erp_identity import ErpIdentity, IdentityDenied

        if issuer != DEMO_ISSUER:
            return self._oauth.resolve(issuer, subject)
        key = self._store.active((subject or "").removeprefix("demo:"))
        if key is None:
            raise IdentityDenied("DEMO_KEY_INACTIVE")
        modules = tuple(sorted(m for m in key.modulos if m in self._known))
        if not modules:
            raise IdentityDenied("NO_MODULES")
        return ErpIdentity(user_id=key.usuario_erp, modules=modules)


def demo_enabled(env: dict[str, str], operator_dotenv: Path) -> bool:
    from ai_service.mcp_server.config import dotenv_value

    raw = env.get(ENABLED_VAR) if env.get(ENABLED_VAR) is not None else dotenv_value(operator_dotenv, ENABLED_VAR)
    return (raw or "").strip() == "1"


def store_path(env: dict[str, str]) -> Path:
    return Path(env[STORE_VAR]) if env.get(STORE_VAR) else DEFAULT_STORE


def check_store(store: DemoKeyStore, pilot_ids: set[int], allowed_ids: set[str], known: frozenset[str]) -> list[str]:
    """Errores que impiden arrancar: identidades demo que reutilicen pilotos (ADMIN) o módulos desconocidos."""
    errors = []
    for key in store.keys().values():
        if key.usuario_erp in pilot_ids:
            errors.append(f"la clave '{key.id}' reutiliza un usuario piloto de MCP_IDENTITY_MAP")
        if not key.modulos or any(m not in known for m in key.modulos):
            errors.append(f"la clave '{key.id}' tiene módulos vacíos o desconocidos")
        if key.efectivo(_now()) != REVOKED and str(key.usuario_erp) not in allowed_ids:
            errors.append(f"el usuario de la clave '{key.id}' no está en AI_MCP_ALLOWED_USER_IDS")
    return errors


# --------------------------------------------------------------------------- administración (CLI)
def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"version": 1, "claves": []}


def _save(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _restrict(path: Path) -> None:
    """ACL solo para el usuario actual (sin herencia), como el token del túnel."""
    if os.name == "nt":
        user = os.environ.get("USERNAME", "")
        subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"{user}:F"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def secret_path(store: Path, key_id: str) -> Path:
    return store.parent / "claves_demo" / f"{key_id}.clave"


def _find(data: dict[str, Any], key_id: str) -> dict[str, Any]:
    for d in data["claves"]:
        if d["id"] == key_id:
            return d
    raise SystemExit(f"No existe la clave '{key_id}'.")


def cmd_crear(path: Path, a) -> None:
    from ai_service.mcp_server.erp_identity import module_permissions

    if not set(a.id) <= ID_CHARS or not 2 <= len(a.id) <= 32:
        raise SystemExit("El id solo admite a-z, 0-9 y '-' (2-32).")
    data = _load(path)
    if any(d["id"] == a.id for d in data["claves"]):
        raise SystemExit(f"Ya existe la clave '{a.id}': no se regenera.")
    modules = [m.strip() for m in a.modulos.split(",") if m.strip()]
    if not modules or any(m not in module_permissions() for m in modules):
        raise SystemExit("Módulos vacíos o desconocidos.")
    secret = PREFIX + secrets.token_urlsafe(32)  # 256 bits
    target = secret_path(path, a.id)
    target.parent.mkdir(parents=True, exist_ok=True)
    _restrict(target.parent)
    with open(target, "x", encoding="utf-8") as fh:  # nunca sobrescribe
        fh.write(secret)
    _restrict(target)
    now = _now()
    record = {"id": a.id, "etiqueta": a.etiqueta, "usuario_erp": a.usuario_erp, "modulos": modules,
              "sha256": digest(secret), "estado": INACTIVE, "ttl_horas": a.ttl_horas, "activada_en": None,
              "expira_en": None, "creada_en": now}
    if a.activa:
        record.update(estado=ACTIVE, activada_en=now, expira_en=now + a.ttl_horas * 3600 if a.ttl_horas else None)
    data["claves"].append(record)
    _save(path, data)
    _restrict(path)
    del secret
    print(f"[CLAVES] creada '{a.id}' ({record['estado']}); valor guardado solo en {target} (no se muestra).")


def cmd_estado(path: Path, a, estado: str) -> None:
    data = _load(path)
    d = _find(data, a.id)
    if d["estado"] == REVOKED or not d.get("sha256"):
        raise SystemExit(f"'{a.id}' está revocada: no puede cambiar de estado.")
    now = _now()
    if estado == ACTIVE:
        ttl = a.ttl_horas if getattr(a, "ttl_horas", None) else d.get("ttl_horas")
        d.update(estado=ACTIVE, activada_en=now, expira_en=now + ttl * 3600 if ttl else None, ttl_horas=ttl)
    else:
        d.update(estado=INACTIVE)
    _save(path, data)
    print(f"[CLAVES] '{a.id}' → {estado}" + (f" hasta {_iso(d['expira_en'])}" if estado == ACTIVE and d["expira_en"] else ""))


def cmd_revocar(path: Path, a) -> None:
    data = _load(path)
    d = _find(data, a.id)
    d.update(estado=REVOKED, sha256="", revocada_en=_now())
    _save(path, data)
    target = secret_path(path, a.id)
    if target.exists():
        target.unlink()
    print(f"[CLAVES] '{a.id}' revocada definitivamente (hash eliminado y valor borrado).")


def cmd_listar(path: Path) -> None:
    keys = DemoKeyStore(path).keys()
    print(f"[CLAVES] almacén {path} | {len(keys)} clave(s) | valores nunca mostrados")
    print(f"  {'id':<12}{'etiqueta':<26}{'usuario':>8}  {'estado':<10}{'expira (UTC)':<27}{'módulos':<32}{'archivo'}")
    for k in keys.values():
        print(f"  {k.id:<12}{k.etiqueta[:25]:<26}{k.usuario_erp:>8}  {k.efectivo(_now()):<10}{_iso(k.expira_en) or '-':<27}"
              f"{','.join(k.modulos)[:31]:<32}{'sí' if secret_path(path, k.id).exists() else 'no'}")


def cmd_copiar(path: Path, a) -> None:
    target = secret_path(path, a.id)
    if not target.exists():
        raise SystemExit(f"No hay valor guardado para '{a.id}'.")
    value = "Bearer " + target.read_text(encoding="utf-8").strip()  # Claude.ai envía el valor tal cual (sin esquema)
    subprocess.run(["clip.exe"], input=value.encode("utf-16-le"), check=True)
    del value
    print(f"[CLAVES] 'Bearer <clave de {a.id}>' copiado al portapapeles (no se muestra). "
          "Pégalo en el valor del encabezado 'authorization' y luego copia otra cosa.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="claves_demo")
    ap.add_argument("--almacen", type=Path, default=store_path(dict(os.environ)))
    sub = ap.add_subparsers(dest="accion", required=True)
    c = sub.add_parser("crear")
    c.add_argument("--id", required=True)
    c.add_argument("--etiqueta", required=True)
    c.add_argument("--usuario-erp", type=int, required=True)
    c.add_argument("--modulos", required=True)
    c.add_argument("--ttl-horas", type=float, default=24.0)
    c.add_argument("--activa", action="store_true")
    for name in ("activar", "desactivar", "revocar", "copiar"):
        p = sub.add_parser(name)
        p.add_argument("--id", required=True)
        if name == "activar":
            p.add_argument("--ttl-horas", type=float, default=None)
    sub.add_parser("listar")
    a = ap.parse_args(argv)
    path = a.almacen
    if a.accion == "crear":
        cmd_crear(path, a)
    elif a.accion == "activar":
        cmd_estado(path, a, ACTIVE)
    elif a.accion == "desactivar":
        cmd_estado(path, a, INACTIVE)
    elif a.accion == "revocar":
        cmd_revocar(path, a)
    elif a.accion == "copiar":
        cmd_copiar(path, a)
    else:
        cmd_listar(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
