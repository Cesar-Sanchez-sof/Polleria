"""Servidor MCP del ERP (``ai_service.mcp_server``): configuración, cliente hacia FastAPI y herramientas.

Se ejecutan con ``ai-service/.venv-mcp`` (``mcp`` 2.3.0); en el ``.venv`` de Modelo R se omiten. Sin red:
FastAPI se sustituye por un transporte inyectado y el cliente MCP oficial se conecta en memoria. La
aserción P-9 que firma el MCP se comprueba con el verificador real de FastAPI.
"""

from __future__ import annotations

import json
import re
import tempfile
import urllib.error
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")

import anyio  # noqa: E402
from mcp import Client  # noqa: E402

from guards import GuardedTestCase  # noqa: E402

from ai_service.auth.identity import ISSUER, MCP_ISSUER, IdentityError, verify_identity_assertion  # noqa: E402
from ai_service.mcp_server import SERVER_NAME, SERVER_VERSION  # noqa: E402
from ai_service.mcp_server.backend import MCP_ISSUER as backend_issuer  # noqa: E402
from ai_service.mcp_server.backend import BackendError, ErpBackend, sign_identity  # noqa: E402
from ai_service.mcp_server.config import (  # noqa: E402
    ASSISTANT_ROLE,
    IDENTITY_KEY_VAR,
    TOKEN_VAR,
    McpConfigError,
    McpSettings,
    known_modules,
    load_mcp_settings,
)
from ai_service.mcp_server.limits import LimitExceeded, QueryLimiter  # noqa: E402
from ai_service.mcp_server.server import build_server  # noqa: E402

TOKEN = "ab" * 32
KEY = bytes.fromhex("33" * 32)
NOW = 1_793_570_400  # 2026-11-01 15:00 UTC = 10:00 en Lima
TRACE_RE = re.compile(r"^mcp-[0-9a-f]{16}$")
MISSING = Path(tempfile.gettempdir()) / "mcp-no-existe" / ".env"
USER = {"user_id": 7, "modules": ("caja", "ventas")}  # lo determina el servidor, nunca el cliente


def settings(**overrides) -> McpSettings:
    values = dict(backend_url="http://127.0.0.1:8002", user_id=7, modules=("caja", "ventas"), timeout_s=55.0,
                  token=TOKEN, identity_key=KEY)
    values.update(overrides)
    return McpSettings(**values)


class FakeTransport:
    """Sustituye a FastAPI: registra cada solicitud y responde lo programado (o lanza la excepción dada)."""

    def __init__(self, status: int = 200, body: object = None, error: Exception | None = None) -> None:
        self.status, self.body, self.error = status, body, error
        self.calls: list[dict] = []

    def __call__(self, method, url, headers, body, timeout):
        request = json.loads(body) if body else None
        self.calls.append({"method": method, "url": url, "headers": headers, "body": request, "timeout": timeout})
        if self.error is not None:
            raise self.error
        payload = self.body
        if payload is None and request is not None:
            payload = {"id_traza": request["id_traza"], "estado": "respondida", "texto": "El restaurante tiene 12 mesas.",
                       "cifras": [{"marcador": "c1", "valor": "12", "unidad": "N", "origen": "executor"}],
                       "evidencias": [{"plantilla_sql": "SELECT count(*) FROM dining_table", "parametros": 0,
                                       "filas": 1, "duracion_ms": 5}],
                       "detalle": {"tipo": "consulta", "titulo": "Mesas", "etiquetas": [{"marcador": "c1", "etiqueta": "Mesas"}]}}
        if payload is None:
            payload = {"estado": "ok"}
        return self.status, payload if isinstance(payload, bytes) else json.dumps(payload).encode()


def call(server, tool: str, arguments: dict | None = None):
    async def run():
        async with Client(server) as client:
            return await client.call_tool(tool, arguments or {})

    return anyio.run(run)


def list_tools(server):
    async def run():
        async with Client(server) as client:
            return (await client.list_tools()).tools

    return anyio.run(run)


