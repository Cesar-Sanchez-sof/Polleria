"""Rutas compartidas por las pruebas, independientes de la carpeta en que esté cada archivo de prueba."""
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent  # ai-service/tests/
SERVICE_ROOT = TESTS_DIR.parent  # ai-service/
FIXTURES = TESTS_DIR / "fixtures"  # datos de prueba compartidos
