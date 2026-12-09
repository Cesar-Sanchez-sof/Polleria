"""Perfiles de arranque de Modelo R (``scripts/perf/perfiles_modelo_r.json``): reproducibles y sin experimentos."""

from __future__ import annotations
from rutas import SERVICE_ROOT, TESTS_DIR  # noqa: E402  (raíz de tests/; ver conftest.py)

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(TESTS_DIR))
from sqlgen_support import xiyan_env  # noqa: E402
from test_postgres_executor import REAL_ENV  # noqa: E402

from ai_service.config.settings import load_service_settings  # noqa: E402

PROFILES = json.loads((SERVICE_ROOT / "scripts" / "perf" / "perfiles_modelo_r.json").read_text(encoding="utf-8"))
FINAL = {
    "AI_METRICS_CATALOG": "1", "AI_PERIOD_YEAR": "1", "AI_SEMANTIC_REPAIR": "1", "AI_EXPLAIN_CONTEXT": "1",
    "AI_RAG_INTERPRETER": "v21_familias", "AI_INTEGRAL": "proyeccion,cuentas", "AI_COMPOSITE": "2",
    "AI_PERIOD_RANGES": "1",
    "AI_ROBUST": "claves,estados,sin_movimientos,metricas,empates,pedidos,inventario,jerarquia,periodos,pronosticos",
}
EXPERIMENTAL = {"AI_RAG_CORPUS", "AI_RAG_SQL_K", "XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS", "AI_EVAL_LLM_REPLAY",
                "AI_EVAL_LLM_REPLAY_WRITE", "AI_EVAL_LLM_REPLAY_STRICT", "AI_TRACE_FILE"}


def _apply(components: list[str] | None, inherited: dict[str, str]) -> dict[str, str]:
    """Lo mismo que iniciar_ai_service.ps1: borra ``limpiar_siempre`` y aplica los componentes elegidos."""
    env = {k: v for k, v in inherited.items() if k not in PROFILES["limpiar_siempre"]}
    for comp in PROFILES["componentes"]:
        if components is not None and comp["nombre"] in components:
            for name, value in comp["banderas"].items():
                # Los heredados ya se borraron: solo se acumulan opciones de componentes anteriores (AI_ROBUST).
                previous = env.get(name) if name in PROFILES["acumulables"] else None
                env[name] = f"{previous},{value}" if previous else value
    return env


def test_final_profile_is_exactly_the_recommended_configuration():
    merged: dict[str, str] = {}
    for comp in PROFILES["componentes"]:
        for name, value in comp["banderas"].items():
            merged[name] = f"{merged[name]},{value}" if name in merged and name in PROFILES["acumulables"] else value
    assert merged == FINAL
    assert set(FINAL) | EXPERIMENTAL <= set(PROFILES["limpiar_siempre"])  # nada experimental sobrevive


@pytest.mark.parametrize("stage", range(len(PROFILES["componentes"]) + 1))
def test_progressive_activation_is_valid_and_reproducible(stage):
    base = {**xiyan_env(), **REAL_ENV}
    inherited = {**base, "AI_RAG_CORPUS": "v21", "AI_COMPOSITE": "1", "AI_ROBUST": "claves"}  # restos heredados
    names = [c["nombre"] for c in PROFILES["componentes"][:stage]]
    first, second = load_service_settings(_apply(names, inherited)), load_service_settings(_apply(names, inherited))
    assert first == second  # reproducible
    assert first.rag_corpus == "v1" and first.eval_llm_replay is None and first.trace_file is None
    assert first.composite == (2 if "compuestas" in names else 0)
    expected = set()
    if "robustez" in names:
        expected |= {"claves", "estados", "sin_movimientos", "metricas", "empates"}
    if "definiciones" in names:
        expected |= {"pedidos", "inventario", "jerarquia", "periodos", "pronosticos"}
    assert first.robust == frozenset(expected)


def test_stable_profile_equals_previous_behaviour():
    base = {**xiyan_env(), **REAL_ENV}
    stable = load_service_settings(_apply([], {**base, "AI_ROBUST": "claves", "AI_METRICS_CATALOG": "1"}))
    assert stable == load_service_settings(base)  # las banderas heredadas no cambian nada
