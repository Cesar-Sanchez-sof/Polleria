"""Transporte Streamable HTTP local del servidor MCP: lista blanca de rutas, Host/Origin y herramientas.

Se ejecutan con ``ai-service/.venv-mcp``; en el ``.venv`` de Modelo R se omiten. Sin red: la aplicación ASGI
se ejerce en proceso con el ``TestClient`` de Starlette.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")

from starlette.testclient import TestClient  # noqa: E402

from guards import GuardedTestCase  # noqa: E402

from ai_service.mcp_server.config import HttpSettings, McpConfigError, load_http_settings  # noqa: E402
from ai_service.mcp_server.http_app import build_http_app  # noqa: E402
from ai_service.mcp_server.server import build_server  # noqa: E402

PROTOCOL = "2026-07-28"
LOCAL = "http://127.0.0.1:8100"


def rpc(method: str, params: dict | None = None) -> tuple[dict, dict]:
    meta = {"io.modelcontextprotocol/protocolVersion": PROTOCOL,
            "io.modelcontextprotocol/clientInfo": {"name": "pruebas", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {}}
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**(params or {}), "_meta": meta}}
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": PROTOCOL, "Mcp-Method": method}
    if params and "name" in params:
        headers["Mcp-Name"] = params["name"]
    return body, headers


class HttpTransportTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        server = build_server(None, transport="streamable-http", pending={"motivo": "OAuth pendiente"})
        self.client = TestClient(build_http_app(server, HttpSettings()), base_url=LOCAL, raise_server_exceptions=False)
        self.client.__enter__()  # lifespan: arranca el gestor de sesiones del SDK
        self.addCleanup(self.client.__exit__, None, None, None)

    def post(self, method: str, params: dict | None = None, *, headers: dict | None = None):
        body, sent = rpc(method, params)
        return self.client.post("/mcp", content=json.dumps(body), headers={**sent, **(headers or {})})

    def test_tools_list_over_http_json(self):
        response = self.post("tools/list")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("application/json"))  # sin SSE
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        names = {tool["name"] for tool in response.json()["result"]["tools"]}
        self.assertEqual(names, {"estado_mcp", "estado_erp", "consultar_erp"})

    def test_data_tools_disabled_without_oauth(self):
        status = self.post("tools/call", {"name": "estado_mcp", "arguments": {}}).json()["result"]
        self.assertFalse(status.get("isError", False))
        self.assertEqual(status["structuredContent"]["transporte"], "streamable-http")
        self.assertFalse(status["structuredContent"]["erp_configurado"])
        result = self.post("tools/call", {"name": "consultar_erp", "arguments": {"pregunta": "¿Cuántas mesas hay?"}}).json()
        self.assertTrue(result["result"]["isError"])

    def test_only_allowlisted_routes(self):
        for method, path, expected in (
            ("GET", "/mcp", 405), ("DELETE", "/mcp", 405), ("OPTIONS", "/mcp", 405), ("PUT", "/mcp", 405),
            ("GET", "/", 404), ("GET", "/docs", 404), ("GET", "/v1/queries", 404), ("POST", "/v1/queries", 404),
            ("GET", "/.well-known/oauth-authorization-server", 404), ("GET", "/mcp/../v1/health", 404),
        ):
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path)
                self.assertEqual(response.status_code, expected)
                self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(self.client.request("GET", "/mcp").headers["allow"], "POST")

    def test_dns_rebinding_protection(self):
        self.assertEqual(self.post("tools/list", headers={"Host": "evil.example"}).status_code, 421)
        self.assertEqual(self.post("tools/list", headers={"Host": "127.0.0.1:9999"}).status_code, 421)
        self.assertEqual(self.post("tools/list", headers={"Origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(self.post("tools/list", headers={"Origin": "http://localhost:6274"}).status_code, 403)
        self.assertEqual(self.post("tools/list", headers={"Host": "localhost:8100"}).status_code, 200)

    def test_explicit_origin_allowlist(self):
        server = build_server(None, transport="streamable-http")
        settings = HttpSettings(allowed_origins=("http://localhost:6274",))
        with TestClient(build_http_app(server, settings), base_url=LOCAL) as client:
            body, headers = rpc("tools/list")
            ok = client.post("/mcp", content=json.dumps(body), headers={**headers, "Origin": "http://localhost:6274"})
            bad = client.post("/mcp", content=json.dumps(body), headers={**headers, "Origin": "http://localhost:6275"})
        self.assertEqual((ok.status_code, bad.status_code), (200, 403))

    def test_health_only_for_local_host(self):
        self.assertEqual(self.client.get("/health").json()["estado"], "ok")
        self.assertEqual(self.client.get("/health", headers={"Host": "mcp.example.com"}).status_code, 404)

    def test_wrong_content_type_and_large_body(self):
        body, headers = rpc("tools/list")
        response = self.client.post("/mcp", content=json.dumps(body), headers={**headers, "Content-Type": "text/plain"})
        self.assertEqual(response.status_code, 400)
        big = self.client.post("/mcp", content=b"{" + b" " * (70 * 1024) + b"}", headers=headers)
        self.assertEqual(big.status_code, 413)


class HostHeaderAsgiTests(GuardedTestCase):
    """``Host`` ausente o duplicado: casos que un cliente HTTP normal no permite enviar, probados a nivel ASGI."""

    def status_for(self, headers: list[tuple[bytes, bytes]]) -> int:
        from ai_service.mcp_server.http_app import RouteAllowlist

        async def inner(scope, receive, send):  # pragma: no cover - nunca debe alcanzarse
            raise AssertionError("la solicitud no debía llegar a la aplicación")

        sent: list[dict] = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            sent.append(message)

        app = RouteAllowlist(inner, local_hosts=("127.0.0.1:8100", "localhost:8100"))
        scope = {"type": "http", "method": "POST", "path": "/mcp", "headers": headers}
        import anyio

        anyio.run(app, scope, receive, send)
        return sent[0]["status"]

    def test_missing_or_duplicated_host(self):
        self.assertEqual(self.status_for([]), 421)
        self.assertEqual(self.status_for([(b"host", b"localhost:8100"), (b"host", b"localhost:8100")]), 421)
        self.assertEqual(self.status_for([(b"host", b"localhost:8100"), (b"origin", b"http://a"),
                                          (b"origin", b"http://b")]), 403)


class HttpSettingsTests(GuardedTestCase):
    def test_defaults_and_validation(self):
        settings = load_http_settings({})
        self.assertEqual((settings.port, settings.allowed_origins), (8100, ()))
        self.assertEqual(settings.allowed_hosts, ("127.0.0.1:8100", "localhost:8100"))
        for env in ({"MCP_HTTP_PORT": "8002"}, {"MCP_HTTP_PORT": "8011"}, {"MCP_HTTP_PORT": "80"},
                    {"MCP_ALLOWED_ORIGINS": "*"}, {"MCP_ALLOWED_ORIGINS": "http://localhost:*"},
                    {"MCP_ALLOWED_ORIGINS": "localhost:6274"}, {"MCP_ALLOWED_ORIGINS": "http://a.com/ruta"}):
            with self.subTest(env=env), self.assertRaises(McpConfigError):
                load_http_settings(env)
        self.assertEqual(load_http_settings({"MCP_ALLOWED_ORIGINS": "http://localhost:6274"}).allowed_origins,
                         ("http://localhost:6274",))
