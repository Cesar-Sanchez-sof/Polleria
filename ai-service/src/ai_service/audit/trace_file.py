"""Bitácora local opcional de trazas por consulta (``AI_TRACE_FILE``; desactivada por defecto).

Motivo (mejora 2026-11): las preguntas de la revisión no dejaron rastro recuperable porque el servicio solo
escribe a ``stderr`` y la auditoría es en memoria. Esta bitácora JSONL permite reconstruir una consulta:
pregunta, intención, ruta, plan (consulta/concepto/cuenta/período), SQL generado y validado, códigos, filas,
cifras verificadas, texto final y, en la ruta de métricas, fórmula, desglose por cuenta y limitaciones.

Minimización: nunca el usuario (ni su seudónimo), tokens, filas crudas del resultado ni el historial. Una
pregunta con datos sensibles se sustituye por un aviso. El archivo es local y no se versiona.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from ai_service.audit.masking import contains_sensitive

SENSITIVE_PLACEHOLDER = "(omitida: contiene datos sensibles)"
MAX_MESSAGE_CHARS = 500


def _message(raw_body: str) -> str | None:
    try:
        payload = json.loads(raw_body)
    except ValueError:
        return None
    message = payload.get("mensaje") if isinstance(payload, dict) else None
    if not isinstance(message, str):
        return None
    return SENSITIVE_PLACEHOLDER if contains_sensitive(message) else message[:MAX_MESSAGE_CHARS]


class TraceFileWriter:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()

    def entry(self, outcome: object, raw_body: str, canal: str | None = None) -> dict | None:
        audit = getattr(outcome, "audit", None)
        if audit is None:
            return None
        trace = getattr(outcome, "trace", None)
        body = getattr(outcome, "body", None)
        data: dict[str, object] = {
            "registrado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "id_traza": audit.id_traza,
            "canal": canal,
            "pregunta": _message(raw_body),
            "http": getattr(outcome, "status_code", None),
            "estado": audit.estado,
            "intencion": audit.intencion,
            "codigos": list(audit.codigos_rechazo),
            "versiones": dict(audit.versiones),
        }
        if trace is not None:
            data.update({
                "ruta": trace.ruta, "consulta": trace.consulta, "concepto": trace.concepto, "ajuste": trace.ajuste,
                "cuenta": trace.cuenta, "periodo": trace.periodo.model_dump(mode="json") if trace.periodo else None,
                "tablas_rag": list(trace.tablas_rag), "fuente_rag": trace.fuente_rag, "indice_rag": trace.indice_rag,
                "sql_generado": trace.sql_generado, "sql_previo_reintento": trace.sql_previo, "reintento": trace.reintento,
                "sql_validado": trace.sql_validado, "motivos_rechazo": list(trace.motivos_rechazo), "filas": trace.filas,
                "etapas": [s.model_dump(mode="json") for s in trace.etapas], "duracion_total_ms": trace.duracion_total_ms,
            })
        metric = getattr(outcome, "metric", None)
        if metric:
            data["calculo"] = metric
        knowledge = getattr(outcome, "knowledge", None)
        if knowledge:
            data["conocimiento_interprete"] = knowledge
        prompt = getattr(outcome, "prompt", None)
        if prompt:
            data["prompt_sql"] = prompt  # caracteres por sección e ids del contexto RAG (sin datos del ERP)
        model = getattr(trace, "modelo_sql", None) if trace is not None else None
        if model is not None:
            data["tokens_sql"] = {"prompt": model.tokens_prompt, "salida": model.tokens_salida, "fin": model.fin}
        if body is not None and hasattr(body, "texto"):
            data["respuesta"] = body.texto
            data["cifras"] = [f.model_dump(mode="json") for f in getattr(body, "cifras", [])]
            detalle = getattr(body, "detalle", None)
            data["detalle"] = detalle.model_dump(mode="json") if detalle is not None else None
        return data

    def write(self, outcome: object, raw_body: str, canal: str | None = None) -> None:
        """Nunca interrumpe la respuesta: un fallo de escritura solo se ignora."""
        data = self.entry(outcome, raw_body, canal)
        if data is None:
            return
        try:
            line = json.dumps(data, ensure_ascii=False, default=str)
            with self._lock:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
        except (OSError, TypeError, ValueError):
            pass
