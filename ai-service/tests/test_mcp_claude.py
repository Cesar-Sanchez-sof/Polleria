"""MCP Claude: configuración segura, validación obligatoria y herramientas estrictas (sin BD ni red)."""

from __future__ import annotations

import pytest

pytest.importorskip("mcp")
pytest.importorskip("psycopg")

from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

from ai_service.mcp_claude.config import ClaudeMcpSettings, load_settings  # noqa: E402
from ai_service.mcp_claude.server import build_tools  # noqa: E402
from ai_service.mcp_server.config import McpConfigError  # noqa: E402


def _no_db():
    raise AssertionError("no debe conectarse a la base")


@pytest.fixture(scope="module")
def tools():
    built = build_tools(ClaudeMcpSettings(dsn="postgresql://ai_readonly@127.0.0.1:5466/x"), connection_factory=_no_db)
    return {t.name: t for t in built}


@pytest.mark.parametrize("dsn", [
    "postgresql://ai_readonly@127.0.0.1:5455/erp_congelada",          # réplica de la evaluación
    "postgresql://ai_readonly@ep-x.neon.tech:5432/neondb",              # remoto (Neon)
    "postgresql://postgres@127.0.0.1:5466/erp_mcp_claude",              # rol con privilegios
])
def test_config_rechaza_bd_no_aislada(dsn, tmp_path):
    with pytest.raises(McpConfigError):
        load_settings({"MCP_CLAUDE_DSN": dsn}, operator_dotenv=tmp_path / "x")


def test_config_acepta_bd_local_de_pruebas(tmp_path):
    settings = load_settings({"MCP_CLAUDE_DSN": "postgresql://ai_readonly:p@127.0.0.1:5466/erp_mcp_claude"},
                             operator_dotenv=tmp_path / "x")
    assert "p@" not in repr(settings)


def test_cinco_herramientas_de_solo_lectura_y_estrictas(tools):
    assert set(tools) == {"estado_erp_claude", "obtener_esquema_erp", "recuperar_conocimiento_erp", "validar_sql", "ejecutar_sql"}
    for tool in tools.values():
        assert tool.parameters["additionalProperties"] is False
        assert tool.annotations.read_only_hint is True


@pytest.mark.parametrize("sql", [
    "DELETE FROM sales_order",
    "UPDATE product SET name = 'x'",
    "DROP TABLE product",
    "SELECT * FROM pg_user",
    "SELECT 1; SELECT 2",
    "SELECT d.debit FROM journal_entry_detail d",  # sin filtro de asientos registrados (P-4)
])
def test_validar_y_ejecutar_rechazan_sin_tocar_la_bd(tools, sql):
    assert tools["validar_sql"].fn(sql)["aprobado"] is False
    with pytest.raises(ToolError):
        tools["ejecutar_sql"].fn(sql)


def test_esquema_y_conocimiento(tools):
    schema = tools["obtener_esquema_erp"].fn(["journal_entry"])
    assert "journal_entry(" in schema["esquema"] and len(schema["tablas_disponibles"]) == 25
    with pytest.raises(ToolError):
        tools["obtener_esquema_erp"].fn(["users"])
    assert tools["recuperar_conocimiento_erp"].fn("asientos registrados saldo", 3)["documentos"]


# --------------------------------------------------------------------------- modo operativo (Neon)
NEON = "ep-x-pooler.c-7.us-east-2.aws.neon.tech"


@pytest.mark.parametrize("dsn", [
    f"postgresql://xiyansql_readonly:p@{NEON}/neondb?sslmode=require",   # rol con SELECT fuera de la allowlist
    f"postgresql://neondb_owner:p@{NEON}/neondb?sslmode=require",        # credenciales administrativas
    f"postgresql://ai_readonly:p@{NEON}/neondb",                          # sin TLS
    "postgresql://ai_readonly:p@db.example.com/neondb?sslmode=require",   # host que no es Neon
])
def test_operativo_rechaza_conexiones_no_minimas(dsn, tmp_path):
    with pytest.raises(McpConfigError):
        load_settings({"MCP_CLAUDE_MODE": "operativo", "MCP_CLAUDE_DSN_OPERATIVO": dsn}, operator_dotenv=tmp_path / "x")


def test_operativo_acepta_rol_minimo_en_neon(tmp_path):
    s = load_settings({"MCP_CLAUDE_MODE": "operativo",
                       "MCP_CLAUDE_DSN_OPERATIVO": f"postgresql://ai_readonly:p@{NEON}/neondb?sslmode=require"},
                      operator_dotenv=tmp_path / "x")
    assert s.mode == "operativo"


def test_operativo_cerrado_si_no_se_verifican_permisos():
    def unavailable():
        raise OSError("sin red")
    built = {t.name: t for t in build_tools(ClaudeMcpSettings(dsn="x", mode="operativo"), connection_factory=unavailable)}
    estado = built["estado_erp_claude"].fn()
    assert estado["habilitado"] is False and estado["motivos"]
    with pytest.raises(ToolError, match="Modo operativo cerrado"):
        built["ejecutar_sql"].fn("SELECT COUNT(*) AS n FROM product")


