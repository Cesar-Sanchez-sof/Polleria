# -*- coding: utf-8 -*-
"""Run Text-to-SQL evaluations against the configured Gemini and/or Groq agent."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from collections import Counter, deque
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from math import ceil
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
AGENTS_SRC = PROJECT_ROOT / "agents-service" / "src"
sys.path.insert(0, str(AGENTS_SRC))

from agents_service.agent_sql.assembly import (  # noqa: E402
    build_gemini_sql_agent,
    build_groq_sql_agent,
)
from agents_service.agent_sql.config import GeminiSqlConfigError  # noqa: E402
from agents_service.agent_sql.agent import ACCEPTED_ORIGIN, SYSTEM_PROMPT  # noqa: E402
from agents_service.config.settings import (  # noqa: E402
    ServiceConfigError,
    load_service_settings,
    read_dotenv_keys,
)
from agents_service.execution.postgres_readonly import (  # noqa: E402
    PostgresReadOnlyExecutor,
    psycopg_connection_factory,
)
from agents_service.http.schemas import QueryRequest, User  # noqa: E402
from agents_service.orchestrator.ports import AuthorizationContext  # noqa: E402
from agents_service.validation.allowlist import load_allowlist  # noqa: E402
from agents_service.validation.validator import SqlValidator  # noqa: E402

CASES_FILE = Path(__file__).with_name("benchmark_cases_350.json")
SERVICE_DOTENV_PATH = PROJECT_ROOT / "agents-service" / ".env"
ALLOWLIST_FILE = PROJECT_ROOT / "agents-service" / "knowledge" / "allowlist.readonly_erp.json"
GROQ_REQUESTS_PER_MINUTE = 30
GROQ_TOKENS_PER_MINUTE = 8_000
GROQ_RATE_WINDOW_SECONDS = 60.0
GROQ_INITIAL_TOKENS_PER_BYTE = 0.30
GROQ_INITIAL_COMPLETION_RESERVE = 256
GEMINI_BATCH_SIZE = 10
GEMINI_TEST_API_KEY_VARS = tuple(f"GEMINI_API_KEY_TEST_{index}" for index in range(1, 6))
ANSI_GREEN = "\033[32m"
ANSI_RED = "\033[31m"
ANSI_YELLOW = "\033[33m"
ANSI_BLUE = "\033[34m"
ANSI_PURPLE = "\033[35m"
ANSI_CYAN = "\033[36m"
ANSI_RESET = "\033[0m"

AGENT_DISPLAY_NAMES: dict[str, str] = {
    "groq": "chatgpt oss 120 b",
    "gemini": "gemini flash 3.5 lite",
}
AGENT_FILE_SLUGS: dict[str, str] = {
    "groq": "chatgpt_oss_120_b",
    "gemini": "gemini_flash_3.5_lite",
}


def agent_slug(agent: str) -> str:
    return AGENT_FILE_SLUGS.get(agent, agent.lower().replace(" ", "_"))


def colorize(text: str, color: str) -> str:
    return f"{color}{text}{ANSI_RESET}"


def metric_color(is_correct: bool | None) -> str:
    if is_correct is None:
        return ANSI_YELLOW
    return ANSI_GREEN if is_correct else ANSI_RED


def format_result_rows(rows: list[dict[str, Any]] | None) -> str:
    if rows is None:
        return "[NO EJECUTADA]"
    return json.dumps(rows, ensure_ascii=False, indent=2, default=str)


def configured_gemini_test_api_keys(
    env: dict[str, str], from_file: dict[str, str]
) -> tuple[tuple[str, str], ...]:
    """Return configured test keys in rotation order, without exposing their values."""
    return tuple(
        (name, value)
        for name in GEMINI_TEST_API_KEY_VARS
        if (value := env.get(name, "").strip() or from_file.get(name, "").strip())
    )


def randomized_gemini_test_api_keys(
    api_keys: tuple[tuple[str, str], ...],
) -> tuple[tuple[str, str], ...]:
    shuffled = list(api_keys)
    random.shuffle(shuffled)
    return tuple(shuffled)


class GroqQuotaLimiter:
    """Rolling-window limiter using provider usage to improve estimates for later prompts."""

    def __init__(self) -> None:
        self._events: deque[list[float]] = deque()
        self._tokens_per_byte = GROQ_INITIAL_TOKENS_PER_BYTE
        self._completion_reserve = GROQ_INITIAL_COMPLETION_RESERVE
        self._has_prompt_measurement = False

    def estimate(self, prompt: str) -> tuple[int, int]:
        prompt_bytes = len(prompt.encode("utf-8"))
        estimated_tokens = ceil(prompt_bytes * self._tokens_per_byte) + self._completion_reserve
        if estimated_tokens > GROQ_TOKENS_PER_MINUTE:
            raise ValueError("El prompt estimado excede el presupuesto de 8.000 tokens por minuto.")
        return prompt_bytes, estimated_tokens

    def acquire(self, estimated_tokens: int) -> list[float]:
        while True:
            now = time.monotonic()
            while self._events and now - self._events[0][0] >= GROQ_RATE_WINDOW_SECONDS:
                self._events.popleft()

            wait_seconds = 0.0
            if len(self._events) >= GROQ_REQUESTS_PER_MINUTE:
                wait_seconds = max(
                    wait_seconds,
                    self._events[0][0] + GROQ_RATE_WINDOW_SECONDS - now,
                )
            if sum(event[1] for event in self._events) + estimated_tokens > GROQ_TOKENS_PER_MINUTE:
                wait_seconds = max(
                    wait_seconds,
                    self._events[0][0] + GROQ_RATE_WINDOW_SECONDS - now,
                )
            if wait_seconds <= 0:
                event = [now, float(estimated_tokens)]
                self._events.append(event)
                return event

            print(
                f"[groq] Cuota TPM/RPM: esperando {wait_seconds:.1f} s "
                f"(estimado {estimated_tokens} tokens por solicitud).",
                flush=True,
            )
            time.sleep(wait_seconds)

    def record_usage(
        self,
        event: list[float],
        prompt_bytes: int,
        usage: dict[str, int] | None,
    ) -> None:
        if not usage:
            return
        total_tokens = usage.get("total_tokens")
        if isinstance(total_tokens, int) and total_tokens >= 0:
            event[1] = float(total_tokens)

        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
        if isinstance(prompt_tokens, int) and prompt_tokens >= 0 and prompt_bytes:
            measured_ratio = prompt_tokens / prompt_bytes
            adjusted_ratio = measured_ratio * 1.05
            if self._has_prompt_measurement:
                self._tokens_per_byte = max(self._tokens_per_byte, adjusted_ratio)
            else:
                self._tokens_per_byte = adjusted_ratio
                self._has_prompt_measurement = True
        if isinstance(completion_tokens, int) and completion_tokens >= 0:
            self._completion_reserve = max(
                GROQ_INITIAL_COMPLETION_RESERVE,
                ceil(completion_tokens * 1.25),
            )


def load_cases(path: Path = CASES_FILE, references_path: Path | None = None) -> list[dict[str, Any]]:
    """Load cases from the generated suite or a simple list-based JSON file."""
    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    cases = data.get("casos") if isinstance(data, dict) else data
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"{path} debe contener una lista no vacía de casos o una clave 'casos'.")

    references = None
    if references_path is not None:
        reference_data = json.loads(references_path.read_text(encoding="utf-8"))
        reference_cases = reference_data.get("casos") if isinstance(reference_data, dict) else reference_data
        if not isinstance(reference_cases, list):
            raise ValueError(f"{references_path} debe contener una lista de referencias.")
        references = {case["id"]: case for case in reference_cases}
        if len(references) != len(reference_cases):
            raise ValueError(f"{references_path} contiene IDs duplicados.")

    normalized = []
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise ValueError(f"El caso {index} no es un objeto JSON.")
        question = case.get("pregunta") or case.get("question") or case.get("query")
        expected_sql = case.get("sql_gold") or case.get("gold_sql") or case.get("expected_sql")
        reference = references.get(case.get("id")) if references is not None else None
        if reference is not None:
            if reference.get("pregunta") != question or not reference.get("sql_referencia"):
                raise ValueError(f"La referencia de {case.get('id')} no coincide con la pregunta.")
            expected_sql = reference["sql_referencia"]
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"El caso {index} no tiene pregunta/query válida.")
        if not isinstance(expected_sql, str) or not expected_sql.strip():
            raise ValueError(f"El caso {index} no tiene SQL de referencia válido.")
        normalized_case = {
                "id": case.get("id", f"case-{index:03d}"),
                "question": question.strip(),
                "expected_sql": expected_sql.strip(),
            }
        for field in ("modulo", "dificultad"):
            if isinstance(case.get(field), str):
                normalized_case[field] = case[field]
        if reference is not None:
            columns, rows = reference.get("columnas"), reference.get("filas")
            if not isinstance(columns, list) or not isinstance(rows, list):
                raise ValueError(f"La referencia de {case.get('id')} no contiene filas Gold.")
            normalized_case["_frozen_gold_rows"] = [dict(zip(columns, row, strict=True)) for row in rows]
        normalized.append(normalized_case)
    if references is not None and {case["id"] for case in normalized} != set(references):
        raise ValueError("Los IDs de preguntas y referencias no coinciden.")
    return normalized


def select_cases(
    cases: list[dict[str, Any]],
    *,
    start_at: int,
    limit: int | None,
    case_numbers: list[int] | None,
) -> tuple[list[dict[str, Any]], str]:
    """Select cases by 1-based suite position or by a contiguous range."""
    if case_numbers is not None:
        if limit is not None:
            raise ValueError("--cases no se puede combinar con --limit.")
        if any(number < 1 for number in case_numbers):
            raise ValueError("Los números de --cases deben ser positivos.")
        if len(set(case_numbers)) != len(case_numbers):
            raise ValueError("--cases no admite números repetidos.")
        out_of_range = [number for number in case_numbers if number > len(cases)]
        if out_of_range:
            raise ValueError(
                f"Los números de --cases superan el total de casos ({len(cases)}): "
                + ", ".join(map(str, out_of_range))
                + "."
            )
        return [cases[number - 1] for number in case_numbers], ", ".join(map(str, case_numbers))

    if start_at > len(cases):
        raise ValueError(f"--start-at no puede superar el total de casos ({len(cases)}).")
    end_at = min(len(cases), start_at - 1 + limit) if limit else len(cases)
    return cases[start_at - 1 : end_at], f"{start_at}-{end_at}"


def normalize_sql(sql: str) -> str:
    """Normalize whitespace and optional trailing semicolons for exact-match scoring."""
    return re.sub(r"\s+", " ", sql).strip().rstrip(";").strip()


def canonical_rows(rows: list[dict[str, Any]]) -> tuple[tuple[str, ...], ...]:
    """Canonicalize SQL denotations, ignoring row order and column labels."""
    normalized = []
    for row in rows:
        normalized.append(tuple(_canonical_value(value) for value in row.values()))
    return tuple(sorted(normalized, key=repr))


def execution_results_match(
    gold_rows: list[dict[str, Any]],
    generated_rows: list[dict[str, Any]],
) -> bool:
    """Compare denotations while allowing extra projected columns in generated rows."""
    if len(gold_rows) != len(generated_rows):
        return False

    gold_values = [Counter(_canonical_value(value) for value in row.values()) for row in gold_rows]
    generated_values = [
        Counter(_canonical_value(value) for value in row.values()) for row in generated_rows
    ]
    candidates = [
        [
            generated_index
            for generated_index, generated_row in enumerate(generated_values)
            if not (gold_row - generated_row)
        ]
        for gold_row in gold_values
    ]
    if any(not matches for matches in candidates):
        return False

    assigned_gold: dict[int, int] = {}

    def assign(gold_index: int, visited: set[int]) -> bool:
        for generated_index in candidates[gold_index]:
            if generated_index in visited:
                continue
            visited.add(generated_index)
            previous_gold = assigned_gold.get(generated_index)
            if previous_gold is None or assign(previous_gold, visited):
                assigned_gold[generated_index] = gold_index
                return True
        return False

    for gold_index in sorted(range(len(gold_rows)), key=lambda index: len(candidates[index])):
        if not assign(gold_index, set()):
            return False
    return True


def execution_results_match_strict(
    gold_rows: list[dict[str, Any]],
    generated_columns: list[str],
    generated_rows: list[dict[str, Any]],
) -> bool:
    """Strict EX for sealed sets: same columns and row-value multisets, ignoring labels and row order."""
    if len(gold_rows) != len(generated_rows):
        return False
    gold_columns = len(gold_rows[0]) if gold_rows else len(generated_columns)
    if gold_columns != len(generated_columns):
        return False
    gold = Counter(tuple(_canonical_value(value) for value in row.values()) for row in gold_rows)
    generated = Counter(tuple(_canonical_value(value) for value in row.values()) for row in generated_rows)
    return gold == generated


def _canonical_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return str(value.normalize())
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(Decimal(str(value)).normalize())
    if isinstance(value, str):
        try:
            return str(Decimal(value).normalize())
        except InvalidOperation:
            return value
    return str(value)


def valid_efficiency_score(
    gold_seconds: float | None,
    generated_seconds: float,
    execution_correct: bool,
) -> float | None:
    if gold_seconds is None or gold_seconds <= 0:
        return None
    if not execution_correct:
        return 0.0
    if generated_seconds <= 0:
        return None
    return min(1.0, (gold_seconds / generated_seconds) ** 0.5)


def _build_gold_executor(agent_settings: Any) -> tuple[SqlValidator, PostgresReadOnlyExecutor]:
    allowlist = load_allowlist(ALLOWLIST_FILE)
    validator = SqlValidator(allowlist)
    executor = PostgresReadOnlyExecutor(
        psycopg_connection_factory(agent_settings.readonly_dsn),
        validator,
        accepted_origins=frozenset({ACCEPTED_ORIGIN}),
    )
    return validator, executor


def evaluate_agent(
    name: str,
    builder: Any,
    agent_settings: Any,
    cases: list[dict[str, Any]],
    *,
    gemini_api_keys: tuple[str, ...] = (),
) -> dict[str, Any]:
    active_settings = agent_settings
    if name == "gemini" and gemini_api_keys:
        active_settings = replace(agent_settings, api_key=gemini_api_keys[0][1])
    agent = builder(settings=active_settings)
    if name == "gemini" and gemini_api_keys:
        print(
            f"[gemini] Casos 1-{min(len(cases), GEMINI_BATCH_SIZE)}: "
            f"usando {gemini_api_keys[0][0]}.",
            flush=True,
        )
    frozen_gold = any("_frozen_gold_rows" in case for case in cases)
    if frozen_gold and not all("_frozen_gold_rows" in case for case in cases):
        raise ValueError("No se permite mezclar Gold sellado con casos sin referencia.")
    gold_validator, gold_executor = (None, None) if frozen_gold else _build_gold_executor(agent_settings)
    quota_limiter = GroqQuotaLimiter() if name == "groq" else None
    auth = AuthorizationContext(
        rol="contador_demo",
        origen=ACCEPTED_ORIGIN,
        autenticado=True,
        modulos=None,
    )
    case_results = []
    interrupted = False

    try:
        for index, case in enumerate(cases):
            if name == "gemini" and gemini_api_keys and index > 0 and index % GEMINI_BATCH_SIZE == 0:
                next_key_name, next_api_key = gemini_api_keys[
                    (index // GEMINI_BATCH_SIZE) % len(gemini_api_keys)
                ]
                if next_api_key != active_settings.api_key:
                    active_settings = replace(agent_settings, api_key=next_api_key)
                    agent = builder(settings=active_settings)
                    print(
                        f"[gemini] Casos {index + 1}-{index + GEMINI_BATCH_SIZE}: "
                        f"usando {next_key_name}.",
                        flush=True,
                    )
            quota_event = None
            prompt_bytes = 0
            if quota_limiter is not None:
                tables = agent.permitted_tables("contador_demo", auth)
                prompt = agent.build_prompt("contador_demo", case["question"], tables)
                prompt_bytes, estimated_tokens = quota_limiter.estimate(f"{SYSTEM_PROMPT}\n{prompt}")
                quota_event = quota_limiter.acquire(estimated_tokens)

            started_at = time.perf_counter()
            generated_sql = None
            generated_columns = None
            generated_rows = None
            answer_error = None
            try:
                answer = agent.answer(
                    QueryRequest(
                        id_traza=f"eval-{case['id']}",
                        mensaje=case["question"],
                        usuario=User(id=1, rol="admin"),
                        historial=[],
                        fecha_referencia_lima=datetime.now().date(),
                    ),
                    auth,
                )
                generated_sql = answer.sql
                generated_columns = list(answer.columnas)
                generated_rows = [
                    dict(zip(answer.columnas, row, strict=True))
                    for row in answer.filas
                ]
            except Exception as exc:
                answer_error = str(exc).replace(active_settings.api_key, "[REDACTED]")
                answer_error = answer_error.replace(agent_settings.readonly_dsn, "[REDACTED]")
                print(f"[{name}] Falló el caso {case['id']}: {answer_error}", file=sys.stderr)

            elapsed_seconds = round(time.perf_counter() - started_at, 3)
            sql_execution_seconds = round(agent.last_sql_execution_seconds, 6)
            token_usage = getattr(agent, "last_token_usage", None)
            if quota_limiter is not None and quota_event is not None:
                quota_limiter.record_usage(quota_event, prompt_bytes, token_usage)

            gold_rows = None
            gold_execution_seconds = None
            gold_error = None
            if frozen_gold:
                gold_rows = case["_frozen_gold_rows"]
            else:
                try:
                    verdict = gold_validator.validate(case["expected_sql"], "contador_demo")
                    if not verdict.approved or not verdict.normalized_sql:
                        raise ValueError("SQL gold rechazada por el validador: " + ",".join(verdict.reasons))
                    gold_started = time.perf_counter()
                    gold_rows = gold_executor.execute_authorized(verdict, auth)
                    gold_execution_seconds = time.perf_counter() - gold_started
                except Exception as exc:
                    gold_error = str(exc).replace(agent_settings.readonly_dsn, "[REDACTED]")
                    print(f"[{name}] SQL gold inválida para {case['id']}: {gold_error}", file=sys.stderr)

            exact_match = (
                generated_sql is not None
                and normalize_sql(generated_sql) == normalize_sql(case["expected_sql"])
            )
            execution_accuracy = (
                execution_results_match_strict(gold_rows, generated_columns or [], generated_rows)
                if frozen_gold and gold_rows is not None and generated_rows is not None
                else execution_results_match(gold_rows, generated_rows)
                if gold_rows is not None and generated_rows is not None
                else False if gold_rows is not None else None
            )
            ves = (
                valid_efficiency_score(
                    gold_execution_seconds,
                    sql_execution_seconds,
                    execution_accuracy is True,
                )
                if gold_rows is not None else None
            )
            result = {
                **case,
                "generated_sql": generated_sql,
                "generated_columns": generated_columns,
                "gold_rows": gold_rows,
                "generated_rows": generated_rows,
                "exact_match": exact_match,
                "execution_succeeded": generated_rows is not None,
                "execution_accuracy": execution_accuracy,
                "ves": round(ves, 6) if ves is not None else None,
                "elapsed_seconds": elapsed_seconds,
                "sql_execution_seconds": sql_execution_seconds,
                "gold_execution_seconds": round(gold_execution_seconds, 6)
                if gold_execution_seconds is not None else None,
                "token_usage": token_usage,
            }
            if answer_error:
                result["error"] = answer_error
            if gold_error:
                result["gold_error"] = gold_error
            case_results.append(result)

            total_tokens = token_usage.get("total_tokens") if token_usage else None
            tokens_text = (
                f"{total_tokens} (entrada={token_usage.get('prompt_tokens', '?')}, "
                f"salida={token_usage.get('completion_tokens', '?')})"
                if total_tokens is not None else "N/D"
            )
            ex_text = "N/D" if execution_accuracy is None else ("OK" if execution_accuracy else "X")
            ves_text = "N/D" if ves is None else f"{ves:.3f}"
            provider_tag = f"[{name}]"
            if name == "groq":
                provider_tag = colorize(provider_tag, ANSI_YELLOW)
            ex_metric = colorize(
                f"EX={ex_text}",
                metric_color(execution_accuracy),
            )
            ves_metric = colorize(
                f"VES={ves_text}",
                ANSI_YELLOW if ves is None else ANSI_GREEN if ves > 0 else ANSI_RED,
            )
            timing = colorize(
                f"tiempo={elapsed_seconds:.3f}s SQL={sql_execution_seconds:.6f}s",
                ANSI_BLUE,
            )
            print(
                f"{provider_tag} {case['id']} {ex_metric} "
                f"{ves_metric} tokens={tokens_text} {timing}",
                flush=True,
            )
            print(f"  Pregunta: {case['question']}", flush=True)
            print(colorize(f"  SQL gold:\n{case['expected_sql']}", ANSI_PURPLE), flush=True)
            print(colorize(f"  Respuesta SQL gold:\n{format_result_rows(gold_rows)}", ANSI_PURPLE), flush=True)
            print(colorize(f"  SQL generada:\n{generated_sql or '[SIN SQL]'}", ANSI_CYAN), flush=True)
            print(
                colorize(f"  Respuesta SQL generada:\n{format_result_rows(generated_rows)}", ANSI_CYAN),
                flush=True,
            )
    except KeyboardInterrupt:
        interrupted = True
        print(f"\n[{name}] Interrumpido; se guardarán los {len(case_results)} casos completados.", flush=True)

    passed = sum(result["exact_match"] for result in case_results)
    gold_valid = [result for result in case_results if result.get("gold_error") is None]
    ex_passed = sum(result["execution_accuracy"] is True for result in gold_valid)
    ves_values = [result["ves"] for result in gold_valid if result["ves"] is not None]
    executed = sum(result["execution_succeeded"] for result in case_results)
    execution_error_count = len(case_results) - executed
    execution_incorrect_count = max(0, executed - ex_passed)
    ves_summary = f"{sum(ves_values) / len(ves_values):.4f}" if ves_values else "N/D"
    provider_tag = f"[{name}]"
    if name == "groq":
        provider_tag = colorize(provider_tag, ANSI_YELLOW)
    ex_summary = colorize(
        f"EX={ex_passed}/{len(gold_valid)}",
        metric_color(ex_passed == len(gold_valid) if gold_valid else None),
    )
    ves_summary_metric = colorize(
        f"VES={ves_summary}",
        ANSI_YELLOW if not ves_values else ANSI_GREEN if float(ves_summary) > 0 else ANSI_RED,
    )
    print(
        f"{provider_tag} Resumen: ejecutadas={executed}/{len(case_results)} "
        f"(correctas={ex_passed}, incorrectas={execution_incorrect_count}, errores={execution_error_count}), "
        f"{ex_summary}, {ves_summary_metric}.",
        flush=True,
    )
    return {
        "agent": name,
        "total_cases": len(case_results),
        "exact_match_count": passed,
        "exact_match_rate": round(passed / len(case_results), 4) if case_results else 0.0,
        "execution_success_count": executed,
        "execution_error_count": execution_error_count,
        "execution_accuracy_count": ex_passed,
        "execution_incorrect_count": execution_incorrect_count,
        "execution_accuracy_denominator": len(gold_valid),
        "execution_accuracy_rate": round(ex_passed / len(gold_valid), 4) if gold_valid else None,
        "ves": round(sum(ves_values) / len(ves_values), 6) if ves_values else None,
        "test_suite_accuracy": None,
        "interrupted": interrupted,
        "cases": case_results,
    }


def _aggregate_agent_result(agent: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    exact_match_count = sum(case["exact_match"] for case in cases)
    accuracy_cases = [case for case in cases if case["execution_accuracy"] is not None]
    execution_accuracy_count = sum(case["execution_accuracy"] is True for case in accuracy_cases)
    ves_values = [case["ves"] for case in cases if case["ves"] is not None]
    by_module = {}
    for module in sorted({case["modulo"] for case in cases if case.get("modulo")}):
        module_cases = [case for case in cases if case.get("modulo") == module]
        comparable = [case for case in module_cases if case["execution_accuracy"] is not None]
        correct = sum(case["execution_accuracy"] is True for case in comparable)
        by_module[module] = {
            "total": len(module_cases),
            "comparables": len(comparable),
            "correctas": correct,
            "EX": correct / len(module_cases) if module_cases else None,
        }
    execution_known = all("execution_succeeded" in case for case in cases)
    execution_success_count = (
        sum(case["execution_succeeded"] for case in cases) if execution_known else None
    )
    execution_error_count = len(cases) - execution_success_count if execution_known else None
    execution_incorrect_count = (
        max(0, execution_success_count - execution_accuracy_count)
        if execution_known and execution_accuracy_count is not None
        else None
    )
    return {
        "agent": agent,
        "total_cases": len(cases),
        "exact_match_count": exact_match_count,
        "exact_match_rate": exact_match_count / len(cases) if cases else 0.0,
        "execution_success_count": execution_success_count,
        "execution_error_count": execution_error_count,
        "execution_accuracy_count": execution_accuracy_count,
        "execution_incorrect_count": execution_incorrect_count,
        "execution_accuracy_denominator": len(accuracy_cases),
        "execution_accuracy_rate": (
            execution_accuracy_count / len(accuracy_cases) if accuracy_cases else None
        ),
        "ves": sum(ves_values) / len(ves_values) if ves_values else None,
        "por_modulo": by_module,
        "test_suite_accuracy": None,
        "interrupted": False,
        "cases": cases,
    }


def _merge_agent_results(
    existing: dict[str, Any] | None,
    incoming: dict[str, Any],
) -> dict[str, Any]:
    cases_by_id = {case["id"]: case for case in existing["cases"]} if existing else {}
    for case in incoming["cases"]:
        cases_by_id[case["id"]] = case

    merged = _aggregate_agent_result(
        incoming["agent"],
        [cases_by_id[case_id] for case_id in sorted(cases_by_id)],
    )
    merged["interrupted"] = incoming["interrupted"]
    return merged


def _extract_markdown_section(body: str, title: str, next_title: str) -> str:
    pattern = re.compile(
        rf"\*\*{re.escape(title)}\*\*\r?\n\r?\n(.*?)(?=\r?\n\r?\n\*\*{re.escape(next_title)}\*\*)",
        re.DOTALL,
    )
    match = pattern.search(body)
    if not match:
        raise ValueError(f"Falta la sección Markdown '{title}'.")
    return match.group(1).strip()


def _extract_markdown_code_block(body: str, title: str, language: str) -> str:
    pattern = re.compile(
        rf"\*\*{re.escape(title)}\*\*\r?\n\r?\n```{re.escape(language)}\r?\n(.*?)\r?\n```",
        re.DOTALL,
    )
    match = pattern.search(body)
    if not match:
        raise ValueError(f"Falta el bloque {language} de la sección '{title}'.")
    return match.group(1)


def _parse_markdown_rows(body: str, title: str) -> tuple[bool, list[dict[str, Any]] | None]:
    content = _extract_markdown_code_block(body, title, "json")
    if content.startswith("[RESPUESTA NO GUARDADA"):
        return False, None
    if content == "[NO EJECUTADA]":
        return True, None
    rows = json.loads(content)
    if not isinstance(rows, list):
        raise ValueError(f"La sección '{title}' no contiene una lista de filas.")
    return True, rows


def _load_existing_agent_result(
    agent: str,
    reports_dir: Path,
    report_number: int,
) -> dict[str, Any] | None:
    markdown_path = reports_dir / f"{report_number}_report_{agent_slug(agent)}.md"
    if not markdown_path.exists():
        return None

    text = markdown_path.read_text(encoding="utf-8")
    display_name = AGENT_DISPLAY_NAMES.get(agent, agent)
    if not re.search(rf"(?m)^\| {re.escape(display_name)} \|", text):
        raise ValueError(f"El reporte {markdown_path.name} no corresponde al agente {agent}.")
    number_match = re.search(r"(?m)^# .* — (\d+)$", text)
    if number_match and int(number_match.group(1)) != report_number:
        raise ValueError(f"El reporte {markdown_path.name} no coincide con su número.")

    details_pattern = re.compile(
        r"<details><summary>(.*?)</summary>(.*?)</details>",
        re.DOTALL,
    )
    state_pattern = re.compile(
        r"<!-- sql-agent-case exact=(true|false) succeeded=(true|false) "
        r"accuracy=(true|false|none) ves=(none|[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?) -->"
    )
    cases = []
    for match in details_pattern.finditer(text):
        summary, body = match.groups()
        summary_match = re.fullmatch(
            r"([A-Z0-9]+-\d+) — EX=(True|False|N/D), VES=(N/D|[+-]?(?:\d+(?:\.\d*)?|\.\d+))",
            summary.strip(),
        )
        if not summary_match:
            raise ValueError(f"No se pudo interpretar un caso en {markdown_path.name}.")

        case_id, execution_text, ves_text = summary_match.groups()
        execution_accuracy = {
            "True": True,
            "False": False,
            "N/D": None,
        }[execution_text]
        ves = None if ves_text == "N/D" else float(ves_text)
        question = _extract_markdown_section(body, "Pregunta", "SQL gold")
        expected_sql = _extract_markdown_code_block(body, "SQL gold", "sql")
        generated_sql = _extract_markdown_code_block(body, "SQL generada", "sql")
        if generated_sql == "[SIN SQL]":
            generated_sql = ""
        gold_rows_present, gold_rows = _parse_markdown_rows(body, "Respuesta SQL gold")
        generated_rows_present, generated_rows = _parse_markdown_rows(
            body,
            "Respuesta SQL generada",
        )

        state_match = state_pattern.search(body)
        metadata_match = re.search(r"<!-- sql-agent-case-meta modulo=([a-z_]+) dificultad=([a-z_]+) -->", body)
        if state_match:
            exact_text, succeeded_text, accuracy_text, state_ves_text = state_match.groups()
            exact_match = exact_text == "true"
            execution_succeeded = succeeded_text == "true"
            execution_accuracy = {
                "true": True,
                "false": False,
                "none": None,
            }[accuracy_text]
            ves = None if state_ves_text == "none" else float(state_ves_text)
        else:
            exact_match = bool(generated_sql) and (
                normalize_sql(generated_sql) == normalize_sql(expected_sql)
            )
            execution_succeeded = (
                generated_rows is not None
                if generated_rows_present
                else execution_accuracy is not None
            )

        case: dict[str, Any] = {
            "id": case_id,
            "question": question,
            "expected_sql": expected_sql,
            "generated_sql": generated_sql,
            "exact_match": exact_match,
            "execution_succeeded": execution_succeeded,
            "execution_accuracy": execution_accuracy,
            "ves": ves,
        }
        if metadata_match:
            case["modulo"], case["dificultad"] = metadata_match.groups()
        if gold_rows_present:
            case["gold_rows"] = gold_rows
        if generated_rows_present:
            case["generated_rows"] = generated_rows
        cases.append(case)

    if not cases:
        raise ValueError(f"No se encontraron casos en el reporte {markdown_path.name}.")

    cumulative = _aggregate_agent_result(agent, cases)
    cumulative["report_number"] = report_number
    return cumulative


def write_reports(
    results: list[dict[str, Any]],
    reports_dir: Path | None = None,
    *,
    report_number: int,
) -> list[Path]:
    if report_number < 1:
        raise ValueError("El número de reporte debe ser un entero positivo.")
    update_ui_summary = reports_dir is None
    reports_dir = reports_dir or Path(__file__).parent / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    markdown_paths = []
    for result in results:
        slug = agent_slug(result["agent"])
        existing = _load_existing_agent_result(
            result["agent"],
            reports_dir,
            report_number,
        )
        cumulative = _merge_agent_results(existing, result)
        cumulative["report_number"] = report_number

        markdown_path = reports_dir / f"{report_number}_report_{slug}.md"
        markdown_paths.append(markdown_path)
        _write_agent_markdown(markdown_path, cumulative)

    if update_ui_summary:
        project_root = Path(__file__).resolve().parents[3]
        summary_path = project_root / "lib" / "ai-assistant" / "model-ex-summary.json"
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            summary = {"models": {}}
        model_ids = {"gemini": "gemini-erp", "groq": "groq-erp"}
        generated_at = datetime.now().astimezone().isoformat()
        for result in results:
            model_id = model_ids.get(result["agent"])
            if not model_id:
                continue
            accuracy = result.get("execution_accuracy_rate")
            summary.setdefault("models", {})[model_id] = {
                "correct": result.get("execution_accuracy_count"),
                "total": result.get("execution_accuracy_denominator"),
                "rate": accuracy,
                "generatedAt": generated_at,
            }
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    return markdown_paths


def _write_agent_markdown(markdown_path: Path, result: dict[str, Any]) -> None:
    lines = [
        f"# Reporte de evaluación Text-to-SQL — {result['report_number']}",
        "",
        "| Agente | Casos | EX | VES | Correctas | Incorrectas | Errores | Ejecutadas |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    ex_rate = result["execution_accuracy_rate"]
    ves = result["ves"]
    ex_text = f"{ex_rate:.2%}" if ex_rate is not None else "N/D"
    ves_text = f"{ves:.2f}" if ves is not None else "N/D"
    total_cases = result["total_cases"]
    execution_success_count = result.get("execution_success_count")
    execution_error_count = result.get("execution_error_count")
    accuracy_count = result.get("execution_accuracy_count")
    incorrect_count = result.get("execution_incorrect_count")
    if (
        incorrect_count is None
        and execution_success_count is not None
        and accuracy_count is not None
    ):
        incorrect_count = max(0, execution_success_count - accuracy_count)

    executed_text = str(execution_success_count) if execution_success_count is not None else "N/D"
    errors_text = str(execution_error_count) if execution_error_count is not None else "N/D"
    correct_text = str(accuracy_count) if accuracy_count is not None else "N/D"
    incorrect_text = str(incorrect_count) if incorrect_count is not None else "N/D"

    agent_display = AGENT_DISPLAY_NAMES.get(result["agent"], result["agent"])
    lines.append(
        f"| {agent_display} | {total_cases} | "
        f"{ex_text} | {ves_text} | {correct_text} | {incorrect_text} | {errors_text} | {executed_text} |"
    )

    correct_pct = f"{accuracy_count / total_cases:.2%}" if accuracy_count is not None and total_cases else "N/D"
    incorrect_pct = f"{incorrect_count / total_cases:.2%}" if incorrect_count is not None and total_cases else "N/D"
    errors_pct = f"{execution_error_count / total_cases:.2%}" if execution_error_count is not None and total_cases else "N/D"
    executed_pct = f"{execution_success_count / total_cases:.2%}" if execution_success_count is not None and total_cases else "N/D"

    formula_text = (
        f" Fórmula: `Correctas / Casos = {correct_text} / {total_cases} = {ex_text}`."
        if accuracy_count is not None
        else ""
    )

    lines.extend(
        [
            "",
            f"**{agent_display}**:",
            f"- **EX (Execution Accuracy)**: compara el resultado devuelto en base de datos ignorando el orden de filas y los alias de columnas.{formula_text}",
            "- **Desglose de ejecución**:",
            f"  - **Correctas (EX OK)**: {correct_text} ({correct_pct}) — consultas ejecutadas cuyos datos coincidieron exactamente con el SQL gold.",
            f"  - **Incorrectas**: {incorrect_text} ({incorrect_pct}) — consultas que se ejecutaron en PostgreSQL sin error pero cuyos datos devueltos difieren del gold.",
            f"  - **Errores**: {errors_text} ({errors_pct}) — consultas con error de ejecución en base de datos (sintaxis, timeout o permisos).",
            f"  - **Ejecutadas en total**: {executed_text} ({executed_pct}) — total de consultas que completaron su ejecución en PostgreSQL (Correctas + Incorrectas).",
            "- **VES (Valid Efficiency Score)**: media de `sqrt(tiempo_gold / tiempo_generado)`, limitada a 1; las respuestas incorrectas o con error valen 0.",
        ]
    )
    if result.get("por_modulo"):
        lines.extend(
            ["", "## Exactitud por módulo", "", "| Módulo | Casos | Comparables | Correctas | EX |",
             "|---|---:|---:|---:|---:|"]
        )
        for module, metrics in result["por_modulo"].items():
            rate = metrics["EX"]
            rate_text = f"{rate:.2%}" if rate is not None else "N/D"
            lines.append(
                f"| {module} | {metrics['total']} | {metrics['comparables']} | {metrics['correctas']} | {rate_text} |"
            )
    for case in result["cases"]:
        gold_rows = (
            format_result_rows(case["gold_rows"])
            if "gold_rows" in case
            else "[RESPUESTA NO GUARDADA EN ESTA EJECUCIÓN ANTERIOR]"
        )
        generated_rows = (
            format_result_rows(case["generated_rows"])
            if "generated_rows" in case
            else "[RESPUESTA NO GUARDADA EN ESTA EJECUCIÓN ANTERIOR]"
        )
        question = (
            case.get("question") or case.get("pregunta") or case.get("query")
            or "[PREGUNTA NO GUARDADA EN ESTA EJECUCIÓN ANTERIOR]"
        )
        case_ves = f"{case['ves']:.2f}" if case["ves"] is not None else "N/D"
        exact_state = "true" if case["exact_match"] else "false"
        succeeded_state = "true" if case["execution_succeeded"] else "false"
        accuracy_state = (
            "none"
            if case["execution_accuracy"] is None
            else str(case["execution_accuracy"]).lower()
        )
        ves_state = "none" if case["ves"] is None else format(case["ves"], ".17g")
        module = case.get("modulo")
        difficulty = case.get("dificultad")
        metadata = (
            f"<!-- sql-agent-case-meta modulo={module} dificultad={difficulty} -->"
            if module and difficulty else None
        )
        lines.extend(
            [
                "",
                f"<details><summary>{case['id']} — "
                f"EX={case['execution_accuracy'] if case['execution_accuracy'] is not None else 'N/D'}, "
                f"VES={case_ves}</summary>",
                "",
                f"<!-- sql-agent-case exact={exact_state} succeeded={succeeded_state} "
                f"accuracy={accuracy_state} ves={ves_state} -->",
                "",
                *([metadata, ""] if metadata else []),
                "**Pregunta**",
                "",
                question,
                "",
                "**SQL gold**",
                "",
                "```sql",
                case["expected_sql"],
                "```",
                "",
                "**Respuesta SQL gold**",
                "",
                "```json",
                gold_rows,
                "```",
                "",
                "**SQL generada**",
                "",
                "```sql",
                case["generated_sql"] or "[SIN SQL]",
                "```",
                "",
                "**Respuesta SQL generada**",
                "",
                "```json",
                generated_rows,
                "```",
                "",
                "</details>",
            ]
        )
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evalúa casos Text-to-SQL con los agentes configurados."
    )
    parser.add_argument(
        "--report-number",
        type=int,
        required=True,
        help="Número del reporte acumulado; repítelo para continuar ese reporte.",
    )
    parser.add_argument(
        "--provider",
        choices=("all", "gemini", "groq"),
        default="all",
        help="Proveedor a evaluar (por defecto, todos los configurados).",
    )
    parser.add_argument("--cases-file", type=Path, default=CASES_FILE,
                        help="Archivo JSON con preguntas; por defecto, el benchmark de 350 casos.")
    parser.add_argument("--referencias-file", type=Path,
                        help="Gold sellado asociado al --cases-file; el SQL y Gold no se pasan al agente.")
    parser.add_argument("--reports-dir", type=Path,
                        help="Directorio de reportes; por defecto el directorio histórico de reportes.")
    parser.add_argument("--seed", type=int,
                        help="Semilla para decisiones aleatorias del evaluador, como la rotación de claves Gemini.")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--start-at",
        type=int,
        default=1,
        help="Número de caso desde el que empezar (base 1; sirve para dividir la suite en tandas).",
    )
    selection.add_argument(
        "--cases",
        nargs="+",
        type=int,
        metavar="N",
        help="Números de caso específicos (base 1), por ejemplo: --cases 1 5 9 11.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Máximo de casos de esta tanda.",
    )
    args = parser.parse_args()
    if args.report_number < 1:
        parser.error("--report-number debe ser un entero positivo.")
    if args.start_at < 1:
        parser.error("--start-at debe ser un entero positivo.")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit debe ser un entero positivo.")
    if args.cases is not None and args.limit is not None:
        parser.error("--cases no se puede combinar con --limit.")

    try:
        if args.seed is not None:
            random.seed(args.seed)
        if args.referencias_file is not None and args.cases_file == CASES_FILE:
            raise ValueError("--referencias-file requiere especificar también --cases-file.")
        all_cases = load_cases(args.cases_file, args.referencias_file)
        cases, selection_label = select_cases(
            all_cases,
            start_at=args.start_at,
            limit=args.limit,
            case_numbers=args.cases,
        )
        dotenv_values = read_dotenv_keys(SERVICE_DOTENV_PATH)
        test_key_file_values = read_dotenv_keys(
            SERVICE_DOTENV_PATH,
            frozenset(GEMINI_TEST_API_KEY_VARS),
        )
        gemini_test_api_keys = (
            randomized_gemini_test_api_keys(
                configured_gemini_test_api_keys(dict(os.environ), test_key_file_values)
            )
            if args.provider in ("all", "gemini")
            else ()
        )
        validation_env = dict(os.environ)
        # The evaluator runs with the agents-service's read-only database settings, not the ERP
        # application's write connection inherited from the project environment.
        validation_env.pop("DATABASE_URL", None)
        if args.provider == "groq":
            validation_env.pop("GEMINI_API_KEY", None)
            validation_env.pop("GEMINI_MODEL", None)
            dotenv_values.pop("GEMINI_API_KEY", None)
            dotenv_values.pop("GEMINI_MODEL", None)
        elif args.provider == "gemini":
            validation_env.pop("GROQ_API_KEY", None)
            validation_env.pop("GROQ_MODEL", None)
            dotenv_values.pop("GROQ_API_KEY", None)
            dotenv_values.pop("GROQ_MODEL", None)
        if args.provider in ("all", "gemini") and gemini_test_api_keys:
            validation_env["GEMINI_API_KEY"] = gemini_test_api_keys[0][1]
            dotenv_values.pop("GEMINI_API_KEY", None)
        for key, value in dotenv_values.items():
            validation_env.setdefault(key, value)
        settings = load_service_settings(
            validation_env,
            dotenv_path=None,
        )
    except (OSError, json.JSONDecodeError, ValueError, ServiceConfigError, GeminiSqlConfigError) as exc:
        parser.exit(2, f"Error de configuración o de casos: {exc}\n")

    available = {
        "gemini": (build_gemini_sql_agent, settings.gemini),
        "groq": (build_groq_sql_agent, settings.groq),
    }
    selected = [
        (name, *available[name])
        for name in ("gemini", "groq")
        if available[name][1] is not None and args.provider in ("all", name)
    ]
    if not selected:
        parser.error(f"No hay credenciales configuradas para el proveedor '{args.provider}'.")

    reports_dir = args.reports_dir or Path(__file__).parent / "reports"
    try:
        for name, _, _ in selected:
            _load_existing_agent_result(name, reports_dir, args.report_number)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error del reporte: {exc}\n")

    print(
        f"Se evaluarán los casos {selection_label} ({len(cases)} en esta tanda) "
        f"con: {', '.join(name for name, _, _ in selected)}."
    )
    results = []
    interrupted = False
    for name, builder, agent_settings in selected:
        try:
            result = evaluate_agent(
                name,
                builder,
                agent_settings,
                cases,
                gemini_api_keys=gemini_test_api_keys if name == "gemini" else (),
            )
        except KeyboardInterrupt:
            interrupted = True
            print(f"\n[{name}] Interrumpido antes de completar el caso actual.", flush=True)
            break
        results.append(result)
        if result["interrupted"]:
            interrupted = True
            break
    markdown_paths = write_reports(
        results,
        reports_dir=reports_dir,
        report_number=args.report_number,
    )
    for markdown_path in markdown_paths:
        print(f"Reporte Markdown #{args.report_number}: {markdown_path}")
    return 130 if interrupted else 0


if __name__ == "__main__":
    raise SystemExit(main())