class ConfigTests(GuardedTestCase):
    def load(self, env: dict) -> McpSettings:
        return load_mcp_settings(env, service_dotenv=MISSING, operator_dotenv=MISSING)

    def base_env(self, **overrides) -> dict:
        env = {"MCP_DEV_USER_ID": "7", TOKEN_VAR: TOKEN, IDENTITY_KEY_VAR: KEY.hex()}
        env.update(overrides)
        return env

    def test_defaults_and_secrets_hidden(self):
        loaded = self.load(self.base_env())
        self.assertEqual(loaded.backend_url, "http://127.0.0.1:8002")
        self.assertEqual(loaded.timeout_s, 55.0)
        self.assertEqual(loaded.modules, known_modules())
        self.assertNotIn(TOKEN, repr(loaded))
        self.assertNotIn(KEY.hex(), repr(loaded))

    def test_only_local_backend(self):
        for url in ("http://localhost:8002", "https://127.0.0.1:8002", "http://0.0.0.0:8002", "http://127.0.0.1:80",
                    "http://10.0.0.5:8002", "http://127.0.0.1:8002/v1"):
            with self.subTest(url=url), self.assertRaises(McpConfigError):
                self.load(self.base_env(MCP_BACKEND_URL=url))

    def test_invalid_values_fail_without_echoing_them(self):
        cases = [
            {"MCP_DEV_USER_ID": ""}, {"MCP_DEV_USER_ID": "0"}, {"MCP_DEV_USER_ID": "abc"},
            {"MCP_DEV_MODULES": "ventas,nominas"}, {"MCP_TIMEOUT_S": "120"}, {"MCP_TIMEOUT_S": "x"},
            {TOKEN_VAR: "corto"}, {IDENTITY_KEY_VAR: "zz" * 32}, {IDENTITY_KEY_VAR: "11" * 8},
            {"MCP_MAX_PER_MINUTE": "0"}, {"MCP_MAX_PER_MINUTE": "100"}, {"MCP_MAX_CONCURRENT": "9"},
        ]
        for override in cases:
            with self.subTest(override=list(override)):
                with self.assertRaises(McpConfigError) as raised:
                    self.load(self.base_env(**override))
                for value in override.values():
                    if len(value) > 3:
                        self.assertNotIn(value, str(raised.exception))

    def test_module_subset(self):
        self.assertEqual(self.load(self.base_env(MCP_DEV_MODULES="ventas, caja")).modules, ("caja", "ventas"))

    def test_user_id_from_operator_file_and_failing_variable_named(self):
        env = self.base_env()
        del env["MCP_DEV_USER_ID"]
        with tempfile.TemporaryDirectory() as folder:
            operator = Path(folder) / ".env.mcp"
            with self.assertRaises(McpConfigError) as raised:
                load_mcp_settings(env, service_dotenv=MISSING, operator_dotenv=operator)
            self.assertEqual(raised.exception.variable, "MCP_DEV_USER_ID")
            for content in ("MCP_DEV_USER_ID=<mismo id>\n", "MCP_DEV_USER_ID=\n"):  # marcador sin reemplazar o vacío
                operator.write_text(content, encoding="utf-8")
                with self.subTest(content=content), self.assertRaises(McpConfigError):
                    load_mcp_settings(env, service_dotenv=MISSING, operator_dotenv=operator)
            operator.write_text("# operador\nMCP_DEV_USER_ID=12\n", encoding="utf-8")
            loaded = load_mcp_settings(env, service_dotenv=MISSING, operator_dotenv=operator)
            self.assertEqual(loaded.user_id, 12)
            env["MCP_DEV_USER_ID"] = "7"  # el entorno del operador tiene prioridad sobre el archivo
            self.assertEqual(load_mcp_settings(env, service_dotenv=MISSING, operator_dotenv=operator).user_id, 7)


