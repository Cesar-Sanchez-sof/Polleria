# Complementarias · mcp

| Archivo | Funciones de prueba |
|---|---|
| [`test_mcp_channel.py`](test_mcp_channel.py) | 12 |
| [`test_mcp_http.py`](test_mcp_http.py) | 9 |
| [`test_mcp_identidad_neon.py`](test_mcp_identidad_neon.py) | 21 |

Ejecutar esta carpeta (PowerShell, desde la raíz del repositorio):
```powershell
cd ai-service; $env:PYTHONPATH='src;.'; .\.venv\Scripts\python.exe -m pytest tests/complementarias/mcp -v
```
Las pruebas MCP necesitan el paquete `mcp`: ejecútalas con `.venv-mcp` (con `.venv` se omiten), salvo `test_mcp_channel.py`, que se ejecuta con `.venv`.
