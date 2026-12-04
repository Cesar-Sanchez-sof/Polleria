from __future__ import annotations

import unittest
from decimal import Decimal
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

_evaluate_agents = import_module(f"{__package__}.evaluate_agents")
ANSI_BLUE = _evaluate_agents.ANSI_BLUE
ANSI_CYAN = _evaluate_agents.ANSI_CYAN
ANSI_GREEN = _evaluate_agents.ANSI_GREEN
ANSI_PURPLE = _evaluate_agents.ANSI_PURPLE
ANSI_RED = _evaluate_agents.ANSI_RED
ANSI_RESET = _evaluate_agents.ANSI_RESET
ANSI_YELLOW = _evaluate_agents.ANSI_YELLOW
canonical_rows = _evaluate_agents.canonical_rows
configured_gemini_test_api_keys = _evaluate_agents.configured_gemini_test_api_keys
evaluate_agent = _evaluate_agents.evaluate_agent
execution_results_match = _evaluate_agents.execution_results_match
format_result_rows = _evaluate_agents.format_result_rows
normalize_sql = _evaluate_agents.normalize_sql
randomized_gemini_test_api_keys = _evaluate_agents.randomized_gemini_test_api_keys
select_cases = _evaluate_agents.select_cases
valid_efficiency_score = _evaluate_agents.valid_efficiency_score
write_reports = _evaluate_agents.write_reports
from agents_service.agent_sql.config import GeminiSqlSettings


