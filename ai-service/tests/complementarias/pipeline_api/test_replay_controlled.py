"""Reproducción controlada de evaluación: archivo de escritura separado y modo estricto (solo ``eval_mode``)."""

from __future__ import annotations
from rutas import TESTS_DIR  # noqa: E402  (raíz de tests/; ver conftest.py)

import json

import pytest

from ai_service.llm.provider import ExplainOutput
from ai_service.orchestrator.model_calls import ModelUnavailable, _CachedModelCall
from ai_service.perf.replay import ReplayCache


def _explain(text: str) -> ExplainOutput:
    return ExplainOutput(tarea="explicar", texto=text)


def test_new_recordings_go_to_the_separate_file(tmp_path):
    original, nuevas = tmp_path / "A.jsonl", tmp_path / "B_nuevas.jsonl"
    ReplayCache(original, "explicacion").put("k1", _explain("uno"))
    before = original.read_bytes()
    cache = ReplayCache(original, "explicacion", write_path=nuevas)
    assert cache.get("k1").texto == "uno"  # lee el original
    cache.put("k2", _explain("dos"))
    assert original.read_bytes() == before  # el original no cambia
    assert [json.loads(l)["clave"] for l in nuevas.read_text(encoding="utf-8").splitlines()] == ["k2"]
    assert ReplayCache(original, "explicacion", write_path=nuevas).get("k2").texto == "dos"  # reanudación


class _Gateway:
    def __init__(self) -> None:
        self.calls = 0

    def call(self, trace_id, entrada):  # pragma: no cover - no debe llamarse en modo estricto
        self.calls += 1
        raise AssertionError("llamada al proveedor en reproducción estricta")


class _Probe(_CachedModelCall):
    def __init__(self, cache) -> None:
        self._gateway, self._cache, self._namespace = _Gateway(), cache, "m|e"


def test_strict_replay_fails_visibly_without_calling_the_provider(tmp_path):
    from ai_service.llm.provider import InterpretInput

    probe = _Probe(ReplayCache(tmp_path / "A.jsonl", "interpretacion", strict=True))
    with pytest.raises(ModelUnavailable) as err:
        probe._cached_call("traza-strict-0001", InterpretInput(tarea="interpretar", mensaje="¿Cuánto se facturó en octubre?"))
    assert err.value.code == "REPLAY_MISSING" and probe._gateway.calls == 0


def test_controlled_replay_options_require_eval_replay():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(TESTS_DIR))
    from sqlgen_support import xiyan_env
    from test_postgres_executor import REAL_ENV

    from ai_service.config.settings import ServiceConfigError, load_service_settings

    base = {**xiyan_env(), **REAL_ENV}
    plain = load_service_settings(base)  # sin las opciones, nada cambia
    assert plain.eval_llm_replay_write is None and plain.eval_llm_replay_strict == frozenset()
    for extra in ({"AI_EVAL_LLM_REPLAY_STRICT": "interpretacion"}, {"AI_EVAL_LLM_REPLAY_WRITE": "x.jsonl"}):
        with pytest.raises(ServiceConfigError, match="AI_EVAL_LLM_REPLAY"):
            load_service_settings({**base, **extra})
