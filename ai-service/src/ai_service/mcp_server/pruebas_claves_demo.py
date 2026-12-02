"""Pruebas en vivo de las claves demo contra el MCP publicado (mismo endpoint que OAuth). Nunca muestra claves.

    $env:PYTHONPATH = "src"; .venv-mcp\\Scripts\\python.exe -m ai_service.mcp_server.pruebas_claves_demo

Usa las claves ``operador`` (activa) y ``docente`` (debe estar inactiva) desde sus archivos protegidos, y crea
claves temporales SOLO en memoria para comprobar caducidad y revocación (sus registros quedan revocados).
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import time

from ai_service.mcp_server.claves_demo import (
    ACTIVE, PREFIX, DemoKeyStore, _load, _save, digest, secret_path, store_path,
)
from ai_service.mcp_server.config import load_http_settings, load_oauth_settings
from ai_service.mcp_server.pruebas_oauth import PROTOCOL, _request, _rpc

META = {"io.modelcontextprotocol/protocolVersion": PROTOCOL,
        "io.modelcontextprotocol/clientInfo": {"name": "pruebas-claves-demo", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {}}


def body(method: str, params: dict | None = None) -> bytes:
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {**(params or {}), "_meta": META}}).encode()


def call(url, bearer, method="tools/list", params=None, extra=None):
    headers = _rpc(bearer, {"Mcp-Method": method, **({"Mcp-Name": params["name"]} if params else {}), **(extra or {})})
    return _request(url, headers=headers, body=body(method, params))


def temp_key(path, key_id, ttl_s):
    secret = PREFIX + secrets.token_urlsafe(32)
    data = _load(path)
    now = time.time()
    data["claves"].append({"id": key_id, "etiqueta": "prueba temporal", "usuario_erp": 90009, "modulos": ["ventas"],
                           "sha256": digest(secret), "estado": ACTIVE, "ttl_horas": ttl_s / 3600, "activada_en": now,
                           "expira_en": now + ttl_s, "creada_en": now})
    _save(path, data)
    return secret


def revoke(path, key_id):
    data = _load(path)
    for d in data["claves"]:
        if d["id"] == key_id:
            d.update(estado="revocada", sha256="", revocada_en=time.time())
    _save(path, data)


def run() -> int:
    oauth = load_oauth_settings(os.environ, load_http_settings(os.environ))
    url = oauth.resource
    path = store_path(dict(os.environ))
    store = DemoKeyStore(path)
    if store.active("docente"):
        print("[CLAVES] La clave 'docente' está ACTIVA: desactívala antes de estas pruebas.", file=sys.stderr)
        return 2
    oper = secret_path(path, "operador").read_text(encoding="utf-8").strip()
    doc = secret_path(path, "docente").read_text(encoding="utf-8").strip()
    rows = []

    def case(name, expected, got, ok_extra=True, detail=""):
        rows.append((name, str(expected), f"{got}{detail}", str(got) == str(expected) and ok_extra))

    s, h, _ = call(url, None)
    case("Sin autenticación", 401, s, "resource_metadata=" in (h.get("WWW-Authenticate") or h.get("www-authenticate") or ""))
    case("Clave incorrecta (formato demo)", 401, call(url, PREFIX + secrets.token_urlsafe(32))[0])
    case("Clave del docente deshabilitada", 401, call(url, doc)[0])
    # Caducada: clave temporal de 3 s (solo en memoria), luego revocada.
    tid = f"prueba-cad-{int(time.time())}"
    tmp = temp_key(path, tid, 3)
    case("Clave temporal vigente", 200, call(url, tmp)[0])
    time.sleep(4)
    case("Clave caducada", 401, call(url, tmp)[0])
    revoke(path, tid)
    # Revocación inmediata sin reiniciar el MCP.
    rid = f"prueba-rev-{int(time.time())}"
    tmp2 = temp_key(path, rid, 600)
    case("Clave temporal antes de revocar", 200, call(url, tmp2)[0])
    revoke(path, rid)
    case("Clave revocada (sin reiniciar)", 401, call(url, tmp2)[0])
    # Clave activa del operador: herramientas autorizadas.
    s, _, raw = call(url, oper)
    tools = sorted(t["name"] for t in json.loads(raw or b"{}").get("result", {}).get("tools", [])) if s == 200 else []
    case("Clave activa: tools/list", 200, s, {"estado_mcp", "estado_erp", "consultar_erp"} <= set(tools), f" {tools}")
    s, _, raw = call(url, oper, "tools/call", {"name": "estado_erp", "arguments": {}})
    res = json.loads(raw or b"{}").get("result", {})
    case("Clave activa: estado_erp (FastAPI)", 200, s, not res.get("isError"),
         f" {json.dumps(res.get('structuredContent'), ensure_ascii=False)}")
    case("La respuesta no contiene la clave", "sí", "sí" if oper not in (raw or b"").decode("utf-8", "ignore") else "NO")
    s = call(url, oper, extra={"Origin": "https://evil.example"})[0]
    case("Origin ajeno con clave válida", 403, s)
    s = call(url, oper, extra={"Origin": "https://claude.ai"})[0]
    rows.append(("Origin https://claude.ai con clave válida", "informativo", str(s), True))
    del oper, doc, tmp, tmp2

    print(f"[CLAVES] {url} | método B (claves demo) junto a OAuth")
    print(f"  {'Prueba':<44}{'Esperado':<13}{'Obtenido':<60}OK")
    for name, exp, got, ok in rows:
        print(f"  {name:<44}{exp:<13}{got[:59]:<60}{'OK' if ok else 'FALLO'}")
    n_ok = sum(ok for *_, ok in rows)
    print(f"[CLAVES] {n_ok}/{len(rows)} correctas")
    return 0 if n_ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(run())
