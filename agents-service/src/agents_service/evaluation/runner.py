"""Run the fixed Text-to-SQL evaluator as an isolated child process."""

from __future__ import annotations

import asyncio
import os
import re
import shlex
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

COMMAND_PREFIX = ("python", "-m", "test.agents.text-to-sql.evaluate_agents")
PROVIDERS = frozenset({"all", "gemini", "groq"})
MAX_COMMAND_CHARS = 1000
MAX_CASE_NUMBER = 350
MAX_REPORT_NUMBER = 9999
MAX_OUTPUT_CHARS = 180_000
MAX_RUN_SECONDS = 30 * 60
RUN_RETENTION = timedelta(hours=6)
ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
RUN_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
PROJECT_ROOT = Path(__file__).resolve().parents[4]
EVALUATOR_FILE = PROJECT_ROOT / "test" / "agents" / "text-to-sql" / "evaluate_agents.py"


class InvalidEvaluationCommand(ValueError):
    """Command is outside the evaluation CLI allowlist."""


class EvaluationAlreadyRunning(RuntimeError):
    """A different evaluation is already running."""


class EvaluationRunNotFound(LookupError):
    """Run does not exist or is owned by a different user."""


class EvaluationRunnerUnavailable(RuntimeError):
    """The packaged evaluator cannot be started."""


@dataclass
class EvaluationRun:
    run_id: str
    owner_id: int
    process: asyncio.subprocess.Process
    status: str
    started_at: str
    output: str = ""
    exit_code: int | None = None
    finished_at: str | None = None
    cancel_requested: bool = False
    timed_out: bool = False
    reader_task: asyncio.Task[None] | None = field(default=None, repr=False)
    timeout_task: asyncio.Task[None] | None = field(default=None, repr=False)

    def public_view(self) -> dict[str, object]:
        return {
            "runId": self.run_id,
            "status": self.status,
            "output": self.output,
            "exitCode": self.exit_code,
            "startedAt": self.started_at,
            "finishedAt": self.finished_at,
        }


_RUNS: dict[str, EvaluationRun] = {}
_RUNS_LOCK = asyncio.Lock()


def _positive_number(value: str, option: str, maximum: int) -> int:
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise InvalidEvaluationCommand(f"{option} debe ser un entero positivo.")
    number = int(value)
    if number > maximum:
        raise InvalidEvaluationCommand(f"{option} no puede superar {maximum}.")
    return number


def parse_evaluation_command(command: str) -> list[str]:
    """Validate terminal input and return only evaluator CLI arguments."""
    if not isinstance(command, str) or not command.strip() or len(command) > MAX_COMMAND_CHARS:
        raise InvalidEvaluationCommand("Escribe un comando de evaluación válido.")
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        raise InvalidEvaluationCommand("El comando tiene comillas o argumentos inválidos.") from None
    if tuple(tokens[: len(COMMAND_PREFIX)]) != COMMAND_PREFIX:
        raise InvalidEvaluationCommand(
            "Solo se permite: python -m test.agents.text-to-sql.evaluate_agents"
        )

    values = tokens[len(COMMAND_PREFIX) :]
    parsed: dict[str, str | list[str]] = {}
    index = 0
    while index < len(values):
        option = values[index]
        if option in parsed:
            raise InvalidEvaluationCommand(f"No repitas {option}.")
        if option == "--cases":
            index += 1
            cases: list[str] = []
            while index < len(values) and not values[index].startswith("--"):
                cases.append(values[index])
                index += 1
            if not cases:
                raise InvalidEvaluationCommand("--cases necesita al menos un número de caso.")
            parsed[option] = cases
            continue
        if option not in {"--provider", "--report-number", "--start-at", "--limit"}:
            raise InvalidEvaluationCommand(f"Opción no permitida: {option}.")
        index += 1
        if index >= len(values) or values[index].startswith("--"):
            raise InvalidEvaluationCommand(f"Falta el valor para {option}.")
        parsed[option] = values[index]
        index += 1

    provider = parsed.get("--provider")
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise InvalidEvaluationCommand("--provider debe ser all, gemini o groq.")
    report_text = parsed.get("--report-number")
    if not isinstance(report_text, str):
        raise InvalidEvaluationCommand("--report-number es obligatorio.")
    report_number = _positive_number(report_text, "--report-number", MAX_REPORT_NUMBER)

    cases_value = parsed.get("--cases")
    if cases_value is not None and not isinstance(cases_value, list):
        raise InvalidEvaluationCommand("--cases no tiene un formato válido.")
    if cases_value is not None and ("--start-at" in parsed or "--limit" in parsed):
        raise InvalidEvaluationCommand("--cases no se puede combinar con --start-at ni con --limit.")
    if isinstance(cases_value, list):
        case_numbers = [_positive_number(value, "--cases", MAX_CASE_NUMBER) for value in cases_value]
        if len(set(case_numbers)) != len(case_numbers):
            raise InvalidEvaluationCommand("--cases no puede repetir números.")
    else:
        start_at = _positive_number(
            str(parsed.get("--start-at", "1")), "--start-at", MAX_CASE_NUMBER
        )
        limit_value = parsed.get("--limit")
        limit = (
            _positive_number(limit_value, "--limit", MAX_CASE_NUMBER)
            if isinstance(limit_value, str)
            else None
        )

    args = ["--provider", provider, "--report-number", str(report_number)]
    if isinstance(cases_value, list):
        args.extend(["--cases", *(str(number) for number in case_numbers)])
    else:
        args.extend(["--start-at", str(start_at)])
        if limit is not None:
            args.extend(["--limit", str(limit)])
    return args


