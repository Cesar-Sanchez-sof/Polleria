"""Perfil público del MCP (MCP-08.3) y auditoría con ``id_traza`` en las consultas fallidas, sin red.

Se ejecutan con ``ai-service/.venv-mcp``; en el ``.venv`` de Modelo R se omiten. Ningún túnel ni puerto
público: la aplicación ASGI se prueba en proceso con el ``Host`` que llegaría a través del túnel.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest import mock

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")

from mcp.server.auth.settings import AuthSettings  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

from guards import GuardedTestCase  # noqa: E402
from test_mcp_auth import (  # noqa: E402
    ADMIN,
    ISSUER,
    MISSING,
    OTHER_KEY,
    RESOURCE,
    SUB,
    FakeFastApi,
    FakeNeon,
    isolated_oauth_loader,
    key_resolver,
    oauth_settings,
    token,
)

from ai_service.mcp_server.__main__ import run_http  # noqa: E402
from ai_service.mcp_server.auth import JwksTokenVerifier  # noqa: E402
from ai_service.mcp_server.backend import ErpBackend  # noqa: E402
from ai_service.mcp_server.config import (  # noqa: E402
    HttpSettings,
    McpConfigError,
    McpSettings,
    load_oauth_settings,
    load_public_profile,
)
from ai_service.mcp_server.erp_identity import ErpIdentityResolver  # noqa: E402
from ai_service.mcp_server.http_app import RequestGate, build_http_app  # noqa: E402
from ai_service.mcp_server.limits import QueryLimiter  # noqa: E402
from ai_service.mcp_server.server import build_server, oauth_identity  # noqa: E402

PUBLIC_HOST = "ejemplo-piloto.trycloudflare.com"
PUBLIC = f"https://{PUBLIC_HOST}/mcp"
DSN = ("postgresql://mcp_identity_ro:clave-simulada@ep-ejemplo.us-east-2.aws.neon.tech/neondb"
       "?sslmode=verify-full&channel_binding=require&sslrootcert=C:/x/roots.pem")
SECRET = "clave-simulada"


class PublicProfileConfigTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.service_env = self.folder / ".env"
        self.service_env.write_text("AI_MCP_ALLOWED_USER_IDS=1, 7\n", encoding="utf-8")

    def env(self, **overrides):
        values = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": PUBLIC, "MCP_IDENTITY_MAP": f"{SUB}=1",
                  "MCP_IDENTITY_DSN": DSN, "MCP_PUBLIC_ENABLED": "1"}
        values.update(overrides)
        return {k: v for k, v in values.items() if v is not None}

    def load(self, env, http=None, operator=MISSING, service=None):
        http = http or HttpSettings()
        oauth = load_oauth_settings(env, http, operator_dotenv=MISSING, service_dotenv=MISSING)
        return load_public_profile(env, http, oauth, operator_dotenv=operator, service_dotenv=service or self.service_env)

    def test_disabled_by_default_keeps_local_profile(self):
        for flag in (None, "0"):
            with self.subTest(flag=flag):
                http = self.load(self.env(MCP_OAUTH_RESOURCE=RESOURCE, MCP_PUBLIC_ENABLED=flag))
                self.assertIsNone(http.public_host)
                self.assertEqual(http.allowed_hosts, ("127.0.0.1:8100", "localhost:8100"))
                self.assertEqual(http, HttpSettings())
        self.assertEqual(self.load({}), HttpSettings())  # sin OAuth: perfil local sin datos

    def test_public_audience_requires_the_flag(self):
        for flag in (None, "0"):
            with self.subTest(flag=flag), self.assertRaises(McpConfigError) as raised:
                self.load(self.env(MCP_PUBLIC_ENABLED=flag))
            self.assertEqual(raised.exception.variable, "MCP_OAUTH_RESOURCE")

    def test_enabled_public_profile(self):
        http = self.load(self.env())
        self.assertEqual(http.public_host, PUBLIC_HOST)
        self.assertEqual(http.allowed_hosts, (PUBLIC_HOST,))  # solo el Host exacto de la audiencia
        self.assertEqual(http.loopback_hosts, ("127.0.0.1:8100", "localhost:8100"))
        self.assertEqual(http.host, "127.0.0.1")  # sigue escuchando solo en loopback
        self.assertEqual((http.public_max_per_minute, http.public_max_inflight), (60, 4))
        limited = self.load(self.env(MCP_PUBLIC_MAX_PER_MINUTE="20", MCP_PUBLIC_MAX_INFLIGHT="2"))
        self.assertEqual((limited.public_max_per_minute, limited.public_max_inflight), (20, 2))

    def test_flag_from_operator_file(self):
        operator = self.folder / ".env.mcp"
        operator.write_text("MCP_PUBLIC_ENABLED=1\n", encoding="utf-8")
        self.assertEqual(self.load(self.env(MCP_PUBLIC_ENABLED=None), operator=operator).public_host, PUBLIC_HOST)

    def test_rejected_public_configurations(self):
        cases = {
            "bandera inválida": self.env(MCP_PUBLIC_ENABLED="si"),
            "bandera con audiencia local": self.env(MCP_OAUTH_RESOURCE=RESOURCE),
            "bandera sin OAuth": {"MCP_PUBLIC_ENABLED": "1"},
            "otro rol": self.env(MCP_IDENTITY_DSN=DSN.replace("mcp_identity_ro", "xiyansql_readonly")),
            "TLS sin verificar": self.env(MCP_IDENTITY_DSN=DSN.replace("verify-full", "require")),
            "sin channel_binding": self.env(MCP_IDENTITY_DSN=DSN.replace("&channel_binding=require", "")),
            "pooler": self.env(MCP_IDENTITY_DSN=DSN.replace("ep-ejemplo.", "ep-ejemplo-pooler.")),
            "usuario fuera de AI_MCP_ALLOWED_USER_IDS": self.env(MCP_IDENTITY_MAP=f"{SUB}=9"),
            "límite fuera de rango": self.env(MCP_PUBLIC_MAX_PER_MINUTE="5000"),
            "concurrencia fuera de rango": self.env(MCP_PUBLIC_MAX_INFLIGHT="0"),
        }
        for name, env in cases.items():
            with self.subTest(name), self.assertRaises(McpConfigError) as raised:
                self.load(env)
            self.assertNotIn(SECRET, str(raised.exception))
        with self.assertRaises(McpConfigError):
            self.load(self.env(), http=HttpSettings(allowed_origins=("http://localhost:6274",)))
        with self.assertRaises(McpConfigError):  # sin lista de usuarios permitidos
            self.load(self.env(), service=MISSING)

    def test_audience_must_be_exact_https(self):
        for resource in ("https://*.trycloudflare.com/mcp", f"https://{PUBLIC_HOST}:8443/mcp", f"{PUBLIC}/",
                         f"http://{PUBLIC_HOST}/mcp", f"https://{PUBLIC_HOST}/otra", f"https://{PUBLIC_HOST}"):
            with self.subTest(resource=resource), self.assertRaises(McpConfigError):
                self.load(self.env(MCP_OAUTH_RESOURCE=resource))

    def test_temporal_source_is_rejected(self):
        service = self.folder / "con-readonly.env"
        service.write_text("DATABASE_URL_READONLY=postgresql://ro:x@h/db?sslmode=require\n", encoding="utf-8")
        env = self.env(MCP_IDENTITY_SOURCE="modelo_r_temporal", MCP_IDENTITY_DSN=None)
        with self.assertRaises(McpConfigError):  # primera barrera: load_oauth_settings
            load_oauth_settings(env, HttpSettings(), operator_dotenv=MISSING, service_dotenv=service)
        temporal = oauth_settings(resource=PUBLIC, identity_source="modelo_r_temporal")
        with self.assertRaises(McpConfigError) as raised:  # segunda barrera explícita del perfil público
            load_public_profile(env, HttpSettings(), temporal, operator_dotenv=MISSING, service_dotenv=self.service_env)
        self.assertEqual(raised.exception.variable, "MCP_IDENTITY_SOURCE")


class PublicStartupTests(GuardedTestCase):
    def test_server_never_starts_public_audience_with_flag_off(self):
        env = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": PUBLIC, "MCP_IDENTITY_MAP": f"{SUB}=1",
               "MCP_IDENTITY_DSN": DSN, "MCP_PUBLIC_ENABLED": "0"}
        with mock.patch.dict(os.environ, env), isolated_oauth_loader(), \
                mock.patch("ai_service.mcp_server.http_app.run_http") as serve:
            self.assertEqual(run_http(), 2)
        serve.assert_not_called()

    def test_enabled_profile_serves_with_exact_host(self):
        import ai_service.mcp_server.__main__ as main_module

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        service = Path(folder.name) / ".env"
        service.write_text("AI_MCP_ALLOWED_USER_IDS=1\n", encoding="utf-8")
        env = {"MCP_OAUTH_ISSUER": ISSUER, "MCP_OAUTH_RESOURCE": PUBLIC, "MCP_IDENTITY_MAP": f"{SUB}=1",
               "MCP_IDENTITY_DSN": DSN, "MCP_PUBLIC_ENABLED": "1"}
        real = load_public_profile
        with mock.patch.dict(os.environ, env), isolated_oauth_loader(), \
                mock.patch.object(main_module, "load_public_profile", lambda e, h, o: real(
                    e, h, o, operator_dotenv=MISSING, service_dotenv=service)), \
                mock.patch.object(main_module, "_oauth_server", return_value=object()), \
                mock.patch("ai_service.mcp_server.http_app.run_http") as serve:
            self.assertEqual(run_http(), 0)
        http = serve.call_args.args[1]
        self.assertEqual((http.public_host, http.host, http.port), (PUBLIC_HOST, "127.0.0.1", 8100))


def public_server(fastapi, neon, *, resource=PUBLIC, limiter=None):
    backend = ErpBackend(McpSettings(backend_url="http://127.0.0.1:8002", user_id=None, modules=(), timeout_s=55.0,
                                     token="ab" * 32, identity_key=bytes.fromhex("33" * 32)), fastapi)
    return build_server(
        backend, transport="streamable-http", limiter=limiter or QueryLimiter(10, 1),
        identity=oauth_identity(ErpIdentityResolver({(ISSUER, SUB): 1}, neon)),
        identity_mode="OAuth + usuario ERP verificado",
        token_verifier=JwksTokenVerifier(oauth_settings(resource=resource), key_resolver),
        auth=AuthSettings(issuer_url=ISSUER, resource_server_url=resource, validate_token_resource=True),
    )


def rpc(name: str, arguments: dict, bearer: str | None, extra: dict | None = None):
    meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "pruebas", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {}}
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments, "_meta": meta}}
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call", "Mcp-Name": name, **(extra or {})}
    if bearer is not None:
        headers["Authorization"] = f"Bearer {bearer}"
    return json.dumps(body), headers


class PublicHttpTests(GuardedTestCase):
    """La aplicación tal como la vería el túnel: ``Host`` = host público de la audiencia."""

    def setUp(self) -> None:
        super().setUp()
        self.fastapi = FakeFastApi()
        self.neon = FakeNeon({1: ADMIN})
        self.http = HttpSettings(public_host=PUBLIC_HOST, public_max_per_minute=60, public_max_inflight=4)
        self.client = self.make_client(self.http)

    def make_client(self, http):
        client = TestClient(build_http_app(public_server(self.fastapi, self.neon), http),
                            base_url=f"https://{PUBLIC_HOST}", raise_server_exceptions=False)
        client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)
        return client

    def post(self, name="consultar_erp", arguments=None, bearer=None, extra=None, client=None):
        body, headers = rpc(name, {"pregunta": "¿Cuántas mesas?"} if arguments is None else arguments, bearer, extra)
        return (client or self.client).post("/mcp", content=body, headers=headers)

    def test_authorized_query_through_public_host(self):
        response = self.post(bearer=token(aud=PUBLIC))
        self.assertEqual(response.status_code, 200)
        result = response.json()["result"]
        self.assertFalse(result.get("isError", False))
        self.assertEqual(self.fastapi.calls[0]["body"]["usuario"]["id"], 1)
        self.assertNotIn("Authorization", self.fastapi.calls[0]["headers"])

    def test_metadata_announces_the_exact_public_resource(self):
        response = self.post(bearer=None)
        self.assertEqual(response.status_code, 401)
        self.assertIn(f"https://{PUBLIC_HOST}/.well-known/oauth-protected-resource/mcp",
                      response.headers["www-authenticate"])
        metadata = self.client.get("/.well-known/oauth-protected-resource/mcp").json()
        self.assertEqual((metadata["resource"], metadata["authorization_servers"]), (PUBLIC, [ISSUER]))

    def test_host_rejected_before_oauth(self):
        for host in ("localhost:8100", "127.0.0.1:8100", f"{PUBLIC_HOST}:443", "otro.trycloudflare.com",
                     f"x.{PUBLIC_HOST}", PUBLIC_HOST.upper()):
            with self.subTest(host=host):
                response = self.post(bearer=token(aud=PUBLIC), extra={"Host": host})
                self.assertEqual(response.status_code, 421)
                self.assertNotIn("www-authenticate", response.headers)
        self.assertEqual(self.fastapi.calls, [])

    def test_origin_rejected_before_oauth(self):
        for origin in ("https://evil.example", "http://localhost:6274", f"http://{PUBLIC_HOST}", "null"):
            with self.subTest(origin=origin):
                response = self.post(bearer=token(aud=PUBLIC), extra={"Origin": origin})
                self.assertEqual(response.status_code, 403)
        self.assertEqual(self.fastapi.calls, [])

    def test_audience_and_issuer_must_match_exactly(self):
        cases = {
            "audiencia local": token(aud=RESOURCE),
            "otra audiencia https": token(aud="https://otro.trycloudflare.com/mcp"),
            "audiencia con barra final": token(aud=f"{PUBLIC}/"),
            "varias audiencias": token(aud=[PUBLIC, RESOURCE]),
            "otro emisor": token(aud=PUBLIC, iss="https://otro-staging.authkit.app"),
            "firma ajena": token(aud=PUBLIC, key=OTHER_KEY),
            "sin sesión de usuario": token(aud=PUBLIC, drop=("sid",)),
        }
        for name, raw in cases.items():
            with self.subTest(name):
                self.assertEqual(self.post(bearer=raw).status_code, 401)
        self.assertEqual(self.fastapi.calls, [])

    def test_identity_is_enforced(self):
        for name, sub in (("no mapeado", "user_01OTRO"),):
            with self.subTest(name):
                result = self.post(bearer=token(aud=PUBLIC, sub=sub)).json()["result"]
                self.assertTrue(result["isError"])
        spoof = self.post(arguments={"pregunta": "¿Mesas?", "usuario": {"id": 1}}, bearer=token(aud=PUBLIC))
        self.assertTrue(spoof.json()["result"]["isError"])
        self.neon.error = OSError("Neon caído")
        self.assertTrue(self.post(bearer=token(aud=PUBLIC)).json()["result"]["isError"])
        self.assertEqual(self.fastapi.calls, [])

    def test_only_mcp_and_discovery_routes(self):
        bearer = {"Authorization": f"Bearer {token(aud=PUBLIC)}"}
        self.assertEqual(self.client.get("/mcp", headers=bearer).status_code, 405)
        self.assertEqual(self.client.delete("/mcp", headers=bearer).status_code, 405)
        for path in ("/health", "/", "/v1/queries", "/.env", "/docs", "/openapi.json", "/.well-known/oauth-authorization-server",
                     "/mcp/", "/register", "/authorize"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path, headers=bearer).status_code, 404)
        self.assertEqual(self.client.get("/.well-known/oauth-protected-resource/mcp").status_code, 200)

    def test_health_only_on_loopback_host(self):
        self.assertEqual(self.client.get("/health").status_code, 404)  # Host público: lo que llega por el túnel
        self.assertEqual(self.client.get("/health", headers={"Host": "127.0.0.1:8100"}).status_code, 200)

    def test_global_gate_before_oauth(self):
        client = self.make_client(HttpSettings(public_host=PUBLIC_HOST, public_max_per_minute=3, public_max_inflight=4))
        codes = [self.post(bearer=None, client=client).status_code for _ in range(4)]
        self.assertEqual(codes, [401, 401, 401, 429])
        limited = self.post(bearer=token(aud=PUBLIC), client=client)
        self.assertEqual(limited.status_code, 429)
        self.assertNotIn("www-authenticate", limited.headers)
        self.assertEqual(limited.headers["retry-after"], "60")
        self.assertEqual(self.fastapi.calls, [])
        # Las solicitudes rechazadas por Host no consumen el cupo
        self.assertEqual(self.post(bearer=None, client=client, extra={"Host": "evil.example"}).status_code, 421)

    def test_per_user_query_limit_still_applies(self):
        client = TestClient(build_http_app(public_server(self.fastapi, self.neon, limiter=QueryLimiter(2, 1)), self.http),
                            base_url=f"https://{PUBLIC_HOST}", raise_server_exceptions=False)
        client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)
        results = [self.post(bearer=token(aud=PUBLIC), client=client).json()["result"] for _ in range(3)]
        self.assertEqual([bool(r.get("isError")) for r in results], [False, False, True])
        self.assertEqual(len(self.fastapi.calls), 2)


class RequestGateTests(GuardedTestCase):
    def test_window_and_inflight(self):
        now = [0.0]
        gate = RequestGate(2, 1, clock=lambda: now[0])
        self.assertTrue(gate.try_enter())
        self.assertFalse(gate.try_enter())  # 1 en curso
        gate.leave()
        self.assertTrue(gate.try_enter())
        gate.leave()
        self.assertFalse(gate.try_enter())  # 2 en la ventana
        now[0] = 60.0
        self.assertTrue(gate.try_enter())


class LocalProfileUnchangedTests(GuardedTestCase):
    def test_local_app_has_no_gate_and_accepts_loopback_hosts(self):
        app = build_http_app(build_server(None, transport="streamable-http"), HttpSettings())
        self.assertIsNone(app.gate)
        self.assertEqual(app.local_hosts, frozenset({"127.0.0.1:8100", "localhost:8100"}))
        self.assertEqual(app.health_hosts, app.local_hosts)


class FailingFastApi(FakeFastApi):
    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"headers": headers, "body": json.loads(body) if body else None})
        return 503, b'{"error": "x"}'


class AuditTraceTests(GuardedTestCase):
    """Toda salida de ``consultar_erp`` queda en la auditoría con su ``id_traza``, sin pregunta ni secretos."""

    QUESTION = "¿Cuántas mesas tiene el restaurante?"

    def run_query(self, fastapi, *, sub=SUB, neon=None, limiter=None, arguments=None):
        server = public_server(fastapi, neon or FakeNeon({1: ADMIN}), limiter=limiter)
        client = TestClient(build_http_app(server, HttpSettings(public_host=PUBLIC_HOST, public_max_per_minute=60,
                                                                public_max_inflight=4)),
                            base_url=f"https://{PUBLIC_HOST}", raise_server_exceptions=False)
        with client, self.assertLogs("ai_service.mcp.audit", level="INFO") as logs:
            body, headers = rpc("consultar_erp", {"pregunta": self.QUESTION} if arguments is None else arguments,
                                token(aud=PUBLIC, sub=sub))
            result = client.post("/mcp", content=body, headers=headers).json()["result"]
        entry = json.loads(logs.output[-1].split(":", 2)[2])
        self.assertNotIn("mesas", logs.output[-1])
        self.assertNotIn("Hay 12", logs.output[-1])
        return result, entry

    def test_success_and_backend_failure_share_trace_with_fastapi(self):
        ok = FakeFastApi()
        result, entry = self.run_query(ok)
        self.assertEqual((entry["http"], entry["estado"]), (200, "respondida"))
        self.assertEqual(entry["id_traza"], ok.calls[0]["body"]["id_traza"])
        self.assertEqual(entry["id_traza"], result["structuredContent"]["id_traza"])

        failing = FailingFastApi()
        result, entry = self.run_query(failing)
        self.assertTrue(result["isError"])
        self.assertEqual((entry["http"], entry["codigo"]), (503, "UNAVAILABLE"))
        self.assertRegex(entry["id_traza"], r"^mcp-[0-9a-f]{16}$")
        self.assertEqual(entry["id_traza"], failing.calls[0]["body"]["id_traza"])  # el mismo que recibe FastAPI

    def test_rejections_before_fastapi_have_trace(self):
        cases = {
            "identidad denegada": dict(sub="user_01OTRO", expected="IDENTITY_UNMAPPED"),
            "Neon caído": dict(neon=FakeNeon(error=OSError("Neon caído")), expected="IDENTITY_UNAVAILABLE"),
            "pregunta vacía": dict(arguments={"pregunta": "   "}, expected="INVALID_QUESTION"),
            "límite por usuario": dict(limiter=QueryLimiter(1, 1), expected="RATE_LIMITED", warm=True),
        }
        for name, case in cases.items():
            with self.subTest(name):
                fastapi = FakeFastApi()
                expected, warm = case.pop("expected"), case.pop("warm", False)
                if warm:  # consume el cupo con una primera consulta en el mismo servidor
                    limiter = case["limiter"]
                    with limiter.acquire(f"{ISSUER}|{SUB}"):
                        pass
                _, entry = self.run_query(fastapi, **case)
                self.assertTrue(entry["codigo"].startswith(expected[:8]), entry["codigo"])
                self.assertRegex(entry["id_traza"], r"^mcp-[0-9a-f]{16}$")
                self.assertEqual(fastapi.calls, [])
