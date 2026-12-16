import importlib.util
from pathlib import Path
from unittest import mock


SPEC = importlib.util.spec_from_file_location(
    "report_evaluator", Path(__file__).with_name("evaluate_report_agent.py")
)
assert SPEC and SPEC.loader
evaluator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evaluator)


def test_missing_reports_stop_evaluation(tmp_path):
    try:
        evaluator.build_context(tmp_path)
    except FileNotFoundError as exc:
        assert "no se puede calcular accuracy" in str(exc)
    else:
        raise AssertionError("Se evaluó sin reportes de referencia")


def test_api_error_is_not_scored_as_wrong_answer():
    case = {"id": "RI-001", "pregunta": "Pregunta", "respuesta_gold": "302", "categoria": "lectura_cabecera"}
    with mock.patch.object(evaluator, "call_groq", side_effect=RuntimeError("HTTP 429")), mock.patch.object(
        evaluator.time, "sleep"
    ):
        result = evaluator.run("groq", [case], "contexto", {})[0]
    assert result["correcto"] is None
    assert result["razon"].startswith("no_evaluado:")


def test_groq_retries_using_retry_after():
    responses = [
        mock.Mock(status_code=429, headers={"Retry-After": "2"}),
        mock.Mock(status_code=200, headers={}, json=lambda: {"choices": [{"message": {"content": "302"}}]}),
    ]
    with mock.patch("httpx.post", side_effect=responses) as post, mock.patch.object(evaluator.time, "sleep") as sleep:
        answer, _ = evaluator.call_groq("Pregunta", "Contexto", {"GROQ_API_KEY": "fake"})
    assert answer == "302"
    assert post.call_count == 2
    sleep.assert_called_once_with(2.0)
