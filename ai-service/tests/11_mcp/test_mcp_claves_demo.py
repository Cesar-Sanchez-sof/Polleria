"""Claves individuales de demostración junto a WorkOS OAuth (mismo MCP), sin red ni almacén real."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="las pruebas del MCP se ejecutan con ai-service/.venv-mcp")

from mcp.server.auth.settings import AuthSettings  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

from guards import GuardedTestCase  # noqa: E402
from test_mcp_auth import ADMIN, ISSUER, RESOURCE, SUB, FakeFastApi, FakeNeon, key_resolver, oauth_settings, token  # noqa: E402

from ai_service.mcp_server.auth import JwksTokenVerifier  # noqa: E402
from ai_service.mcp_server.backend import ErpBackend  # noqa: E402
from ai_service.mcp_server.claves_demo import (  # noqa: E402
    MAX_FAILURES, PREFIX, DemoAwareResolver, DemoAwareVerifier, DemoKeyStore, check_store, digest,
)
from ai_service.mcp_server.config import HttpSettings, McpSettings  # noqa: E402
from ai_service.mcp_server.erp_identity import ErpIdentityResolver, module_permissions  # noqa: E402
from ai_service.mcp_server.http_app import build_http_app  # noqa: E402
from ai_service.mcp_server.limits import QueryLimiter  # noqa: E402
from ai_service.mcp_server.server import build_server, oauth_identity  # noqa: E402

KNOWN = frozenset(module_permissions())
K_OPER, K_DOC, K_OFF, K_OLD, K_REV = (PREFIX + n * 12 for n in ("oper", "doce", "off0", "old0", "rev0"))


def record(key_id, secret, user, estado="activa", expira=None, modulos=("ventas", "inventario")):
    return {"id": key_id, "etiqueta": key_id, "usuario_erp": user, "modulos": list(modulos),
            "sha256": digest(secret) if estado != "revocada" else "", "estado": estado, "ttl_horas": 24,
            "activada_en": time.time(), "expira_en": expira, "creada_en": time.time()}


class DemoKeysFlowTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "claves_demo.json"
        self.write([record("operador", K_OPER, 90001), record("docente", K_DOC, 90002, modulos=("ventas",)),
                    record("apagada", K_OFF, 90003, estado="inactiva"),
                    record("vieja", K_OLD, 90004, expira=time.time() - 1),
                    record("revocada", K_REV, 90005, estado="revocada")])
        self.store = DemoKeyStore(self.path)
        self.fastapi = FakeFastApi()
        backend = ErpBackend(McpSettings(backend_url="http://127.0.0.1:8002", user_id=None, modules=(), timeout_s=55.0,
                                         token="ab" * 32, identity_key=bytes.fromhex("33" * 32)), self.fastapi)
        self.neon = FakeNeon({1: ADMIN})
        resolver = DemoAwareResolver(ErpIdentityResolver({(ISSUER, SUB): 1}, self.neon), self.store, KNOWN)
        self.verifier = DemoAwareVerifier(JwksTokenVerifier(oauth_settings(), key_resolver), self.store, RESOURCE)
        server = build_server(backend, transport="streamable-http", limiter=QueryLimiter(5, 1),
                              identity=oauth_identity(resolver), identity_mode="OAuth + claves demo",
                              token_verifier=self.verifier,
                              auth=AuthSettings(issuer_url=ISSUER, resource_server_url=RESOURCE, validate_token_resource=True))
        self.client = TestClient(build_http_app(server, HttpSettings()), base_url="http://localhost:8100",
                                 raise_server_exceptions=False)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def write(self, claves):
        self.path.write_text(json.dumps({"version": 1, "claves": claves}), encoding="utf-8")
        time.sleep(0.01)

    def rpc(self, method, params, bearer):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {"name": "pruebas", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {}}
        body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**params, "_meta": meta}}
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": method}
        if method == "tools/call":
            headers["Mcp-Name"] = params["name"]
        if bearer is not None:
            headers["Authorization"] = f"Bearer {bearer}"
        return self.client.post("/mcp", content=json.dumps(body), headers=headers)

    def ask(self, bearer):
        return self.rpc("tools/call", {"name": "consultar_erp", "arguments": {"pregunta": "¿Cuánto se facturó?"}}, bearer)

    def test_sin_autenticacion_401_con_metadatos_oauth(self):
        r = self.ask(None)
        self.assertEqual(r.status_code, 401)
        self.assertIn("resource_metadata=", r.headers["www-authenticate"])

    def test_claves_invalidas_nunca_llegan_a_las_herramientas(self):
        for raw in (PREFIX + "x" * 43, K_OFF, K_OLD, K_REV, PREFIX):
            with self.subTest(clave=raw[:16]):
                self.assertEqual(self.ask(raw).status_code, 401)
        self.assertEqual(self.fastapi.calls, [])

    def test_clave_activa_lista_herramientas_y_consulta_con_su_identidad(self):
        tools = self.rpc("tools/list", {}, K_OPER).json()["result"]["tools"]
        self.assertTrue({"estado_mcp", "estado_erp", "consultar_erp"} <= {t["name"] for t in tools})
        result = self.ask(K_OPER).json()["result"]
        self.assertFalse(result.get("isError", False))
        sent = self.fastapi.calls[0]
        self.assertEqual(sent["body"]["usuario"]["id"], 90001)  # identidad demo, no el piloto ADMIN
        self.assertEqual(sent["body"]["usuario"]["rol"], "contador_demo")
        self.assertNotIn(K_OPER, json.dumps(sent))  # la clave nunca llega a FastAPI
        self.assertEqual(self.neon.calls, [])  # no se consulta la vista de pilotos

    def test_una_clave_no_obtiene_permisos_de_otra(self):
        self.ask(K_DOC)
        sent = self.fastapi.calls[0]
        self.assertEqual(sent["body"]["usuario"]["id"], 90002)
        identity = json.dumps(sent["headers"])
        self.assertNotIn("90001", identity)

    def test_desactivar_y_revocar_surten_efecto_sin_reiniciar(self):
        self.assertFalse(self.ask(K_DOC).json()["result"].get("isError", False))
        self.write([record("operador", K_OPER, 90001), record("docente", K_DOC, 90002, estado="inactiva")])
        self.assertEqual(self.ask(K_DOC).status_code, 401)
        self.assertFalse(self.ask(K_OPER).json()["result"].get("isError", False))  # independientes

    def test_caducidad_durante_la_sesion(self):
        self.write([record("docente", K_DOC, 90002, expira=time.time() + 0.5)])
        self.assertFalse(self.ask(K_DOC).json()["result"].get("isError", False))
        time.sleep(0.6)
        self.assertEqual(self.ask(K_DOC).status_code, 401)

    def test_oauth_workos_sigue_igual(self):
        result = self.ask(token()).json()["result"]
        self.assertFalse(result.get("isError", False))
        self.assertEqual(self.fastapi.calls[0]["body"]["usuario"]["id"], 1)
        self.assertEqual(len(self.neon.calls), 1)  # OAuth sigue verificando en la vista
        for raw in (token(sub="user_01OTRO"),):
            self.assertTrue(self.ask(raw).json()["result"].get("isError"))

    def test_bloqueo_tras_rafaga_de_claves_incorrectas(self):
        for _ in range(MAX_FAILURES):
            self.ask(PREFIX + "y" * 43)
        self.assertEqual(self.ask(K_OPER).status_code, 401)  # bloqueadas temporalmente
        self.assertFalse(self.ask(token()).json()["result"].get("isError", False))  # OAuth no se bloquea

    def test_almacen_rechaza_identidades_piloto_y_modulos_desconocidos(self):
        self.write([record("mala", K_OPER, 1), record("rara", K_DOC, 90002, modulos=("nomina",))])
        errors = check_store(DemoKeyStore(self.path), {1}, {"1", "90002"}, KNOWN)
        self.assertEqual(len(errors), 2)
        self.assertIn("reutiliza un usuario piloto", errors[0])
        self.assertIn("módulos vacíos o desconocidos", errors[1])
        self.assertTrue(any("AI_MCP_ALLOWED_USER_IDS" in e for e in check_store(DemoKeyStore(self.path), {7}, {"1"}, KNOWN)))

    def test_registros_sin_claves(self):
        with self.assertLogs("ai_service.mcp.claves_demo", level="WARNING") as logs:
            self.ask(PREFIX + "z" * 43)
        self.assertNotIn(PREFIX + "z" * 43, "\n".join(logs.output))
