"""Límites de consumo de ``consultar_erp``: consultas por minuto **por usuario** y consultas simultáneas.

Protegen la GPU de XiYanSQL y el presupuesto de OpenAI frente a un cliente MCP que repita llamadas. El cupo
por minuto se lleva por clave (``(iss, sub)`` en HTTP, ``stdio`` en local); la concurrencia es global. Son
**por proceso** (memoria local, ventana deslizante de 60 s): no se comparten entre varios procesos MCP ni
sustituyen al presupuesto del pipeline. Antes de publicar el servicio deben validarse de nuevo.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager

WINDOW_S = 60.0
MAX_TRACKED_KEYS = 100  # pocos usuarios piloto; evita crecer sin límite


class LimitExceeded(Exception):
    """``code``: ``RATE_LIMITED`` (cupo por minuto) o ``BUSY`` (otra consulta en curso)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class QueryLimiter:
    def __init__(self, max_per_minute: int, max_concurrent: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._max_per_minute = max_per_minute
        self._slots = threading.BoundedSemaphore(max_concurrent)
        self._clock = clock
        self._starts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    @contextmanager
    def acquire(self, key: str = "stdio") -> Iterator[None]:
        """Reserva un cupo sin esperar: si no hay, lanza :class:`LimitExceeded` y FastAPI no se contacta."""
        if not self._slots.acquire(blocking=False):
            raise LimitExceeded("BUSY")
        try:
            with self._lock:
                now = self._clock()
                for stale in [k for k, q in self._starts.items() if not q or now - q[-1] >= WINDOW_S]:
                    del self._starts[stale]
                starts = self._starts.get(key)
                if starts is None:
                    if len(self._starts) >= MAX_TRACKED_KEYS:
                        raise LimitExceeded("RATE_LIMITED")
                    starts = self._starts[key] = deque()
                while starts and now - starts[0] >= WINDOW_S:
                    starts.popleft()
                if len(starts) >= self._max_per_minute:
                    raise LimitExceeded("RATE_LIMITED")
                starts.append(now)
            yield
        finally:
            self._slots.release()
