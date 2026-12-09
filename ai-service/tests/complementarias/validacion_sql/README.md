# Complementarias · validacion sql

| Archivo | Funciones de prueba |
|---|---|
| [`test_allowlist.py`](test_allowlist.py) | 9 |
| [`test_readonly_role.py`](test_readonly_role.py) | 4 |
| [`test_schema_metadata.py`](test_schema_metadata.py) | 6 |

Ejecutar esta carpeta (PowerShell, desde la raíz del repositorio):
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/complementarias/validacion_sql -v
```
