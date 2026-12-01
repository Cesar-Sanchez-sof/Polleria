"""Pruebas negativas de OAuth y del transporte HTTP contra el servidor MCP LOCAL en marcha (MCP-07).

Envía solicitudes que deben rechazarse y muestra ``Prueba | Esperado | Obtenido | OK``. Los tokens se
**falsifican en local** con claves generadas al vuelo (nunca se usa ni se imprime un token real); del emisor
solo se lee el JWKS público, para reutilizar su ``kid`` real y comprobar que la firma ajena se rechaza.
Con audiencia ``https://<host>/mcp`` (perfil público, MCP-08) las solicitudes van por el túnel a esa URL; el
``Host`` falsificado no puede probarse a través de Cloudflare (lo cubre ``verificar_publico``) y se sustituye
por rutas no publicadas y ``/health`` por el túnel.
Uso (con ``python -m ai_service.mcp_server --transport http`` en otra terminal)::

    $env:PYTHONPATH = "src"
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.pruebas_oauth
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from ai_service.mcp_server.auth import discover_jwks_uri
from ai_service.mcp_server.config import McpConfigError, load_http_settings, load_oauth_settings

PROTOCOL = "2026-07-28"


def _request(url: str, *, method: str = "POST", headers: dict[str, str] | None = None, body: bytes | None = None):
    request = urllib.request.Request(url, data=body, method=method,
                                     headers={"User-Agent": "erp-mcp-pruebas-oauth", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 (localhost o túnel https)
            return response.status, dict(response.headers), response.read(20_000)
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code, dict(exc.headers), exc.read(20_000)


def _rpc(bearer: str | None, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": PROTOCOL, "Mcp-Method": "tools/list"}
    if bearer is not None:
        headers["Authorization"] = f"Bearer {bearer}"
    return {**headers, **(extra or {})}


BODY = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": {
    "io.modelcontextprotocol/protocolVersion": PROTOCOL,
    "io.modelcontextprotocol/clientInfo": {"name": "pruebas-oauth", "version": "1"},
    "io.modelcontextprotocol/clientCapabilities": {}}}}).encode()


def run() -> int:
    try:
        http = load_http_settings(os.environ)
        oauth = load_oauth_settings(os.environ, http)
    except McpConfigError as exc:
        print(f"[OAUTH] Configuración inválida: {exc.variable}", file=sys.stderr)
        return 2
    if oauth is None:
        print("[OAUTH] OAuth no configurado en .env.mcp", file=sys.stderr)
        return 2
    public = not oauth.is_local
    base = oauth.resource.removesuffix("/mcp") if public else f"http://localhost:{http.port}"
    url = base + "/mcp"

    jwks = json.loads(urllib.request.urlopen(discover_jwks_uri(oauth.issuer), timeout=10).read())  # noqa: S310
    real_kid = jwks["keys"][0]["kid"]
    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    claims = {"iss": oauth.issuer, "aud": oauth.resource, "sub": "user_01FALSIFICADO", "sid": "session_x",
              "iat": now, "exp": now + 300}

    def forged(**changes) -> str:
        return jwt.encode({**claims, **changes}, foreign, algorithm="RS256", headers={"kid": real_kid})

    rows: list[tuple[str, str, str, bool]] = []

    def case(name: str, expected: int, status: int, extra_ok: bool = True, detail: str = "") -> None:
        rows.append((name, str(expected), f"{status}{detail}", status == expected and extra_ok))

    status, headers, _ = _request(url, headers=_rpc(None), body=BODY)
    challenge = headers.get("WWW-Authenticate") or headers.get("www-authenticate") or ""
    case("Sin token", 401, status, "resource_metadata=" in challenge, " + resource_metadata" if challenge else "")
    status, _, raw = _request(base + "/.well-known/oauth-protected-resource/mcp", method="GET")
    prm = json.loads(raw or b"{}") if status == 200 else {}
    prm_ok = prm.get("resource") == oauth.resource and prm.get("authorization_servers") == [oauth.issuer]
    case("Metadatos RFC 9728 (resource y emisor exactos)", 200, status, prm_ok, " coinciden" if prm_ok else " NO coinciden")
    for name, bearer in (
        ("Token basura", "no-es-un-jwt"),
        ("Firma ajena con kid real del emisor", forged()),
        ("aud genérico del entorno (falsificado)", forged(aud="client_01ENTORNO")),
        ("Token vencido (falsificado)", forged(iat=now - 900, exp=now - 600)),
        ("Token M2M sin sesión (sin sid)", jwt.encode({k: v for k, v in claims.items() if k != "sid"}, foreign,
                                                      algorithm="RS256", headers={"kid": real_kid})),
        ("alg none", jwt.encode(claims, None, algorithm="none")),
        ("HS256 (clave simétrica)", jwt.encode(claims, "x" * 32, algorithm="HS256", headers={"kid": real_kid})),
    ):
        status, _, _ = _request(url, headers=_rpc(bearer), body=BODY)
        case(name, 401, status)
    status, _, _ = _request(url, headers=_rpc(None, {"Origin": "https://evil.example"}), body=BODY)
    case("Origin ajeno", 403, status)
    if public:
        status, _, _ = _request(url, headers=_rpc(None, {"Origin": "http://localhost:6274"}), body=BODY)
        case("Origin local (Inspector)", 403, status)
    else:
        status, _, _ = _request(url, headers=_rpc(None, {"Host": "evil.example"}), body=BODY)
        case("Host ajeno (DNS rebinding)", 421, status)
    status, _, _ = _request(url, method="GET")
    case("GET /mcp", 405, status)
    status, _, _ = _request(base + "/v1/queries", headers=_rpc(None), body=BODY)
    case("Ruta no publicada /v1/queries", 404, status)
    if public:
        for path in ("/health", "/.env", "/docs"):
            status, _, _ = _request(base + path, method="GET")
            case(f"{path} por el túnel", 404, status)
    else:
        status, _, _ = _request(base + "/health", method="GET", headers={"Host": "mcp.ejemplo.com"})
        case("/health con Host público", 404, status)

    width = max(len(r[0]) for r in rows)
    print(f"[OAUTH] {url} | emisor {oauth.issuer} | audiencia {oauth.resource} | fuente {oauth.identity_source}")
    print(f"  {'Prueba'.ljust(width)}  {'Esperado':<8} {'Obtenido':<28} OK")
    for name, expected, got, ok in rows:
        print(f"  {name.ljust(width)}  {expected:<8} {got:<28} {'OK' if ok else 'FALLO'}")
    passed = sum(ok for *_, ok in rows)
    print(f"[OAUTH] {passed}/{len(rows)} rechazos correctos")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(run())
