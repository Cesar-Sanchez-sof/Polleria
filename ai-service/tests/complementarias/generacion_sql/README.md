# Complementarias · generacion sql

| Archivo | Funciones de prueba |
|---|---|
| [`test_free_route.py`](test_free_route.py) | 54 |
| [`test_inference_server.py`](test_inference_server.py) | 11 |
| [`test_model_evidence.py`](test_model_evidence.py) | 12 |
| [`test_sqlgen_client.py`](test_sqlgen_client.py) | 7 |
| [`test_sqlgen_output.py`](test_sqlgen_output.py) | 2 |
| [`test_sqlgen_prompt.py`](test_sqlgen_prompt.py) | 26 |
| [`test_sqlgen_settings.py`](test_sqlgen_settings.py) | 8 |

Ejecutar esta carpeta (PowerShell, desde la raíz del repositorio):
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/complementarias/generacion_sql -v
```
