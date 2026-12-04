"""Allowlisted terminal commands and authenticated evaluation-job endpoints."""

from __future__ import annotations

import json
import secrets
import time
from unittest.mock import Mock, patch

from guards import GuardedTestCase
from starlette.testclient import TestClient

from agents_service.auth.identity import IDENTITY_HEADER
from agents_service.config.settings import AgentsServiceSettings
from agents_service.evaluation.runner import (
    EvaluationRun,
    EvaluationRunNotFound,
    InvalidEvaluationCommand,
    _RUNS,
    cancel_evaluation,
    get_evaluation,
    parse_evaluation_command,
)
from agents_service.http.app import create_app
from agents_service.http.routes import TOKEN_HEADER
from test_identity import claims, sign

PREFIX = "python -m test.agents.text-to-sql.evaluate_agents"


class EvaluationCommandTests(GuardedTestCase):
    def test_builds_only_allowlisted_evaluator_arguments(self) -> None:
        command = (
            f"{PREFIX} --provider gemini --report-number 4 "
            "--start-at 11 --limit 10"
        )
        self.assertEqual(
            parse_evaluation_command(command),
            ["--provider", "gemini", "--report-number", "4", "--start-at", "11", "--limit", "10"],
        )

    def test_accepts_specific_cases(self) -> None:
        command = f"{PREFIX} --provider groq --report-number 2 --cases 1 5 9"
        self.assertEqual(
            parse_evaluation_command(command),
            ["--provider", "groq", "--report-number", "2", "--cases", "1", "5", "9"],
        )

    def test_rejects_non_evaluation_commands_and_shell_injection(self) -> None:
        commands = (
            "python -c print(1)",
            f"{PREFIX} --provider gemini --report-number 1; whoami",
            f"{PREFIX} --provider gemini --report-number 1 --help",
            f"{PREFIX} --provider gemini --report-number 1 --limit 1 && echo unsafe",
        )
        for command in commands:
            with self.subTest(command=command), self.assertRaises(InvalidEvaluationCommand):
                parse_evaluation_command(command)

    def test_rejects_invalid_or_conflicting_options(self) -> None:
        commands = (
            f"{PREFIX} --provider other --report-number 1",
            f"{PREFIX} --provider gemini --report-number 0",
            f"{PREFIX} --provider gemini --report-number 1 --limit 351",
            f"{PREFIX} --provider gemini --report-number 1 --cases 1 --limit 1",
            f"{PREFIX} --provider gemini --report-number 1 --start-at 1 --cases 2",
            f"{PREFIX} --provider gemini --report-number 1 --cases 2 2",
            f"{PREFIX} --provider gemini --report-number 1 --provider groq",
        )
        for command in commands:
            with self.subTest(command=command), self.assertRaises(InvalidEvaluationCommand):
                parse_evaluation_command(command)


class EvaluationOwnershipTests(GuardedTestCase):
    def test_only_the_owner_can_read_or_cancel_a_run(self) -> None:
        run_id = "a" * 32
        process = Mock()
        run = EvaluationRun(
            run_id=run_id,
            owner_id=7,
            process=process,
            status="running",
            started_at="2026-01-01T00:00:00+00:00",
        )
        with patch.dict(_RUNS, {run_id: run}):
            with self.assertRaises(EvaluationRunNotFound):
                get_evaluation(run_id, 8)
            with self.assertRaises(EvaluationRunNotFound):
                cancel_evaluation(run_id, 8)

            self.assertEqual(get_evaluation(run_id, 7)["status"], "running")
            self.assertEqual(cancel_evaluation(run_id, 7)["status"], "running")
            self.assertTrue(run.cancel_requested)
            process.terminate.assert_called_once_with()


class EvaluationEndpointTests(GuardedTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.token = secrets.token_hex(32)
        self.identity_key = secrets.token_bytes(32)
        self.settings = AgentsServiceSettings(
            host="127.0.0.1",
            port=8002,
            internal_token=self.token,
            identity_key=self.identity_key,
            eval_allowed_user_ids=frozenset({7}),
        )
        self.client = TestClient(create_app(self.settings), raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def post(
        self,
        path: str,
        body: dict[str, object],
        *,
        user_id: int = 7,
        include_token: bool = True,
        include_identity: bool = True,
    ):
        trace_id = "eval-0123456789abcdef"
        request_body = {
            "id_traza": trace_id,
            "usuario": {"id": user_id, "rol": "ADMIN"},
            **body,
        }
        headers = {"Content-Type": "application/json"}
        if include_token:
            headers[TOKEN_HEADER] = self.token
        if include_identity:
            now = int(time.time())
            signed_claims = claims(
                iat=now,
                exp=now + 50,
                sub=str(user_id),
                rol="ADMIN",
                jti=trace_id,
            )
            headers[IDENTITY_HEADER] = sign(signed_claims, key=self.identity_key)
        return self.client.post(path, content=json.dumps(request_body), headers=headers)

    def test_start_requires_signed_identity_and_internal_token(self) -> None:
        body = {"command": f"{PREFIX} --provider gemini --report-number 1"}
        self.assertEqual(self.post("/v1/evaluations/start", body, include_token=False).status_code, 401)
        self.assertEqual(self.post("/v1/evaluations/start", body, include_identity=False).status_code, 401)

    def test_start_rejects_unallowlisted_users_and_commands(self) -> None:
        body = {"command": "python -c print(1)"}
        self.assertEqual(self.post("/v1/evaluations/start", body, user_id=8).status_code, 403)
        response = self.post("/v1/evaluations/start", body)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Solo se permite", response.json()["error"])

    def test_status_and_cancel_hide_unknown_runs(self) -> None:
        body = {"run_id": "a" * 32}
        status = self.post("/v1/evaluations/status", body)
        cancel = self.post("/v1/evaluations/cancel", body)
        self.assertEqual(status.status_code, 404)
        self.assertEqual(cancel.status_code, 404)
