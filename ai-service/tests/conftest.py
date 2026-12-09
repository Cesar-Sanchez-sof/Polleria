"""Configuración común de pytest para ai-service/tests (sin fixtures ni cambios de comportamiento).

Las pruebas están organizadas en carpetas (``NN_<grupo>/`` y ``complementarias/<area>/``). Este archivo añade a
``sys.path`` la raíz de ``tests/`` (auxiliares compartidos: ``guards``, ``rutas``, ``pipeline_support``,
``sqlgen_support``) y cada carpeta con pruebas, para que se mantengan las importaciones entre módulos de prueba
(p. ej. ``from test_postgres_executor import FakeConnection``). Los nombres de módulo de prueba son únicos.
"""
import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
for _dir in [_TESTS, *sorted({p.parent for p in _TESTS.rglob("test_*.py") if "resultados" not in p.parts})]:
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))