def test_redaccion_de_texto_libre():
    from ai_service.mcp_claude.server import redact_text
    out = redact_text("ana@x.com RUC 20123456789 DNI 12345678 comprobante B001-00000045 total S/ 20.00")
    assert "ana@x.com" not in out and "20123456789" not in out and "12345678" not in out
    assert "B001-00000045" in out and "S/ 20.00" in out


def test_excepcion_demo_solo_xiyansql_en_operativo(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(f"DATABASE_URL_READONLY=postgresql://xiyansql_readonly:p@{NEON}/neondb?sslmode=require\n")
    s = load_settings({"MCP_CLAUDE_MODE": "operativo", "MCP_CLAUDE_EXCEPCION_DEMO": "xiyansql_readonly"},
                      operator_dotenv=tmp_path / "x", service_dotenv=env_file)
    assert s.demo_exception and "xiyansql_readonly" in s.dsn
    for env in ({"MCP_CLAUDE_EXCEPCION_DEMO": "xiyansql_readonly"},                                   # en evaluación
                {"MCP_CLAUDE_MODE": "operativo", "MCP_CLAUDE_EXCEPCION_DEMO": "neondb_owner"}):        # otro rol
        with pytest.raises(McpConfigError):
            load_settings(env, operator_dotenv=tmp_path / "x", service_dotenv=env_file)


def test_excepcion_solo_tolera_lectura_fuera_de_allowlist(monkeypatch):
    import ai_service.mcp_claude.server as srv
    monkeypatch.setattr(srv, "verify_operational_role", lambda f, a: ["LEE_FUERA_DE_ALLOWLIST:9_columnas", "PRIVILEGIOS_DE_ESCRITURA"])
    built = {t.name: t for t in build_tools(ClaudeMcpSettings(dsn="x", mode="operativo", demo_exception=True),
                                            connection_factory=_no_db)}
    estado = built["estado_erp_claude"].fn()
    assert estado["habilitado"] is False and estado["motivos"] == ["PRIVILEGIOS_DE_ESCRITURA"] and estado["advertencia"]


# --------------------------------------------------------------------------- remoto (Claude.ai): identidad y módulos
def _remote_tools(identity, **kw):
    import ai_service.mcp_claude.server as srv
    srv_verify, problems = srv.verify_operational_role, kw.pop("problems", [])
    srv.verify_operational_role = lambda f, a: problems
    try:
        return {t.name: t for t in build_tools(ClaudeMcpSettings(dsn="x", **kw), connection_factory=_no_db,
                                               identity=identity, remote=True)}
    finally:
        srv.verify_operational_role = srv_verify


def test_remoto_limita_tablas_a_los_modulos_del_usuario():
    from ai_service.mcp_server.erp_identity import ErpIdentity
    tools = _remote_tools(lambda: (ErpIdentity(user_id=7, modules=("ventas",)), "iss|sub"))
    visibles = tools["obtener_esquema_erp"].fn()["tablas_disponibles"]
    assert "sales_order" in visibles and "purchase_invoice" not in visibles
    assert any(m.startswith("MODULE_NOT_ALLOWED") for m in
               tools["validar_sql"].fn("SELECT COUNT(*) AS n FROM purchase_invoice")["motivos"])
    with pytest.raises(ToolError, match="rechazado"):
        tools["ejecutar_sql"].fn("SELECT COUNT(*) AS n FROM purchase_invoice")


def test_remoto_sin_identidad_valida_no_accede():
    from ai_service.mcp_server.erp_identity import IdentityDenied

    def denied():
        raise IdentityDenied("NOT_MAPPED")
    tools = _remote_tools(denied)
    for name, args in (("estado_erp_claude", {}), ("obtener_esquema_erp", {}), ("validar_sql", {"sql": "SELECT 1 AS a"}),
                       ("ejecutar_sql", {"sql": "SELECT 1 AS a"})):
        with pytest.raises(ToolError, match="Acceso no permitido"):
            tools[name].fn(**args)


def test_remoto_prohibe_la_excepcion_demo_y_roles_no_minimos():
    from ai_service.mcp_server.erp_identity import ErpIdentity
    ok = lambda: (ErpIdentity(user_id=7, modules=("ventas",)), "k")  # noqa: E731
    for kw in ({"mode": "operativo", "demo_exception": True, "problems": ["LEE_FUERA_DE_ALLOWLIST:142_columnas"]},
               {"problems": ["LEE_FUERA_DE_ALLOWLIST:3_columnas"]}):
        tools = _remote_tools(ok, **kw)
        assert tools["estado_erp_claude"].fn()["habilitado"] is False
        with pytest.raises(ToolError, match="cerrado"):
            tools["ejecutar_sql"].fn("SELECT COUNT(*) AS n FROM sales_order")