class EvaluationMetricTests(unittest.TestCase):
    def test_configured_gemini_test_keys_skip_blanks_and_prefer_environment(self) -> None:
        self.assertEqual(
            configured_gemini_test_api_keys(
                {"GEMINI_API_KEY_TEST_1": " ", "GEMINI_API_KEY_TEST_3": "from-env"},
                {
                    "GEMINI_API_KEY_TEST_1": "from-file",
                    "GEMINI_API_KEY_TEST_2": " ",
                    "GEMINI_API_KEY_TEST_3": "from-file",
                    "GEMINI_API_KEY_TEST_5": "last",
                },
            ),
            (
                ("GEMINI_API_KEY_TEST_1", "from-file"),
                ("GEMINI_API_KEY_TEST_3", "from-env"),
                ("GEMINI_API_KEY_TEST_5", "last"),
            ),
        )

    def test_gemini_test_key_order_is_shuffled_without_dropping_keys(self) -> None:
        keys = (
            ("GEMINI_API_KEY_TEST_1", "key-one"),
            ("GEMINI_API_KEY_TEST_2", "key-two"),
            ("GEMINI_API_KEY_TEST_3", "key-three"),
        )

        with patch.object(
            _evaluate_agents.random,
            "shuffle",
            side_effect=lambda values: values.reverse(),
        ) as shuffle:
            shuffled = randomized_gemini_test_api_keys(keys)

        self.assertEqual(shuffled, tuple(reversed(keys)))
        self.assertEqual(set(shuffled), set(keys))
        shuffle.assert_called_once()

    def test_exact_match_normalizes_whitespace_and_trailing_semicolon(self) -> None:
        self.assertEqual(
            normalize_sql(" SELECT  a.id \nFROM public.account a; "),
            normalize_sql("SELECT a.id FROM public.account a"),
        )

    def test_select_cases_accepts_specific_numbers_in_requested_order(self) -> None:
        cases = [{"id": f"TEST-{index:03d}"} for index in range(1, 12)]

        selected, label = select_cases(
            cases,
            start_at=1,
            limit=None,
            case_numbers=[1, 5, 9, 11],
        )

        self.assertEqual([case["id"] for case in selected], ["TEST-001", "TEST-005", "TEST-009", "TEST-011"])
        self.assertEqual(label, "1, 5, 9, 11")

    def test_select_cases_rejects_duplicate_out_of_range_and_mixed_options(self) -> None:
        cases = [{"id": f"TEST-{index:03d}"} for index in range(1, 4)]
        for numbers, limit, error in (
            ([1, 1], None, "repetidos"),
            ([4], None, "superan el total"),
            ([1], 2, "no se puede combinar"),
        ):
            with self.subTest(numbers=numbers, limit=limit), self.assertRaisesRegex(ValueError, error):
                select_cases(cases, start_at=1, limit=limit, case_numbers=numbers)

    def test_execution_comparison_ignores_row_order_and_column_labels(self) -> None:
        generated = [{"generated_name": "A", "total": "1.00"}, {"generated_name": "B", "total": "2"}]
        gold = [{"name": "B", "sum": Decimal("2.0")}, {"name": "A", "sum": Decimal("1")}]

        self.assertEqual(canonical_rows(generated), canonical_rows(gold))

    def test_execution_comparison_preserves_duplicate_rows(self) -> None:
        self.assertNotEqual(
            canonical_rows([{"value": "A"}, {"value": "A"}]),
            canonical_rows([{"value": "A"}]),
        )

    def test_execution_comparison_allows_extra_projected_columns(self) -> None:
        gold = [{"name": "Pollo entero de prueba", "unidades": "20.00"}]
        generated = [
            {
                "producto_id": "21",
                "producto": "Pollo entero de prueba",
                "unidades_recibidas": "20.00",
            }
        ]

        self.assertTrue(execution_results_match(gold, generated))

    def test_execution_comparison_requires_matching_values_and_row_counts(self) -> None:
        gold = [{"name": "Pollo", "unidades": "20.00"}]

        self.assertFalse(
            execution_results_match(
                gold,
                [{"producto": "Pollo", "unidades_recibidas": "19.00"}],
            )
        )
        self.assertFalse(
            execution_results_match(
                gold,
                [
                    {"producto": "Pollo", "unidades_recibidas": "20.00"},
                    {"producto": "Extra", "unidades_recibidas": "1.00"},
                ],
            )
        )
        self.assertFalse(
            execution_results_match(
                [{"value": "A"}, {"value": "A"}],
                [{"value": "A"}, {"value": "B"}],
            )
        )

    def test_valid_efficiency_score_requires_correct_result_and_timing(self) -> None:
        self.assertEqual(valid_efficiency_score(4.0, 1.0, True), 1.0)
        self.assertEqual(valid_efficiency_score(1.0, 4.0, True), 0.5)
        self.assertEqual(valid_efficiency_score(1.0, 4.0, False), 0.0)
        self.assertEqual(valid_efficiency_score(1.0, 0.0, False), 0.0)
        self.assertIsNone(valid_efficiency_score(None, 1.0, True))

    def test_evaluate_agent_scores_and_displays_both_queries_without_network(self) -> None:
        expected_sql = "SELECT 1 AS total"
        answer = SimpleNamespace(
            sql=expected_sql,
            columnas=["total"],
            filas=[["1"]],
        )
        agent = SimpleNamespace(
            last_sql_execution_seconds=0.000001,
            last_token_usage={"total_tokens": 12, "prompt_tokens": 10, "completion_tokens": 2},
            permitted_tables=lambda *_: set(),
            build_prompt=lambda *_: "",
            answer=lambda *_: answer,
        )
        builder = lambda **_: agent
        validator = SimpleNamespace(
            validate=lambda sql, _: SimpleNamespace(
                approved=True,
                normalized_sql=sql,
                reasons=[],
            )
        )
        executor = SimpleNamespace(
            execute_authorized=lambda *_: [{"gold_total": Decimal("1.0")}],
        )
        settings = SimpleNamespace(api_key="test-key", readonly_dsn="test-dsn")

        with patch.object(_evaluate_agents, "_build_gold_executor", return_value=(validator, executor)):
            with patch("builtins.print") as print_mock:
                result = evaluate_agent(
                    "gemini",
                    builder,
                    settings,
                    [{"id": "test-1", "question": "count", "expected_sql": expected_sql}],
                )

        case_result = result["cases"][0]
        self.assertTrue(case_result["exact_match"])
        self.assertTrue(case_result["execution_accuracy"])
        self.assertEqual(case_result["gold_rows"], [{"gold_total": Decimal("1.0")}])
        self.assertEqual(case_result["generated_rows"], [{"total": "1"}])
        self.assertEqual(case_result["ves"], 1.0)
        self.assertIsNone(result["test_suite_accuracy"])
        printed = "\n".join(str(call.args[0]) for call in print_mock.call_args_list)
        self.assertIn("Pregunta: count", printed)
        self.assertIn(f"SQL gold:\n{expected_sql}", printed)
        self.assertIn(f"SQL generada:\n{expected_sql}", printed)
        self.assertIn(f"{ANSI_PURPLE}  Respuesta SQL gold:\n", printed)
        self.assertIn('"gold_total": "1.0"', printed)
        self.assertIn(f"{ANSI_CYAN}  Respuesta SQL generada:\n", printed)
        self.assertIn('"total": "1"', printed)
        case_line = print_mock.call_args_list[0].args[0]
        self.assertIn(f"{ANSI_GREEN}EX=OK{ANSI_RESET}", case_line)
        self.assertIn(f"{ANSI_BLUE}tiempo=", case_line)

    def test_gemini_rotates_test_keys_every_ten_cases_without_waiting(self) -> None:
        expected_sql = "SELECT 1 AS total"
        answer = SimpleNamespace(sql=expected_sql, columnas=["total"], filas=[["1"]])
        agent = SimpleNamespace(
            last_sql_execution_seconds=0.000001,
            last_token_usage=None,
            permitted_tables=lambda *_: set(),
            build_prompt=lambda *_: "",
            answer=lambda *_: answer,
        )
        used_keys = []

        def builder(*, settings):
            used_keys.append(settings.api_key)
            return agent

        validator = SimpleNamespace(
            validate=lambda sql, _: SimpleNamespace(approved=True, normalized_sql=sql, reasons=[])
        )
        executor = SimpleNamespace(execute_authorized=lambda *_: [{"total": Decimal("1")}])
        settings = GeminiSqlSettings(api_key="test-key-1", readonly_dsn="postgresql://test")
        cases = [
            {"id": f"case-{index}", "question": "count", "expected_sql": expected_sql}
            for index in range(61)
        ]
        api_keys = tuple(
            (f"GEMINI_API_KEY_TEST_{index}", f"test-key-{index}")
            for index in range(1, 6)
        )

        with patch.object(_evaluate_agents, "_build_gold_executor", return_value=(validator, executor)):
            with patch.object(_evaluate_agents.time, "sleep") as sleep_mock:
                with patch("builtins.print"):
                    evaluate_agent("gemini", builder, settings, cases, gemini_api_keys=api_keys)

        self.assertEqual(
            used_keys,
            ["test-key-1", "test-key-2", "test-key-3", "test-key-4", "test-key-5", "test-key-1", "test-key-2"],
        )
        sleep_mock.assert_not_called()

    def test_groq_tag_and_failed_metrics_use_requested_colors(self) -> None:
        answer = SimpleNamespace(
            sql="SELECT 1 AS total",
            columnas=["total"],
            filas=[["1"]],
        )
        agent = SimpleNamespace(
            last_sql_execution_seconds=0.01,
            last_token_usage=None,
            permitted_tables=lambda *_: set(),
            build_prompt=lambda *_: "",
            answer=lambda *_: answer,
        )
        validator = SimpleNamespace(
            validate=lambda sql, _: SimpleNamespace(
                approved=True,
                normalized_sql=sql,
                reasons=[],
            )
        )
        executor = SimpleNamespace(execute_authorized=lambda *_: [{"gold_total": Decimal("2")}])
        settings = SimpleNamespace(api_key="test-key", readonly_dsn="test-dsn")

        with patch.object(_evaluate_agents, "_build_gold_executor", return_value=(validator, executor)):
            with patch("builtins.print") as print_mock:
                evaluate_agent(
                    "groq",
                    lambda **_: agent,
                    settings,
                    [{"id": "test-1", "question": "count", "expected_sql": "SELECT 2"}],
                )

        case_line = print_mock.call_args_list[0].args[0]
        self.assertIn(f"{ANSI_YELLOW}[groq]{ANSI_RESET}", case_line)
        self.assertIn(f"{ANSI_RED}EX=X{ANSI_RESET}", case_line)
        self.assertIn(f"{ANSI_BLUE}tiempo=", case_line)

    def test_format_result_rows_distinguishes_empty_from_unexecuted(self) -> None:
        self.assertEqual(format_result_rows([]), "[]")
        self.assertEqual(format_result_rows(None), "[NO EJECUTADA]")

    def test_write_reports_accumulates_cases_and_replaces_matching_ids(self) -> None:
        def result(case_id: str, generated_sql: str) -> dict:
            case = {
                "id": case_id,
                "question": f"¿Cuál es el total de {case_id}?",
                "expected_sql": f"SELECT {case_id}",
                "generated_sql": generated_sql,
                "gold_rows": [{"gold_total": Decimal("1.0")}],
                "generated_rows": [{"total": generated_sql}],
                "exact_match": False,
                "execution_succeeded": True,
                "execution_accuracy": True,
                "ves": 0.5,
                "elapsed_seconds": 1.0,
                "sql_execution_seconds": 0.5,
                "gold_execution_seconds": 0.5,
            }
            return {
                "agent": "gemini",
                "interrupted": False,
                "cases": [case],
            }

        with TemporaryDirectory() as temp_dir:
            reports_dir = Path(temp_dir) / "reports"
            initial_result = result("TEST-003", "SELECT 3")
            initial_result["cases"].append(result("TEST-001", "SELECT old")["cases"][0])
            initial_result["cases"].append(result("TEST-002", "SELECT 2")["cases"][0])
            write_reports([initial_result], reports_dir, report_number=4)
            report_path = reports_dir / "4_report_gemini_flash_3.5_lite.md"
            legacy_markdown = "\n".join(
                line
                for line in report_path.read_text(encoding="utf-8").splitlines()
                if not line.startswith("<!-- sql-agent-case ")
            )
            report_path.write_text(legacy_markdown, encoding="utf-8")
            updated_result = result("TEST-001", "SELECT updated")
            updated_result["cases"].append(result("TEST-003", "SELECT 3")["cases"][0])
            markdown_paths = write_reports([updated_result], reports_dir, report_number=4)

            report = report_path.read_text(encoding="utf-8")
            generated_json = list(Path(temp_dir).rglob("*.json"))

        self.assertEqual(markdown_paths, [reports_dir / "4_report_gemini_flash_3.5_lite.md"])
        self.assertEqual(generated_json, [])
        self.assertIn("**Pregunta**\n\n¿Cuál es el total de TEST-001?", report)
        self.assertEqual(report.count("<summary>TEST-001"), 1)
        self.assertIn("SELECT updated", report)
        self.assertIn('"gold_total": "1.0"', report)
        self.assertIn('"total": "SELECT updated"', report)
        self.assertIn("TEST-002", report)
        self.assertIn("TEST-003", report)
        self.assertIn("| Agente | Casos | EX | VES | Correctas | Incorrectas | Errores | Ejecutadas |", report)
        self.assertIn("| gemini flash 3.5 lite |", report)
        self.assertIn("| 3 | 100.00% | 0.50 | 3 |", report)
        self.assertIn("<summary>TEST-001 — EX=True, VES=0.50</summary>", report)
        self.assertNotIn("| EM |", report)
        self.assertNotIn("| TS |", report)
        self.assertIn("- **Desglose de ejecución**:", report)
        self.assertIn("| 3 | 0 | 0 | 3 |", report)
        self.assertLess(report.index("<summary>TEST-001"), report.index("<summary>TEST-002"))
        self.assertLess(report.index("<summary>TEST-002"), report.index("<summary>TEST-003"))

    def test_write_reports_keeps_numbers_isolated_and_does_not_restore_deleted_report(self) -> None:
        def result(case_id: str) -> dict:
            return {
                "agent": "gemini",
                "interrupted": False,
                "cases": [
                    {
                        "id": case_id,
                        "expected_sql": "SELECT 1",
                        "generated_sql": "SELECT 1",
                        "gold_rows": [],
                        "generated_rows": [],
                        "exact_match": True,
                        "execution_succeeded": True,
                        "execution_accuracy": True,
                        "ves": 1.0,
                    }
                ],
            }

        with TemporaryDirectory() as temp_dir:
            reports_dir = Path(temp_dir) / "reports"
            write_reports([result("TEST-001")], reports_dir, report_number=1)
            write_reports([result("TEST-002")], reports_dir, report_number=2)
            write_reports([result("TEST-003")], reports_dir, report_number=2)

            report_one_path = reports_dir / "1_report_gemini_flash_3.5_lite.md"
            report_two_markdown = reports_dir / "2_report_gemini_flash_3.5_lite.md"
            report_one = report_one_path.read_text(encoding="utf-8")
            accumulated_report_two = report_two_markdown.read_text(encoding="utf-8")
            report_two_markdown.unlink()
            write_reports([result("TEST-004")], reports_dir, report_number=2)
            reset_report_two = report_two_markdown.read_text(encoding="utf-8")

        self.assertIn("<summary>TEST-001", report_one)
        self.assertIn("<summary>TEST-002", accumulated_report_two)
        self.assertIn("<summary>TEST-003", accumulated_report_two)
        self.assertNotIn("<summary>TEST-002", reset_report_two)
        self.assertNotIn("<summary>TEST-003", reset_report_two)
        self.assertIn("<summary>TEST-004", reset_report_two)

    def test_write_reports_protects_unreadable_existing_markdown(self) -> None:
        with TemporaryDirectory() as temp_dir:
            reports_dir = Path(temp_dir) / "reports"
            reports_dir.mkdir()
            existing_markdown = reports_dir / "3_report_gemini_flash_3.5_lite.md"
            existing_markdown.write_text("existing report", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "no corresponde al agente"):
                write_reports(
                    [{"agent": "gemini", "interrupted": False, "cases": []}],
                    reports_dir,
                    report_number=3,
                )

            self.assertEqual(existing_markdown.read_text(encoding="utf-8"), "existing report")


if __name__ == "__main__":
    unittest.main()
