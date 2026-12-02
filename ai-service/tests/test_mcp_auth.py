"""OAuth del transporte HTTP del MCP: verificador JWKS, identidad ERP y flujo HTTP completo, sin red.

Se ejecutan con ``ai-service/.venv-mcp``; en el ``.venv`` de Modelo R se omiten. El emisor se simula con
claves RSA locales (el JWKS es un diccionario ``kid → clave pública``), Neon con una conexión falsa y
FastAPI con un transporte inyectado.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from unittest import mock

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")

import anyio  # noqa: E402
import jwt  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
from mcp.server.auth.settings import AuthSettings  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

from guards import GuardedTestCase  # noqa: E402

from ai_service.mcp_server.__main__ import run_http  # noqa: E402
from ai_service.mcp_server.auth import JwksTokenVerifier  # noqa: E402
from ai_service.mcp_server.backend import ErpBackend  # noqa: E402
from ai_service.mcp_server.config import HttpSettings, McpConfigError, McpSettings, OAuthSettings, load_oauth_settings  # noqa: E402
from ai_service.mcp_server.erp_identity import (  # noqa: E402
    BASE_TABLES_QUERY,
    ErpIdentityResolver,
    IdentityDenied,
    IdentityUnavailable,
    module_permissions,
)
from ai_service.mcp_server.http_app import build_http_app  # noqa: E402
from ai_service.mcp_server.limits import QueryLimiter  # noqa: E402
from ai_service.mcp_server.server import build_server, oauth_identity  # noqa: E402

ISSUER = "https://pruebas-staging.authkit.app"
RESOURCE = "http://localhost:8100/mcp"
SUB = "user_01PRUEBA"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWKS = {"k1": KEY.public_key()}
MISSING = Path(tempfile.gettempdir()) / "mcp-no-existe" / ".env"


def key_resolver(token: str):
    kid = jwt.get_unverified_header(token).get("kid")
    if kid not in JWKS:
        raise jwt.PyJWKClientError("kid desconocido")
    return JWKS[kid]


def token(*, key=KEY, kid="k1", alg="RS256", drop=(), **overrides) -> str:
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": RESOURCE, "sub": SUB, "sid": "session_01X", "client_id": "client_01MCP",
              "iat": now, "exp": now + 300}
    claims.update(overrides)
    for name in drop:
        claims.pop(name, None)
    if alg == "HS256":
        return jwt.encode(claims, "secreto-simetrico-de-prueba-32-bytes!", algorithm="HS256", headers={"kid": kid})
    return jwt.encode(claims, key, algorithm=alg, headers={"kid": kid})


def oauth_settings(**overrides) -> OAuthSettings:
    values = dict(issuer=ISSUER, resource=RESOURCE, identity_map={(ISSUER, SUB): 1},
                  identity_dsn="postgresql://mcp_identity_ro@ejemplo/neondb?sslmode=require")
    values.update(overrides)
    return OAuthSettings(**values)


def isolated_oauth_loader():
    """``run_http`` sin leer los ``.env``/``.env.mcp`` reales del operador (aislamiento de las pruebas)."""
    import contextlib

    import ai_service.mcp_server.__main__ as main_module
    from ai_service.mcp_server.config import load_public_profile

    real, real_public = load_oauth_settings, load_public_profile
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(main_module, "load_oauth_settings",
                                          lambda env, http: real(env, http, operator_dotenv=MISSING, service_dotenv=MISSING)))
    stack.enter_context(mock.patch.object(main_module, "load_public_profile", lambda env, http, oauth: real_public(
        env, http, oauth, operator_dotenv=MISSING, service_dotenv=MISSING)))
    return stack


def verify(raw: str):
    return anyio.run(JwksTokenVerifier(oauth_settings(), key_resolver).verify_token, raw)


class FakeCursor:
    def __init__(self, rows, error=None, calls=None):
        self.rows, self.error, self.calls = rows, error, calls

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, query, params):
        if self.error:
            raise self.error
        self.calls.append((query, params))

    def fetchall(self):
        return self.rows


class FakeNeon:
    """Conexión falsa a la vista ``mcp_identity_v``: filas por ``user_id``."""

    def __init__(self, rows: dict[int, tuple] | None = None, error: Exception | None = None):
        self.rows, self.error, self.calls, self.closed = rows or {}, error, [], 0

    def __call__(self):
        neon = self

        class Connection:
            def cursor(self):
                return _Cursor()

            def close(self):
                neon.closed += 1

        class _Cursor(FakeCursor):
            def __init__(self):
                super().__init__(None, neon.error, neon.calls)

            def fetchall(self):
                user_id = neon.calls[-1][1][0]
                return [neon.rows[user_id]] if user_id in neon.rows else []

        return Connection()


ADMIN = (True, False, "ADMIN", True, True, [])


class VerifierTests(GuardedTestCase):
    def test_valid_user_token(self):
        access = verify(token())
        self.assertEqual((access.subject, access.resource, access.claims), (SUB, RESOURCE, {"iss": ISSUER}))
        self.assertEqual(verify(token(aud=[RESOURCE])).subject, SUB)

    def test_rejected_tokens(self):
        now = int(time.time())
        cases = {
            "firma de otra clave con el mismo kid": token(key=OTHER_KEY),
            "kid desconocido": token(kid="otro"),
            "HS256": token(alg="HS256"),
            "otro emisor": token(iss="https://otro.authkit.app"),
            "aud genérico del entorno": token(aud="client_01ENTORNO"),
            "aud de otro recurso": token(aud="http://127.0.0.1:8100/mcp"),
            "aud múltiple": token(aud=[RESOURCE, "https://otra-api"]),
            "vencido": token(iat=now - 900, exp=now - 600),
            "sin exp": token(drop=("exp",)),
            "sin iat": token(drop=("iat",)),
            "sin sub": token(drop=("sub",)),
            "M2M sin sesión (sid)": token(drop=("sid",)),
            "delegación / agente (act)": token(act={"sub": "agent_01"}),
            "aplicación: sub == client_id": token(sub="client_01MCP"),
            "basura": "a.b.c",
            "vacío": "",
            "demasiado largo": "x" * 5000,
        }
        unsigned = jwt.encode({"iss": ISSUER, "aud": RESOURCE, "sub": SUB, "sid": "s", "iat": now, "exp": now + 60},
                              None, algorithm="none")
        cases["alg none"] = unsigned
        for name, raw in cases.items():
            with self.subTest(name):
                self.assertIsNone(verify(raw))

    def test_unavailable_jwks_denies(self):
        def broken(_token):
            raise OSError("sin red")

        self.assertIsNone(anyio.run(JwksTokenVerifier(oauth_settings(), broken).verify_token, token()))

    def test_logs_never_contain_the_token(self):
        raw = token(aud="client_01ENTORNO")
        with self.assertLogs("ai_service.mcp.auth", level="WARNING") as logs:
            verify(raw)
        self.assertNotIn(raw, "\n".join(logs.output))
        self.assertNotIn(raw.split(".")[2], "\n".join(logs.output))


class IdentityTests(GuardedTestCase):
    def resolver(self, neon: FakeNeon, identity_map=None) -> ErpIdentityResolver:
        return ErpIdentityResolver(identity_map or {(ISSUER, SUB): 1}, neon)

    def test_admin_user_gets_modules(self):
        neon = FakeNeon({1: ADMIN})
        identity = self.resolver(neon).resolve(ISSUER, SUB)
        self.assertEqual(identity.user_id, 1)
        self.assertEqual(set(identity.modules), set(module_permissions()))  # rol de sistema: todos
        self.assertEqual(neon.calls[0][1], (1,))
        self.assertIn("mcp_identity_v", neon.calls[0][0])
        self.assertEqual(neon.closed, 1)

    def test_modules_follow_real_permissions(self):
        neon = FakeNeon({1: (True, False, "ADMIN", True, False, ["caja.ver"])})
        self.assertEqual(self.resolver(neon).resolve(ISSUER, SUB).modules, ("caja", "ventas"))

    def test_denied_identities(self):
        cases = {
            "sub sin mapear": (FakeNeon({1: ADMIN}), ISSUER, "user_01OTRO", "NOT_MAPPED"),
            "mismo sub, otro emisor": (FakeNeon({1: ADMIN}), "https://otro.authkit.app", SUB, "NOT_MAPPED"),
            "fuera de la vista": (FakeNeon({}), ISSUER, SUB, "NOT_IN_VIEW"),
            "usuario inactivo": (FakeNeon({1: (False, False, "ADMIN", True, True, [])}), ISSUER, SUB, "INACTIVE"),
            "usuario bloqueado": (FakeNeon({1: (True, True, "ADMIN", True, True, [])}), ISSUER, SUB, "INACTIVE"),
            "rol inactivo": (FakeNeon({1: (True, False, "ADMIN", False, True, [])}), ISSUER, SUB, "INACTIVE"),
            "rol distinto de ADMIN": (FakeNeon({1: (True, False, "MOZO", True, False, ["caja.ver"])}), ISSUER, SUB, "ROLE"),
            "sin permisos de consulta": (FakeNeon({1: (True, False, "ADMIN", True, False, ["usuarios.ver"])}), ISSUER, SUB,
                                         "NO_MODULES"),
            "nulos en la vista": (FakeNeon({1: (None, None, "ADMIN", None, None, [])}), ISSUER, SUB, "INACTIVE"),
        }
        for name, (neon, issuer, subject, code) in cases.items():
            with self.subTest(name), self.assertRaises(IdentityDenied) as raised:
                self.resolver(neon).resolve(issuer, subject)
            self.assertEqual(raised.exception.code, code)

    def test_neon_failure_denies(self):
        with self.assertRaises(IdentityUnavailable):
            self.resolver(FakeNeon(error=OSError("Neon caído"))).resolve(ISSUER, SUB)


class OAuthConfigTests(GuardedTestCase):
    def load(self, env):
        return load_oauth_settings(env, HttpSettings(), operator_dotenv=MISSING, service_dotenv=MISSING)

    def full_env(self, **overrides):
        env = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": RESOURCE, "MCP_IDENTITY_MAP": f"{SUB}=1",
               "MCP_IDENTITY_DSN": "postgresql://mcp_identity_ro:x@ejemplo/neondb?sslmode=require"}
        env.update(overrides)
        return env

    def test_absent_means_disabled_and_full_loads(self):
        self.assertIsNone(self.load({}))
        loaded = self.load(self.full_env())
        self.assertEqual(loaded.identity_map, {(ISSUER, SUB): 1})
        self.assertTrue(loaded.is_local)
        self.assertNotIn("mcp_identity_ro:x", repr(loaded))

    def test_invalid_configurations(self):
        cases = [
            {"MCP_IDENTITY_DSN": ""}, {"MCP_OAUTH_ISSUER": "http://pruebas.authkit.app"},
            {"MCP_OAUTH_ISSUER": ISSUER + "/"}, {"MCP_OAUTH_RESOURCE": "http://127.0.0.1:8100/mcp"},
            {"MCP_OAUTH_RESOURCE": "http://localhost:9999/mcp"}, {"MCP_OAUTH_RESOURCE": "https://*.ejemplo.com/mcp"},
            {"MCP_IDENTITY_MAP": f"{SUB}=admin"}, {"MCP_IDENTITY_MAP": f"{SUB}=1,{SUB}=2"},
            {"MCP_IDENTITY_MAP": "x=1"}, {"MCP_IDENTITY_DSN": "postgresql://h/db?sslmode=disable"},
            {"MCP_IDENTITY_MAP": ",".join(f"user_0{i}AAA={i}" for i in range(1, 7))},
        ]
        for override in cases:
            with self.subTest(override=list(override)), self.assertRaises(McpConfigError):
                self.load(self.full_env(**override))

    def test_http_server_never_starts_with_partial_or_public_oauth(self):
        partial = {"MCP_OAUTH_ISSUER": ISSUER}
        public = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": "https://mcp.ejemplo.com/mcp",
                  "MCP_IDENTITY_MAP": f"{SUB}=1", "MCP_IDENTITY_DSN": "postgresql://u@h/db?sslmode=require"}
        for env in (partial, public):
            with self.subTest(env=list(env)), mock.patch.dict(os.environ, env), isolated_oauth_loader():
                with mock.patch("ai_service.mcp_server.http_app.run_http") as serve:
                    self.assertEqual(run_http(), 2)
                serve.assert_not_called()


class TemporalSourceTests(GuardedTestCase):
    """``MCP_IDENTITY_SOURCE=modelo_r_temporal``: solo local, loopback y con la consulta fija sin columnas sensibles."""

    def setUp(self) -> None:
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.service_env = Path(folder.name) / ".env"
        self.service_env.write_text("DATABASE_URL_READONLY=postgresql://ro:x@neon.ejemplo/neondb?sslmode=require\n",
                                    encoding="utf-8")

    def env(self, **overrides):
        values = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": RESOURCE, "MCP_IDENTITY_MAP": f"{SUB}=1",
                  "MCP_IDENTITY_SOURCE": "modelo_r_temporal"}
        values.update(overrides)
        return {k: v for k, v in values.items() if v is not None}

    def load(self, env, http=None, service_dotenv=None):
        return load_oauth_settings(env, http or HttpSettings(), operator_dotenv=MISSING,
                                   service_dotenv=service_dotenv or self.service_env)

    def test_local_loopback_loads_and_hides_the_connection(self):
        loaded = self.load(self.env())
        self.assertEqual((loaded.identity_source, loaded.resource), ("modelo_r_temporal", RESOURCE))
        self.assertNotIn("ro:x", repr(loaded))

    def test_rejected_configurations(self):
        cases = {
            "audiencia pública": (self.env(MCP_OAUTH_RESOURCE="https://mcp.ejemplo.com/mcp"), None, None),
            "escucha fuera de loopback": (self.env(), HttpSettings(host="0.0.0.0"), None),
            "falta la conexión de solo lectura": (self.env(), None, MISSING),
            "convive con MCP_IDENTITY_DSN": (self.env(MCP_IDENTITY_DSN="postgresql://u@h/db?sslmode=require"), None, None),
            "fuente desconocida": (self.env(MCP_IDENTITY_SOURCE="otra"), None, None),
            "solo en el entorno, no en ai-service/.env": (
                self.env(DATABASE_URL_READONLY="postgresql://ro:x@h/db?sslmode=require"), None, MISSING),
        }
        for name, (env, http, service) in cases.items():
            with self.subTest(name), self.assertRaises(McpConfigError) as raised:
                self.load(env, http, service)
            self.assertNotIn("ro:x", str(raised.exception))

    def test_server_never_starts_with_temporal_source_and_public_audience(self):
        env = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": "https://mcp.ejemplo.com/mcp",
               "MCP_IDENTITY_MAP": f"{SUB}=1", "MCP_IDENTITY_SOURCE": "modelo_r_temporal"}
        with mock.patch.dict(os.environ, env), isolated_oauth_loader(), \
                mock.patch("ai_service.mcp_server.http_app.run_http") as serve:
            self.assertEqual(run_http(), 2)
        serve.assert_not_called()

    def test_fixed_query_without_sensitive_columns(self):
        sql = BASE_TABLES_QUERY.lower()
        self.assertTrue(sql.startswith("select "))
        for forbidden in ("password", "email", "username", "failed_attempts", "employee", "insert", "update",
                          "delete", ";", "--"):
            self.assertNotIn(forbidden, sql)
        self.assertEqual(sql.count("%s"), 2)
        self.assertIn("u.id = %s and u.id = any(%s)", sql)

    def test_resolver_uses_fixed_query_with_pilot_filter(self):
        neon = FakeNeon({1: ADMIN})
        resolver = ErpIdentityResolver({(ISSUER, SUB): 1}, neon, source="modelo_r_temporal")
        self.assertEqual(resolver.resolve(ISSUER, SUB).user_id, 1)
        query, params = neon.calls[0]
        self.assertEqual((query, params), (BASE_TABLES_QUERY, (1, [1])))

    def test_temporal_denials_and_neon_down(self):
        cases = {
            "no mapeado": (FakeNeon({1: ADMIN}), "user_01OTRO", IdentityDenied),
            "deshabilitado": (FakeNeon({1: (False, False, "ADMIN", True, True, [])}), SUB, IdentityDenied),
            "sin permisos": (FakeNeon({1: (True, False, "ADMIN", True, False, [])}), SUB, IdentityDenied),
            "Neon no disponible": (FakeNeon(error=OSError("Neon caído")), SUB, IdentityUnavailable),
        }
        for name, (neon, subject, error) in cases.items():
            resolver = ErpIdentityResolver({(ISSUER, SUB): 1}, neon, source="modelo_r_temporal")
            with self.subTest(name), self.assertRaises(error):
                resolver.resolve(ISSUER, subject)


class FakeFastApi:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        request = json.loads(body) if body else None
        self.calls.append({"headers": headers, "body": request})
        return 200, json.dumps({"id_traza": request["id_traza"], "estado": "respondida", "texto": "Hay 12 mesas.",
                                "cifras": []}).encode()


class OAuthHttpFlowTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fastapi = FakeFastApi()
        backend = ErpBackend(McpSettings(backend_url="http://127.0.0.1:8002", user_id=None, modules=(), timeout_s=55.0,
                                         token="ab" * 32, identity_key=bytes.fromhex("33" * 32)), self.fastapi)
        self.neon = FakeNeon({1: ADMIN})
        server = build_server(
            backend, transport="streamable-http", limiter=QueryLimiter(2, 1),
            identity=oauth_identity(ErpIdentityResolver({(ISSUER, SUB): 1}, self.neon)),
            identity_mode="OAuth + usuario ERP verificado",
            token_verifier=JwksTokenVerifier(oauth_settings(), key_resolver),
            auth=AuthSettings(issuer_url=ISSUER, resource_server_url=RESOURCE, validate_token_resource=True),
        )
        self.client = TestClient(build_http_app(server, HttpSettings()), base_url="http://localhost:8100",
                                 raise_server_exceptions=False)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def call(self, name: str, arguments: dict, bearer: str | None):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {"name": "pruebas", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {}}
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": arguments, "_meta": meta}}
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call", "Mcp-Name": name}
        if bearer is not None:
            headers["Authorization"] = f"Bearer {bearer}"
        return self.client.post("/mcp", content=json.dumps(body), headers=headers)

    def test_without_token_401_with_resource_metadata(self):
        response = self.call("estado_mcp", {}, None)
        self.assertEqual(response.status_code, 401)
        self.assertIn("resource_metadata=", response.headers["www-authenticate"])
        metadata = self.client.get("/.well-known/oauth-protected-resource/mcp").json()
        self.assertEqual(metadata["resource"], RESOURCE)
        self.assertEqual(metadata["authorization_servers"], [ISSUER])

    def test_invalid_tokens_never_reach_tools(self):
        for raw in (token(aud="client_01ENTORNO"), token(key=OTHER_KEY), token(drop=("sid",)), "basura"):
            with self.subTest(raw=raw[:12]):
                self.assertEqual(self.call("consultar_erp", {"pregunta": "¿Cuántas mesas?"}, raw).status_code, 401)
        self.assertEqual(self.fastapi.calls, [])

    def test_authorized_user_queries_with_erp_identity(self):
        bearer = token()
        response = self.call("consultar_erp", {"pregunta": "¿Cuántas mesas tiene el restaurante?"}, bearer)
        result = response.json()["result"]
        self.assertFalse(result.get("isError", False))
        self.assertEqual(result["structuredContent"]["estado"], "respondida")
        sent = self.fastapi.calls[0]
        self.assertEqual(sent["body"]["usuario"]["id"], 1)  # del mapa (iss, sub), no del cliente
        self.assertNotIn("Authorization", sent["headers"])
        self.assertNotIn(bearer, json.dumps(sent))  # el token OAuth nunca llega a FastAPI
        self.assertEqual(len(self.neon.calls), 1)

    def test_unmapped_or_spoofing_users_are_denied(self):
        result = self.call("consultar_erp", {"pregunta": "¿Cuántas mesas?"}, token(sub="user_01OTRO")).json()["result"]
        self.assertTrue(result["isError"])
        self.assertIn("Acceso no permitido", result["content"][0]["text"])
        spoof = self.call("consultar_erp", {"pregunta": "¿Cuántas mesas?", "usuario": {"id": 1}}, token(sub="user_01OTRO"))
        self.assertTrue(spoof.json()["result"]["isError"])
        self.assertEqual(self.fastapi.calls, [])

    def test_neon_down_denies(self):
        self.neon.error = OSError("Neon caído")
        result = self.call("consultar_erp", {"pregunta": "¿Cuántas mesas?"}, token()).json()["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(self.fastapi.calls, [])

    def test_rate_limit_is_per_user(self):
        for _ in range(2):
            self.assertFalse(self.call("consultar_erp", {"pregunta": "¿Mesas?"}, token()).json()["result"].get("isError"))
        self.assertTrue(self.call("consultar_erp", {"pregunta": "¿Mesas?"}, token()).json()["result"]["isError"])
        self.assertEqual(len(self.fastapi.calls), 2)

    def test_host_and_origin_checked_before_oauth(self):
        cases = (
            ("sin token + Origin ajeno", None, {"Origin": "https://evil.example"}, 403),
            ("sin token + Host ajeno", None, {"Host": "evil.example"}, 421),
            ("token válido + Origin ajeno", token(), {"Origin": "https://evil.example"}, 403),
            ("token válido + Host ajeno", token(), {"Host": "evil.example"}, 421),
            ("sin token + Host permitido", None, {"Host": "127.0.0.1:8100"}, 401),
            ("token válido + Host permitido", token(), {"Host": "localhost:8100"}, 200),
        )
        for name, bearer, extra, expected in cases:
            with self.subTest(name):
                response = self.call_with("estado_mcp", bearer, extra)
                self.assertEqual(response.status_code, expected)
                if expected in (403, 421):
                    self.assertNotIn("www-authenticate", response.headers)  # el sitio ajeno no recibe el desafío
        self.assertEqual(self.fastapi.calls, [])

    def test_metadata_host_check(self):
        self.assertEqual(self.client.get("/.well-known/oauth-protected-resource/mcp").status_code, 200)
        self.assertEqual(self.client.get("/.well-known/oauth-protected-resource/mcp",
                                         headers={"Host": "evil.example"}).status_code, 421)
        self.assertEqual(self.client.get("/.well-known/oauth-protected-resource",
                                         headers={"Origin": "https://evil.example"}).status_code, 403)

    def call_with(self, name: str, bearer: str | None, extra: dict):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {"name": "pruebas", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {}}
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": {}, "_meta": meta}}
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call", "Mcp-Name": name, **extra}
        if bearer is not None:
            headers["Authorization"] = f"Bearer {bearer}"
        return self.client.post("/mcp", content=json.dumps(body), headers=headers)

    def test_estado_mcp_reports_oauth_mode(self):
        status = self.call("estado_mcp", {}, token()).json()["result"]["structuredContent"]
        self.assertEqual((status["identidad"], status["erp_configurado"]), ("OAuth + usuario ERP verificado", True))
