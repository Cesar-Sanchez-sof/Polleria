"""Verificación OAuth del transporte HTTP: el servidor MCP como *resource server* (MCP 2026-07-28).

:class:`JwksTokenVerifier` implementa ``TokenVerifier`` del SDK y acepta un access token solo si:

- es un JWT de tamaño razonable con cabecera ``alg=RS256`` y un ``kid`` publicado en el JWKS del emisor;
- la firma es válida y ``iss`` es **exactamente** el emisor configurado;
- ``aud`` es **exactamente** la URL canónica de este servidor (``MCP_OAUTH_RESOURCE``), sola o como lista
  de un elemento: nunca el ``aud`` genérico del entorno ni varias audiencias;
- ``exp``, ``iat`` y ``sub`` están presentes y vigentes (tolerancia de reloj de 30 s);
- representa la **sesión de un usuario**: ``sid`` presente y sin ``act`` (delegación/agente), y ``sub``
  distinto del cliente. Los tokens de aplicación, M2M (``client_credentials``) o de agente se rechazan.

Cualquier fallo, incluido un JWKS inaccesible, devuelve ``None`` y el SDK responde 401 con
``WWW-Authenticate`` (nunca se concede acceso por defecto). El registro solo guarda el motivo y, si la firma
es válida, ``iss``/``sub``/``client_id``; nunca el token. El token del cliente no sale de este proceso:
FastAPI recibe la aserción P-9 propia del MCP.
"""

from __future__ import annotations

import json
import logging
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import anyio
import jwt
from mcp.server.auth.provider import AccessToken

from ai_service.mcp_server.config import OAuthSettings

LOGGER = logging.getLogger("ai_service.mcp.auth")
ALGORITHM = "RS256"
MAX_TOKEN_CHARS = 4096
LEEWAY_S = 30
REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub"]

KeyResolver = Callable[[str], Any]  # token → clave pública (lanza si el kid no está en el JWKS)


class OAuthConfigError(Exception):
    """Metadatos del emisor inaccesibles o incoherentes: el modo HTTP con OAuth no arranca."""


def discover_jwks_uri(issuer: str, timeout: float = 10) -> str:
    """Lee los metadatos RFC 8414 del emisor y exige ``issuer`` idéntico y ``jwks_uri`` en su mismo host."""
    url = f"{issuer}/.well-known/oauth-authorization-server"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310 (https validado en config)
            metadata = json.loads(response.read(200_000))
    except (OSError, ValueError) as exc:
        raise OAuthConfigError(f"No se pudieron leer los metadatos del emisor ({type(exc).__name__}).") from None
    jwks_uri = metadata.get("jwks_uri") if isinstance(metadata, dict) else None
    if metadata.get("issuer") != issuer or not isinstance(jwks_uri, str):
        raise OAuthConfigError("Los metadatos del emisor no coinciden con MCP_OAUTH_ISSUER.")
    if urlsplit(jwks_uri).scheme != "https" or urlsplit(jwks_uri).netloc != urlsplit(issuer).netloc:
        raise OAuthConfigError("jwks_uri debe ser https y estar en el mismo host que el emisor.")
    return jwks_uri


def jwks_key_resolver(jwks_uri: str) -> KeyResolver:
    client = jwt.PyJWKClient(jwks_uri, cache_jwk_set=True, lifespan=600, timeout=5)
    return lambda token: client.get_signing_key_from_jwt(token).key


class JwksTokenVerifier:
    def __init__(self, settings: OAuthSettings, key_resolver: KeyResolver) -> None:
        self._issuer = settings.issuer
        self._resource = settings.resource
        self._key_for = key_resolver

    async def verify_token(self, token: str) -> AccessToken | None:
        return await anyio.to_thread.run_sync(self._verify, token)  # el JWKS puede requerir red

    def _reject(self, reason: str, claims: dict[str, Any] | None = None) -> None:
        context = {k: claims.get(k) for k in ("iss", "sub", "client_id")} if claims else {}
        LOGGER.warning("Token rechazado: %s %s", reason, json.dumps(context, ensure_ascii=False) if context else "")
        return None

    def _verify(self, token: str) -> AccessToken | None:
        if not isinstance(token, str) or not token or len(token) > MAX_TOKEN_CHARS or token.count(".") != 2:
            return self._reject("formato")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            return self._reject("cabecera")
        if header.get("alg") != ALGORITHM or not header.get("kid"):
            return self._reject("algoritmo o kid")
        try:
            key = self._key_for(token)
        except Exception:  # kid desconocido o JWKS inaccesible: nunca se concede acceso
            return self._reject("clave no disponible")
        try:
            claims = jwt.decode(
                token, key, algorithms=[ALGORITHM], issuer=self._issuer, audience=self._resource, leeway=LEEWAY_S,
                options={"require": REQUIRED_CLAIMS, "verify_signature": True},
            )
        except jwt.ExpiredSignatureError:
            return self._reject("vencido")
        except jwt.PyJWTError as exc:
            return self._reject(type(exc).__name__)

        audience = claims.get("aud")
        if audience != self._resource and audience != [self._resource]:
            return self._reject("audiencia no exacta", claims)
        subject, client_id = claims.get("sub"), claims.get("client_id") or claims.get("azp")
        if not isinstance(subject, str) or not subject:
            return self._reject("sub", claims)
        if not claims.get("sid") or "act" in claims or (client_id is not None and subject == client_id):
            return self._reject("no es una sesión de usuario", claims)

        scope = claims.get("scope")
        return AccessToken(
            token=token,
            client_id=str(client_id or ""),
            scopes=scope.split() if isinstance(scope, str) else [],
            expires_at=int(claims["exp"]),
            resource=self._resource,
            subject=subject,
            claims={"iss": claims["iss"]},
        )
