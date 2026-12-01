"""Verificación de arranque y conexión por ``stdio`` con el cliente oficial del SDK.

Lanza el servidor como subproceso (igual que lo hará MCP Inspector), completa la negociación del
protocolo y muestra lo que el servidor anuncia. Si el servidor escribiera algo que no fuera JSON-RPC en
``stdout``, la conexión fallaría. Uso (desde ``ai-service/``)::

    $env:PYTHONPATH = "src"
    .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.verificar
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

SRC = Path(__file__).resolve().parents[2]


async def verify() -> int:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "ai_service.mcp_server"],
        env={"PYTHONPATH": str(SRC)},
        cwd=SRC.parent,
    )
    started = time.perf_counter()
    async with Client(params) as client:
        connected_ms = int((time.perf_counter() - started) * 1000)
        info = client.server_info
        protocol = client.protocol_version
        tools = (await client.list_tools()).tools
    print("[VERIFICAR] Conexión stdio establecida")
    print(f"  servidor     : {info.name if info else '-'} {info.version if info else ''}")
    print(f"  título       : {info.title if info else '-'}")
    print(f"  protocolo    : {protocol}")
    print(f"  herramientas : {len(tools)} {[tool.name for tool in tools]}")
    print(f"  conexión     : {connected_ms} ms")
    return 0


def main() -> int:
    try:
        return anyio.run(verify)
    except Exception as exc:  # resumen sin traza: el detalle queda en el stderr del servidor
        print(f"[VERIFICAR] FALLO: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
