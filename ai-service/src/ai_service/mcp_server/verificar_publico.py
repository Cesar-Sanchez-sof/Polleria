"""Verificación del perfil público **antes de exponerlo** (MCP-08.4), en proceso y sin abrir ningún puerto.

Construye con la configuración real (``.env.mcp`` + ``.env``) la misma aplicación que serviría
``iniciar_mcp.ps1 -Perfil publico`` y la sondea **dentro del proceso** (``TestClient``, sin sockets de
escucha): ``Host``/``Origin`` exactos, metadatos RFC 9728, audiencia y emisor, rutas, ``/health`` y límites.
Muestra ``Prueba | Esperado | Obtenido | OK``. Los tokens se **falsifican en local** (nunca se usa ni se
imprime un token real); del emisor solo se lee su JWKS público.

Uso (desde ``ai-service/``)::

    $env:PYTHONPATH = "src"
    # con MCP_PUBLIC_ENABLED=1 y MCP_OAUTH_RESOURCE=https://<host>/mcp ya escritos en .env.mcp:
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.verificar_publico
    # ensayo sin tocar .env.mcp (audiencia simulada solo en este proceso):
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.verificar_publico --url https://<host>/mcp
    # además, con el túnel abierto y el MCP DETENIDO: el túnel responde pero no sirve nada (502/530):
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.verificar_publico --comprobar-tunel
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from ai_service.mcp_server.auth import discover_jwks_uri
from ai_service.mcp_server.config import (
    McpConfigError,
    load_http_settings,
    load_oauth_settings,
    load_public_profile,
)
from ai_service.mcp_server.pruebas_oauth import BODY, _rpc

TUNNEL_DOWN = (502, 530)  # origen sin servicio detrás del túnel de Cloudflare


def _port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def _tunnel_status(url: str) -> int:
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "erp-mcp-verificacion"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 (https del túnel)
            return response.status
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai_service.mcp_server.verificar_publico")
    parser.add_argument("--url", help="audiencia https://<host>/mcp simulada solo en este proceso")
    parser.add_argument("--comprobar-tunel", action="store_true",
                        help="con el MCP detenido, comprueba que el túnel responde 502/530 (no sirve nada)")
    args = parser.parse_args(argv)

    env = dict(os.environ)
    if args.url:
        env.update(MCP_PUBLIC_ENABLED="1", MCP_OAUTH_RESOURCE=args.url)
    try:
        http = load_http_settings(env)
        oauth = load_oauth_settings(env, http)
        http = load_public_profile(env, http, oauth)
    except McpConfigError as exc:
        print(f"[PUBLICO] Configuración rechazada ({exc.variable}): {exc}", file=sys.stderr)
        return 2
    if not http.public_host or oauth is None:
        print("[PUBLICO] Perfil público deshabilitado (MCP_PUBLIC_ENABLED=0): nada que verificar.", file=sys.stderr)
        return 2

    rows: list[tuple[str, str, str, bool]] = []

    def case(name: str, expected: str, got: object, ok: bool) -> None:
        rows.append((name, expected, str(got), ok))

    host = http.public_host
    case("Perfil público: Host exacto", host, ",".join(http.allowed_hosts), http.allowed_hosts == (host,))
    case("Fuente de identidad", "vista", oauth.identity_source, oauth.identity_source == "vista")
    case("Escucha (siempre loopback)", "127.0.0.1", http.host, http.host == "127.0.0.1")
    case("Límites globales previos a OAuth", ">0", f"{http.public_max_per_minute}/min,{http.public_max_inflight}",
         http.public_max_per_minute > 0 and http.public_max_inflight > 0)

    if args.comprobar_tunel:
        busy = _port_in_use(http.port)
        case(f"MCP detenido (127.0.0.1:{http.port} libre)", "libre", "OCUPADO" if busy else "libre", not busy)
        if not busy:
            status = _tunnel_status(oauth.resource)
            case("Túnel sin servicio detrás", "502/530", status, status in TUNNEL_DOWN)
    else:
        _probe_in_process(http, oauth, case)

    width = max(len(r[0]) for r in rows)
    print(f"[PUBLICO] audiencia {oauth.resource} | emisor {oauth.issuer} | sin puertos abiertos por esta verificación")
    print(f"  {'Prueba'.ljust(width)}  {'Esperado':<22} {'Obtenido':<34} OK")
    for name, expected, got, ok in rows:
        print(f"  {name.ljust(width)}  {expected:<22} {got[:34]:<34} {'OK' if ok else 'FALLO'}")
    passed = sum(ok for *_, ok in rows)
    print(f"[PUBLICO] {passed}/{len(rows)} comprobaciones correctas")
    return 0 if passed == len(rows) else 1


def _probe_in_process(http, oauth, case) -> None:
    """La aplicación real del perfil público, sondeada en proceso como la vería el túnel (``Host`` público)."""
    from starlette.testclient import TestClient

    from ai_service.mcp_server.__main__ import _oauth_server
    from ai_service.mcp_server.http_app import build_http_app

    app = build_http_app(_oauth_server(oauth), http)  # mismo servidor y capas que iniciar_mcp.ps1 -Perfil publico
    host = http.public_host
    jwks = json.loads(urllib.request.urlopen(discover_jwks_uri(oauth.issuer), timeout=10).read())  # noqa: S310
    real_kid = jwks["keys"][0]["kid"]
    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    claims = {"iss": oauth.issuer, "aud": oauth.resource, "sub": "user_01FALSIFICADO", "sid": "session_x",
              "iat": now, "exp": now + 300}

    def forged(**changes) -> str:
        return jwt.encode({**claims, **changes}, foreign, algorithm="RS256", headers={"kid": real_kid})

    case("Puerta global activa", "sí", "sí" if app.gate else "no", app.gate is not None)
    with TestClient(app, base_url=f"https://{host}", raise_server_exceptions=False) as client:
        def post(bearer=None, extra=None):
            return client.post("/mcp", content=BODY, headers=_rpc(bearer, extra))

        response = post()
        expected_prm = f"https://{host}/.well-known/oauth-protected-resource/mcp"
        challenge = response.headers.get("www-authenticate", "")
        case("Sin token", "401 + metadatos https", f"{response.status_code}",
             response.status_code == 401 and f'resource_metadata="{expected_prm}"' in challenge)
        response = client.get("/.well-known/oauth-protected-resource/mcp")
        prm = response.json() if response.status_code == 200 else {}
        case("Metadatos RFC 9728 exactos", "200 resource+emisor", response.status_code,
             prm.get("resource") == oauth.resource and prm.get("authorization_servers") == [oauth.issuer])
        # Sin la clave del emisor, estos tokens también llevan firma ajena: aquí se comprueba que el servidor real
        # los rechaza; la comparación exacta de aud/iss con firma válida la cubren las pruebas pytest (test_mcp_public).
        for name, bearer in (
            ("Falsificado: aud público", forged()),
            ("Falsificado: aud local", forged(aud=f"http://localhost:{http.port}/mcp")),
            ("Falsificado: otra aud https", forged(aud="https://otro.trycloudflare.com/mcp")),
            ("Falsificado: otro emisor", forged(iss="https://otro-staging.authkit.app")),
            ("Falsificado: sin sid", jwt.encode({k: v for k, v in claims.items() if k != "sid"}, foreign,
                                                algorithm="RS256", headers={"kid": real_kid})),
        ):
            status = post(bearer).status_code
            case(name, "401", status, status == 401)
        for name, extra in (
            ("Host local (localhost:puerto)", {"Host": f"localhost:{http.port}"}),
            ("Host 127.0.0.1:puerto", {"Host": f"127.0.0.1:{http.port}"}),
            ("Host público con :443", {"Host": f"{host}:443"}),
            ("Otro host del túnel", {"Host": "otro.trycloudflare.com"}),
        ):
            status = post(None, extra).status_code
            case(name, "421", status, status == 421)
        for origin in ("https://evil.example", "http://localhost:6274", "null"):
            status = post(None, {"Origin": origin}).status_code
            case(f"Origin {origin}", "403", status, status == 403)
        for path, expected in (("/health", 404), ("/mcp", 405), ("/v1/queries", 404), ("/.env", 404), ("/docs", 404),
                               ("/register", 404)):
            status = client.get(path).status_code
            case(f"GET {path} por el Host público", str(expected), status, status == expected)


if __name__ == "__main__":
    sys.exit(run())
