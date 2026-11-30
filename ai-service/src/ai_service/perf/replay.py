"""Caché persistente de salidas del Modelo 1 para evaluaciones controladas (``AI_EVAL_LLM_REPLAY``).

Solo se admite con ``AI_SERVICE_EVAL_MODE=1``. Sirve para aislar el efecto de un componente posterior al
intérprete (p. ej. el contexto RAG de XiYanSQL): la primera corrida **graba** la interpretación (y la
explicación) de cada entrada exacta; las configuraciones siguientes la **reproducen** sin llamar a OpenAI.
Así todas las configuraciones parten de la misma interpretación y el coste de API se paga una sola vez.

Misma interfaz que :class:`~ai_service.perf.cache.TtlCache` (``get``/``put``) y la misma clave (SHA-256 del
modelo, esfuerzo, versión de instrucciones y entrada exacta): una entrada distinta nunca reutiliza una salida.
Se guardan solo salidas estructuradas del Modelo 1 (interpretación y texto con marcadores, sin cifras); nunca
filas ni respuestas finales. El archivo es local, de evaluación, y no se versiona.

Comparaciones controladas (solo evaluación):
- ``write_path`` (``AI_EVAL_LLM_REPLAY_WRITE``): las grabaciones nuevas van a OTRO archivo; el original solo se lee
  (protege las grabaciones de la corrida de referencia).
- ``strict`` (``AI_EVAL_LLM_REPLAY_STRICT``): una entrada no grabada NO se pide al proveedor; ``_cached_call`` falla
  de forma visible (``REPLAY_MISSING``) en lugar de sustituirla en silencio.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from ai_service.llm.provider import ExplainOutput, InterpretOutput

_TYPES = {"InterpretOutput": InterpretOutput, "ExplainOutput": ExplainOutput}


class ReplayCache:
    def __init__(self, path: str | Path, name: str, write_path: str | Path | None = None, strict: bool = False) -> None:
        self.name = name
        self.strict = strict
        self._path = Path(path)
        self._write_path = Path(write_path) if write_path else self._path
        self._lock = threading.Lock()
        self._items: dict[str, object] = {}
        self.hits = 0
        self.misses = 0
        for source in dict.fromkeys((self._path, self._write_path)):
            if not source.exists():
                continue
            for line in source.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                record = json.loads(line)
                if record.get("cache") != name or record.get("tipo") not in _TYPES:
                    continue
                self._items[record["clave"]] = _TYPES[record["tipo"]].model_validate_json(record["json"])

    def get(self, key: str) -> object | None:
        with self._lock:
            value = self._items.get(key)
            if value is None:
                self.misses += 1
            else:
                self.hits += 1
            return value

    def put(self, key: str, value: object) -> None:
        tipo = type(value).__name__
        if tipo not in _TYPES:
            return
        record = {"cache": self.name, "clave": key, "tipo": tipo, "json": value.model_dump_json()}  # type: ignore[attr-defined]
        with self._lock:
            self._items[key] = value
            self._write_path.parent.mkdir(parents=True, exist_ok=True)
            with self._write_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)
