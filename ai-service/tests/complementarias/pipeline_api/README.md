# Complementarias · pipeline api

| Archivo | Funciones de prueba |
|---|---|
| [`test_budget.py`](test_budget.py) | 19 |
| [`test_contracts.py`](test_contracts.py) | 13 |
| [`test_diagnostics.py`](test_diagnostics.py) | 11 |
| [`test_eval_mode.py`](test_eval_mode.py) | 12 |
| [`test_gold_set.py`](test_gold_set.py) | 5 |
| [`test_perfiles_modelo_r.py`](test_perfiles_modelo_r.py) | 3 |
| [`test_pipeline_budget.py`](test_pipeline_budget.py) | 7 |
| [`test_replay_controlled.py`](test_replay_controlled.py) | 3 |
| [`test_settings.py`](test_settings.py) | 11 |
| [`test_trace_file.py`](test_trace_file.py) | 5 |

Ejecutar esta carpeta (PowerShell, desde la raíz del repositorio):
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/complementarias/pipeline_api -v
```