def _append_output(run: EvaluationRun, text: str) -> None:
    cleaned = ANSI_ESCAPE.sub("", text)
    run.output += cleaned
    if len(run.output) > MAX_OUTPUT_CHARS:
        run.output = "[Salida anterior truncada]\n" + run.output[-MAX_OUTPUT_CHARS:]


async def _watch_run(run: EvaluationRun) -> None:
    try:
        if run.process.stdout is None:
            raise OSError("stdout no disponible")
        while chunk := await run.process.stdout.read(4096):
            _append_output(run, chunk.decode("utf-8", errors="replace"))
        run.exit_code = await run.process.wait()
        if run.cancel_requested:
            run.status = "cancelled"
        elif run.timed_out:
            run.status = "failed"
        else:
            run.status = "completed" if run.exit_code == 0 else "failed"
    except OSError:
        _append_output(run, "\nError leyendo la salida del evaluador.\n")
        run.status = "failed"
    finally:
        run.finished_at = datetime.now(timezone.utc).isoformat()
        if run.timeout_task is not None:
            run.timeout_task.cancel()


async def _stop_after_timeout(run: EvaluationRun) -> None:
    await asyncio.sleep(MAX_RUN_SECONDS)
    if run.status != "running":
        return
    run.timed_out = True
    _append_output(run, "\nTiempo máximo de ejecución excedido; se detiene la prueba.\n")
    try:
        run.process.terminate()
    except ProcessLookupError:
        pass


def _prune_runs(now: datetime) -> None:
    expired = [
        run_id
        for run_id, run in _RUNS.items()
        if run.status != "running"
        and run.finished_at is not None
        and now - datetime.fromisoformat(run.finished_at) > RUN_RETENTION
    ]
    for run_id in expired:
        del _RUNS[run_id]


async def start_evaluation(command: str, owner_id: int) -> dict[str, object]:
    args = parse_evaluation_command(command)
    if not EVALUATOR_FILE.is_file():
        raise EvaluationRunnerUnavailable("El evaluador no está disponible en este despliegue.")

    async with _RUNS_LOCK:
        _prune_runs(datetime.now(timezone.utc))
        if any(run.status == "running" for run in _RUNS.values()):
            raise EvaluationAlreadyRunning("Ya hay una evaluación en curso.")

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        service_src = PROJECT_ROOT / "agents-service" / "src"
        existing_pythonpath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(service_src), existing_pythonpath) if part
        )
        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-u",
                *COMMAND_PREFIX[1:],
                *args,
                cwd=PROJECT_ROOT,
                env=env,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except OSError:
            raise EvaluationRunnerUnavailable("No se pudo iniciar el evaluador Python.") from None

        run = EvaluationRun(
            run_id=uuid4().hex,
            owner_id=owner_id,
            process=process,
            status="running",
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        _RUNS[run.run_id] = run
        run.reader_task = asyncio.create_task(_watch_run(run))
        run.timeout_task = asyncio.create_task(_stop_after_timeout(run))
        return run.public_view()


def get_evaluation(run_id: str, owner_id: int) -> dict[str, object]:
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise EvaluationRunNotFound
    run = _RUNS.get(run_id)
    if run is None or run.owner_id != owner_id:
        raise EvaluationRunNotFound
    return run.public_view()


def cancel_evaluation(run_id: str, owner_id: int) -> dict[str, object]:
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise EvaluationRunNotFound
    run = _RUNS.get(run_id)
    if run is None or run.owner_id != owner_id:
        raise EvaluationRunNotFound
    if run.status == "running":
        run.cancel_requested = True
        _append_output(run, "\nInterrupción solicitada por el usuario.\n")
        try:
            run.process.terminate()
        except ProcessLookupError:
            pass
    return run.public_view()
