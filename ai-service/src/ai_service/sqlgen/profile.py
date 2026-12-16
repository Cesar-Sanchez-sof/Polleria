"""Perfil de prompt del entrenamiento QLoRA ``json_v10`` (contrato de solicitud 1.0).

Valores verificados en solo lectura contra el proyecto de entrenamiento (2026-10-13):

- Dataset ``v1.7_json_v1.0_balanced`` (400 ejemplos) y ``v1.7.1_json_v1.0_semantic``.
- ``〖DB_ID〗``: ``los_betos`` en el 100 % de los ejemplos. Es la **etiqueta del dataset de
  entrenamiento**, no el identificador del ERP: se conserva solo para no alterar la entrada que el
  adaptador aprendió. Nunca llega al SQL (el validador rechaza nombres calificados no permitidos).
- Plantilla de chat ChatML de Qwen, idéntica en v17 y v171; ``eos_token`` = ``<|im_end|>``.
- Longitud máxima de entrenamiento: 1024 tokens (prompt + SQL).

Ningún valor de este módulo es una ruta local, una credencial ni un dato del ERP.
"""

from __future__ import annotations

PROFILE_ID = "xiyan-json-v1.0"
CONTRACT_VERSION = "1.0"
DIALECT = "PostgreSQL"
TRAINING_DB_ID = "los_betos"
TRAINING_MAX_LENGTH = 1024


def _experimental_total() -> int:
    """``XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS`` (1024-2304): SOLO para experimentos medidos (servicio y servidor de
    inferencia deben tener el mismo valor). Sin definir, el perfil estable: prompt + salida <= longitud de entrenamiento.
    Superarla saca al adaptador de la distribución de entrenamiento (max_length 1024 en configs/qlora_v17_*.yaml)."""
    import os

    text = os.environ.get("XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS", "").strip()
    if not text:
        return TRAINING_MAX_LENGTH
    if not text.isdigit() or not TRAINING_MAX_LENGTH <= int(text) <= 2304:
        raise ValueError("XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS debe estar entre 1024 y 2304.")
    return int(text)


MAX_TOTAL_TOKENS = _experimental_total()
DEFAULT_MAX_NEW_TOKENS = 256

BASE_MODEL_ID = "XGenerationLab/XiYanSQL-QwenCoder-7B-2504"
DEFAULT_ADAPTER = "xiyansql_v17_json_v10_balanced_full"
ALTERNATIVE_ADAPTER = "xiyansql_v171_json_v10_semantic_full"
# v2.1 (exploratorio, 784 ejemplos / 196 pasos): misma receta, base, contrato 1.0 y plantilla que v1.7.
V21_ADAPTER = "xiyansql_v21_struct_qv_constant_s42_exploratorio"
KNOWN_ADAPTERS: frozenset[str] = frozenset({DEFAULT_ADAPTER, ALTERNATIVE_ADAPTER, V21_ADAPTER})
# Modelo base sin QLoRA (solo evaluación). Nunca es un adaptador de producción: ai-service lo exige con
# AI_SERVICE_EVAL_MODE=1. Dos variantes con el mismo modelo, cuantización y plantilla:
# - BASE_WITHOUT_ADAPTER: toma tokenizador y plantilla del directorio de un adaptador conocido (v1.7); es la que
#   produjo las ablaciones publicadas (350 casos y primera versión de las 100 preguntas nuevas).
# - BASE_MODEL_ONLY: toma el tokenizador de la caché del modelo base; no necesita directorio de adaptador.
BASE_WITHOUT_ADAPTER = "xiyansql_base_sin_adaptador"
BASE_MODEL_ONLY = "xiyansql_base_sin_lora"
EVAL_ONLY_ADAPTERS: frozenset[str] = frozenset({BASE_WITHOUT_ADAPTER, BASE_MODEL_ONLY})
