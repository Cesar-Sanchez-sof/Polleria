"""Servidor MCP del ERP sobre Modelo R v1.7 (piloto; ver ``docs/mcp/``).

Proceso independiente de FastAPI que se ejecuta SOLO en ``ai-service/.venv-mcp`` (SDK ``mcp`` 2.3.0;
versiones en ``requirements/mcp-lock.txt``). Llama a FastAPI por HTTP en ``127.0.0.1`` con los mismos
controles que el proxy del ERP; no duplica el motor de consultas.

Con ``stdio``, ``stdout`` transporta exclusivamente los mensajes JSON-RPC del protocolo: todos los
registros van a ``stderr``.
"""

SERVER_NAME = "erp-modelo-r"
SERVER_VERSION = "0.2.0"