class BackendTests(GuardedTestCase):
    def test_query_follows_the_proxy_security_path(self):
        transport = FakeTransport()
        result = ErpBackend(settings(), transport, clock=lambda: NOW).query("¿Cuántas mesas tiene el restaurante?", **USER)

        sent = transport.calls[0]
        self.assertEqual((sent["method"], sent["url"], sent["timeout"]), ("POST", "http://127.0.0.1:8002/v1/queries", 55.0))
        self.assertEqual(sent["headers"]["X-Internal-Token"], TOKEN)
        self.assertNotIn("X-ERP-Diagnostics", sent["headers"])
        body = sent["body"]
        self.assertRegex(body["id_traza"], TRACE_RE)
        self.assertEqual(body["usuario"], {"id": 7, "rol": ASSISTANT_ROLE})
        self.assertEqual(body["fecha_referencia_lima"], "2026-11-01")
        self.assertEqual((body["contexto"], body["historial"]), (None, []))
        identity = verify_identity_assertion(sent["headers"]["X-ERP-Identity"], key=KEY, trace_id=body["id_traza"],
                                             user_id=7, rol=ASSISTANT_ROLE, now=NOW, issuer=MCP_ISSUER)
        self.assertEqual(identity.modulos, frozenset({"caja", "ventas"}))

        self.assertEqual((result.estado, result.texto, result.http), ("respondida", "El restaurante tiene 12 mesas.", 200))
        self.assertEqual(result.cifras, [{"etiqueta": "Mesas", "valor": "12", "unidad": "N"}])

    def test_signature_is_only_valid_for_the_mcp_channel(self):
        self.assertEqual(backend_issuer, MCP_ISSUER)
        trace = "mcp-0123456789abcdef"
        token = sign_identity(KEY, user_id=7, rol=ASSISTANT_ROLE, trace_id=trace, modules=("caja",), now=NOW)
        params = dict(trace_id=trace, user_id=7, rol=ASSISTANT_ROLE, now=NOW)
        self.assertEqual(verify_identity_assertion(token, key=KEY, issuer=MCP_ISSUER, **params).user_id, 7)
        for key, issuer, code in ((bytes.fromhex("44" * 32), MCP_ISSUER, "BAD_SIGNATURE"), (KEY, ISSUER, "BAD_ISSUER")):
            with self.subTest(code=code), self.assertRaises(IdentityError) as raised:
                verify_identity_assertion(token, key=key, issuer=issuer, **params)
            self.assertEqual(raised.exception.code, code)  # ni otra clave ni el emisor del proxy

    def test_http_errors_become_generic_codes(self):
        expected = {400: "INVALID_QUESTION", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 413: "INVALID_QUESTION",
                    429: "RATE_LIMITED", 500: "UNAVAILABLE", 503: "UNAVAILABLE", 504: "TIMEOUT"}
        for status, code in expected.items():
            with self.subTest(status=status):
                transport = FakeTransport(status=status, body={"error": "detalle interno", "errores": ["SQLGEN_TIMEOUT"]})
                with self.assertRaises(BackendError) as raised:
                    ErpBackend(settings(), transport).query("hola", **USER)
                self.assertEqual(raised.exception.code, code)
                self.assertNotIn("interno", str(raised.exception))

    def test_network_failures(self):
        cases = {
            "UNAVAILABLE": urllib.error.URLError(ConnectionRefusedError()),
            "TIMEOUT": TimeoutError(),
        }
        for code, error in cases.items():
            with self.subTest(code=code), self.assertRaises(BackendError) as raised:
                ErpBackend(settings(), FakeTransport(error=error)).query("hola", **USER)
            self.assertEqual(raised.exception.code, code)
        with self.assertRaises(BackendError) as raised:
            ErpBackend(settings(), FakeTransport(error=urllib.error.URLError(TimeoutError()))).health()
        self.assertEqual(raised.exception.code, "TIMEOUT")

    def test_unexpected_responses(self):
        for body in (b"no es json", {"estado": "respondida"}, {"id_traza": "otra-traza-000", "estado": "x", "texto": "y"}):
            with self.subTest(body=body), self.assertRaises(BackendError) as raised:
                ErpBackend(settings(), FakeTransport(body=body)).query("hola", **USER)
            self.assertEqual(raised.exception.code, "BAD_RESPONSE")

    def test_health(self):
        transport = FakeTransport()
        self.assertGreaterEqual(ErpBackend(settings(), transport).health(), 0)
        self.assertEqual((transport.calls[0]["method"], transport.calls[0]["url"]), ("GET", "http://127.0.0.1:8002/v1/health"))
        with self.assertRaises(BackendError):
            ErpBackend(settings(), FakeTransport(body={"estado": "otro"})).health()


class ServerTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.transport = FakeTransport()
        self.server = build_server(ErpBackend(settings(), self.transport))

    def test_tools_are_read_only_and_strict(self):
        tools = {tool.name: tool for tool in list_tools(self.server)}
        self.assertEqual(set(tools), {"estado_mcp", "estado_erp", "consultar_erp"})
        for tool in tools.values():
            self.assertTrue(tool.annotations.read_only_hint)
            self.assertFalse(tool.annotations.destructive_hint)
            self.assertIs(tool.input_schema.get("additionalProperties"), False)
        schema = tools["consultar_erp"].input_schema
        self.assertEqual(set(schema["properties"]), {"pregunta"})
        self.assertEqual(schema["required"], ["pregunta"])
        self.assertEqual(schema["properties"]["pregunta"]["maxLength"], 1000)

    def test_estado_mcp(self):
        result = call(self.server, "estado_mcp")
        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content["servidor"], SERVER_NAME)
        self.assertEqual(result.structured_content["version"], SERVER_VERSION)
        self.assertTrue(result.structured_content["erp_configurado"])
        self.assertEqual(self.transport.calls, [])

    def test_estado_erp(self):
        result = call(self.server, "estado_erp")
        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content["fastapi"], "accesible")

    def test_consultar_erp(self):
        result = call(self.server, "consultar_erp", {"pregunta": "¿Cuántas mesas tiene el restaurante?"})
        self.assertFalse(result.is_error)
        data = result.structured_content
        self.assertEqual((data["estado"], data["texto"]), ("respondida", "El restaurante tiene 12 mesas."))
        self.assertRegex(data["id_traza"], TRACE_RE)
        self.assertEqual(data["id_traza"], self.transport.calls[0]["body"]["id_traza"])
        self.assertNotIn("evidencias", data)
        self.assertNotIn("SELECT", json.dumps(data))

    def test_identity_cannot_be_supplied_by_the_client(self):
        for extra in ({"rol": "admin"}, {"usuario": {"id": 1, "rol": "admin"}}, {"modulos": ["contabilidad"]}):
            with self.subTest(extra=list(extra)):
                result = call(self.server, "consultar_erp", {"pregunta": "¿Cuántas mesas hay?", **extra})
                self.assertTrue(result.is_error)
        self.assertEqual(self.transport.calls, [])

    def test_invalid_questions_never_reach_fastapi(self):
        for arguments in ({}, {"pregunta": ""}, {"pregunta": "   "}, {"pregunta": "x" * 1001}, {"pregunta": 5}):
            with self.subTest(arguments=str(arguments)[:40]):
                self.assertTrue(call(self.server, "consultar_erp", arguments).is_error)
        self.assertEqual(self.transport.calls, [])

    def test_backend_errors_are_generic(self):
        server = build_server(ErpBackend(settings(), FakeTransport(status=503, body={"error": "x", "errores": ["SQLGEN_DOWN"]})))
        result = call(server, "consultar_erp", {"pregunta": "¿Cuántas mesas hay?"})
        self.assertTrue(result.is_error)
        text = result.content[0].text  # el SDK antepone "Error executing tool consultar_erp: "
        self.assertTrue(text.endswith("El ERP no está disponible por el momento."))
        self.assertNotIn("SQLGEN_DOWN", text)

    def test_diagnostics_show_names_and_booleans_only(self):
        from ai_service.mcp_server.__main__ import config_diagnostics

        env = {TOKEN_VAR: TOKEN, "MCP_DEV_USER_ID": "<mismo id>"}
        pending = config_diagnostics(env, "MCP_DEV_USER_ID")
        self.assertEqual(pending["variable"], "MCP_DEV_USER_ID")
        self.assertTrue(pending["MCP_DEV_USER_ID_en_entorno"])
        self.assertTrue(all(isinstance(v, bool) for k, v in pending.items() if k != "variable"))
        status = call(build_server(None, pending=pending), "estado_mcp").structured_content
        self.assertFalse(status["erp_configurado"])
        self.assertEqual(status["configuracion_pendiente"], pending)
        self.assertNotIn(TOKEN, json.dumps(status))
        self.assertNotIn("<mismo id>", json.dumps(status))

    def test_without_configuration(self):
        server = build_server(None)
        self.assertFalse(call(server, "estado_mcp").is_error)
        for tool, arguments in (("estado_erp", {}), ("consultar_erp", {"pregunta": "hola"})):
            with self.subTest(tool=tool):
                result = call(server, tool, arguments)
                self.assertTrue(result.is_error)
                self.assertIn("no tiene configurado", result.content[0].text)

    def test_audit_log_has_no_question_or_secrets(self):
        with self.assertLogs("ai_service.mcp.audit", level="INFO") as logs:
            call(self.server, "consultar_erp", {"pregunta": "¿Cuántas mesas tiene el restaurante?"})
        line = logs.output[-1]
        self.assertIn('"herramienta": "consultar_erp"', line)
        self.assertIn('"id_traza": "mcp-', line)
        for secret in ("mesas", TOKEN, KEY.hex(), "El restaurante"):
            self.assertNotIn(secret, line)

    def test_rate_limit_stops_before_fastapi(self):
        server = build_server(ErpBackend(settings(), self.transport), limiter=QueryLimiter(2, 1))
        results = [call(server, "consultar_erp", {"pregunta": "¿Cuántas mesas hay?"}) for _ in range(3)]
        self.assertEqual([r.is_error for r in results], [False, False, True])
        self.assertIn("Demasiadas consultas", results[2].content[0].text)
        self.assertEqual(len(self.transport.calls), 2)
        self.assertFalse(call(server, "estado_mcp").is_error)  # el límite solo afecta a consultar_erp


class LimiterTests(GuardedTestCase):
    def test_window_slides(self):
        now = [1000.0]
        limiter = QueryLimiter(2, 1, clock=lambda: now[0])
        for _ in range(2):
            with limiter.acquire():
                pass
        with self.assertRaises(LimitExceeded) as raised, limiter.acquire():
            pass
        self.assertEqual(raised.exception.code, "RATE_LIMITED")
        now[0] += 60
        with limiter.acquire():
            pass

    def test_one_query_at_a_time(self):
        limiter = QueryLimiter(10, 1)
        with limiter.acquire():
            with self.assertRaises(LimitExceeded) as raised, limiter.acquire():
                pass
            self.assertEqual(raised.exception.code, "BUSY")
        with limiter.acquire():  # liberado al terminar, también tras un error
            pass
