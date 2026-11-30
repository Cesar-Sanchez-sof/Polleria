"""Canal MCP de la API: credenciales propias del servidor MCP, independientes del proxy del ERP.

El token interno determina el canal (``proxy`` o ``mcp``) y cada canal verifica P-9 con su clave y su
emisor (``polleria-erp`` / ``polleria-mcp``); nunca cruzados. El canal MCP solo existe con sus tres
variables, solo en ``POST /v1/queries`` y solo para ``AI_MCP_ALLOWED_USER_IDS``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import replace
from types import SimpleNamespace

from starlette.testclient import TestClient

from guards import GuardedTestCase

from ai_service.audit.masking import HMAC_KEY_ENV_VAR
from ai_service.auth.identity import IDENTITY_HEADER, ISSUER, MCP_ISSUER, IdentityError, verify_identity_assertion
from ai_service.config.settings import (
    DIAGNOSTICS_VAR,
    ENV_VAR,
    IDENTITY_KEY_VAR,
    MCP_IDENTITY_KEY_VAR,
    MCP_TOKEN_VAR,
    MCP_USERS_VAR,
    TOKEN_VAR,
    ServiceConfigError,
    load_service_settings,
)
from ai_service.http.app import create_app
from ai_service.http.routes import DIAGNOSTICS_HEADER, TOKEN_HEADER, log_outcome

ROLE = "contador_demo"


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def sign(key: bytes, *, issuer: str, user_id: int, trace: str, now: int | None = None, rol: str = ROLE) -> str:
    now = int(time.time()) if now is None else now
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps({"iss": issuer, "aud": "ai-service", "sub": str(user_id), "rol": rol, "jti": trace,
                           "iat": now, "exp": now + 60}).encode())
    return f"{head}.{body}.{b64(hmac.new(key, f'{head}.{body}'.encode(), hashlib.sha256).digest())}"


class SpyOrchestrator:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def handle(self, payload, *, authorization=None, **extra):
        from ai_service.http.schemas import QueryResponse
        from ai_service.orchestrator.pipeline import PipelineOutcome

        self.calls.append({"authorization": authorization, **extra})
        body = json.loads(payload)
        return PipelineOutcome(200, QueryResponse(id_traza=body["id_traza"], estado="sin_datos", texto="Sin datos."))


class SpyAgent:
    def __init__(self) -> None:
        self.calls = 0

    def answer(self, query, authorization):  # pragma: no cover - nunca debe llegar con el canal MCP
        self.calls += 1
        raise AssertionError("el agente no debe recibir el canal MCP")


def base_env(**overrides) -> dict:
    env = {ENV_VAR: "development", TOKEN_VAR: secrets.token_hex(32), HMAC_KEY_ENV_VAR: secrets.token_hex(32),
           IDENTITY_KEY_VAR: secrets.token_hex(32), MCP_TOKEN_VAR: secrets.token_hex(32),
           MCP_IDENTITY_KEY_VAR: secrets.token_hex(32), MCP_USERS_VAR: "7"}
    env.update(overrides)
    return {k: v for k, v in env.items() if v is not None}


class McpChannelApiTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.env = base_env(**{DIAGNOSTICS_VAR: "1"})
        self.settings = load_service_settings(self.env)
        self.proxy_key = bytes.fromhex(self.env[IDENTITY_KEY_VAR])
        self.mcp_key = bytes.fromhex(self.env[MCP_IDENTITY_KEY_VAR])
        self.spy, self.agent = SpyOrchestrator(), SpyAgent()
        app = create_app(self.settings, self.spy)  # develop: los agentes Gemini/Groq viven en agents-service
        self.client = TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def post(self, *, token: str, identity: str | None, user_id: int = 7, trace: str = "mcp-0123456789abcdef",
             path: str = "/v1/queries", headers: dict | None = None):
        body = {"id_traza": trace, "usuario": {"id": user_id, "rol": ROLE}, "mensaje": "¿Cuántas mesas hay?",
                "contexto": None, "historial": [], "fecha_referencia_lima": "2026-11-01"}
        sent = {TOKEN_HEADER: token, "Content-Type": "application/json", **(headers or {})}
        if identity is not None:
            sent[IDENTITY_HEADER] = identity
        return self.client.post(path, content=json.dumps(body), headers=sent)

    def mcp(self, **kwargs):
        trace = kwargs.pop("trace", "mcp-0123456789abcdef")
        user_id = kwargs.pop("user_id", 7)
        identity = kwargs.pop("identity", sign(self.mcp_key, issuer=MCP_ISSUER, user_id=user_id, trace=trace))
        return self.post(token=self.env[MCP_TOKEN_VAR], identity=identity, user_id=user_id, trace=trace, **kwargs)

    def test_mcp_channel_accepted_with_its_own_credentials(self) -> None:
        response = self.mcp()
        self.assertEqual(response.status_code, 200)
        authorization = self.spy.calls[0]["authorization"]
        self.assertEqual((authorization.origen, authorization.autenticado, authorization.rol), ("erp-session", True, ROLE))

    def test_proxy_channel_unchanged(self) -> None:
        trace = "erp-0123456789abcdef"
        response = self.post(token=self.env[TOKEN_VAR], identity=sign(self.proxy_key, issuer=ISSUER, user_id=8, trace=trace),
                             user_id=8, trace=trace)
        self.assertEqual(response.status_code, 200)  # el usuario 8 no está en la lista del MCP: no le afecta

    def test_crossed_tokens_keys_and_issuers_are_rejected(self) -> None:
        trace = "mcp-0123456789abcdef"
        mcp_token, proxy_token = self.env[MCP_TOKEN_VAR], self.env[TOKEN_VAR]
        cases = {
            "token MCP + aserción del proxy": (mcp_token, sign(self.proxy_key, issuer=ISSUER, user_id=7, trace=trace)),
            "token MCP + clave MCP con emisor del proxy": (mcp_token, sign(self.mcp_key, issuer=ISSUER, user_id=7, trace=trace)),
            "token MCP + clave del proxy con emisor MCP": (mcp_token, sign(self.proxy_key, issuer=MCP_ISSUER, user_id=7, trace=trace)),
            "token del proxy + aserción MCP": (proxy_token, sign(self.mcp_key, issuer=MCP_ISSUER, user_id=7, trace=trace)),
            "token MCP sin aserción": (mcp_token, None),
            "token MCP + aserción vencida": (mcp_token, sign(self.mcp_key, issuer=MCP_ISSUER, user_id=7, trace=trace,
                                                             now=int(time.time()) - 600)),
            "token desconocido + aserción MCP": (secrets.token_hex(32), sign(self.mcp_key, issuer=MCP_ISSUER, user_id=7, trace=trace)),
        }
        for name, (token, identity) in cases.items():
            with self.subTest(name):
                response = self.post(token=token, identity=identity, trace=trace)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["error"], "No autorizado.")
        self.assertEqual(self.spy.calls, [])

    def test_mcp_user_must_be_allowed(self) -> None:
        response = self.mcp(user_id=8)  # aserción MCP válida, pero el usuario no está en AI_MCP_ALLOWED_USER_IDS
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.spy.calls, [])

    def test_agents_never_accept_the_mcp_channel(self) -> None:
        # En develop los agentes se trasladaron a agents-service: ai-service ya no expone /v1/agent/queries.
        response = self.mcp(path="/v1/agent/queries")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.agent.calls, 0)

    def test_mcp_cannot_request_diagnostics(self) -> None:
        response = self.mcp(headers={DIAGNOSTICS_HEADER: "1"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("diagnostics", self.spy.calls[0])
        self.assertNotIn("diagnostico", response.json())

    def test_evaluator_list_still_applies(self) -> None:
        # El perfil de evaluación completo exige modelos reales; aquí solo se añade su lista de cuentas.
        settings = replace(self.settings, mcp_allowed_user_ids=frozenset({7, 9}), eval_allowed_user_ids=frozenset({9}))
        with TestClient(create_app(settings, self.spy), base_url="http://127.0.0.1", raise_server_exceptions=False) as client:
            self.client = client
            self.assertEqual(self.mcp(user_id=7).status_code, 403)  # permitido para el MCP, pero no evaluador
            self.assertEqual(self.mcp(user_id=9).status_code, 200)
        self.assertEqual(len(self.spy.calls), 1)


class McpChannelConfigTests(GuardedTestCase):
    def test_disabled_without_variables(self) -> None:
        settings = load_service_settings(base_env(**{MCP_TOKEN_VAR: None, MCP_IDENTITY_KEY_VAR: None, MCP_USERS_VAR: None}))
        self.assertIsNone(settings.mcp_token)
        self.assertIsNone(settings.channel_for(secrets.token_hex(32)))
        self.assertIn("mcp=inactivo", repr(settings))

    def test_enabled_settings_hide_secrets(self) -> None:
        env = base_env()
        settings = load_service_settings(env)
        self.assertEqual(settings.channel_for(env[MCP_TOKEN_VAR]), "mcp")
        self.assertEqual(settings.channel_for(env[TOKEN_VAR]), "proxy")
        self.assertEqual(settings.mcp_allowed_user_ids, frozenset({7}))
        for name in (MCP_TOKEN_VAR, MCP_IDENTITY_KEY_VAR):
            self.assertNotIn(env[name], repr(settings))

    def test_invalid_configurations_fail_safely(self) -> None:
        shared = secrets.token_hex(32)
        cases = {
            "solo el token": {MCP_IDENTITY_KEY_VAR: None, MCP_USERS_VAR: None},
            "sin usuarios": {MCP_USERS_VAR: None},
            "sin P-9": {IDENTITY_KEY_VAR: None},
            "token no hexadecimal": {MCP_TOKEN_VAR: "zz" * 32},
            "clave corta": {MCP_IDENTITY_KEY_VAR: "11" * 8},
            "token igual al del proxy": {MCP_TOKEN_VAR: shared, TOKEN_VAR: shared},
            "clave igual a la del proxy": {MCP_IDENTITY_KEY_VAR: shared, IDENTITY_KEY_VAR: shared},
            "token igual a la clave MCP": {MCP_TOKEN_VAR: shared, MCP_IDENTITY_KEY_VAR: shared},
            "usuarios no válidos": {MCP_USERS_VAR: "7,admin"},
        }
        for name, overrides in cases.items():
            with self.subTest(name), self.assertRaises(ServiceConfigError) as raised:
                load_service_settings(base_env(**overrides))
            self.assertNotIn(shared, str(raised.exception))

    def test_trace_log_records_the_channel(self) -> None:
        audit = SimpleNamespace(id_traza="mcp-0123456789abcdef", estado="respondida", intencion=None, codigos_rechazo=[],
                                plantilla_sql=None, filas=1, versiones={})
        with self.assertLogs("ai_service.trace", level="INFO") as logs:
            log_outcome(SimpleNamespace(audit=audit, trace=None, status_code=200), canal="mcp")
        self.assertIn('"canal": "mcp"', logs.output[0])

    def test_mcp_issuer_requires_its_own_key(self) -> None:
        key = secrets.token_bytes(32)
        trace = "mcp-0123456789abcdef"
        token = sign(key, issuer=MCP_ISSUER, user_id=7, trace=trace)
        params = dict(key=key, trace_id=trace, user_id=7, rol=ROLE, now=time.time())
        self.assertEqual(verify_identity_assertion(token, **params, issuer=MCP_ISSUER).user_id, 7)
        with self.assertRaises(IdentityError) as raised:
            verify_identity_assertion(token, **params)  # emisor por defecto: el del proxy
        self.assertEqual(raised.exception.code, "BAD_ISSUER")
