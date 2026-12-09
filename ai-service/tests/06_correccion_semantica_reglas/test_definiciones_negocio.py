"""Definiciones de negocio y observaciones funcionales (2026-11-30), detrás de ``AI_ROBUST``:

- ``pedidos``: ventas realizadas (pedidos Closed), pedidos registrados (sin Cancelled) y pendientes (ni uno ni otro);
- ``inventario``: salidas del kardex frente a unidades vendidas en pedidos;
- ``jerarquia``: saldo consolidado de una cuenta con sus divisionarias (árbol del Libro Mayor), divisionaria específica y
  movimientos directos;
- ``periodos``: las fechas del SQL no salen del período del plan;
- ``pronosticos``: sin predicciones sin una metodología verificable.
"""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import secrets
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import guards  # noqa: F401
import pytest
import sqlglot

from ai_service.audit.masking import Pseudonymizer
from ai_service.explanation.markers import render_verified
from ai_service.metrics.accounting import parse_account_ref
from ai_service.metrics.catalog import account_group_sql, account_subtree, account_total_sql, account_tree_sql
from ai_service.http.schemas import Period
from ai_service.orchestrator.pipeline import Orchestrator, _inventory_free_query, _inventory_question
from ai_service.orchestrator.ports import Interpretation
from ai_service.simulation.components import InMemoryAuditSink
from ai_service.sqlgen import robust
from ai_service.validation.allowlist import load_allowlist
from ai_service.validation.validator import SqlValidator

ROOT = SERVICE_ROOT
ALLOWLIST = load_allowlist(ROOT / "knowledge" / "allowlist.readonly_erp.json")
ROLE = "contador_demo"
VALIDATOR = SqlValidator(ALLOWLIST)


def approved(sql: str) -> bool:
    return VALIDATOR.validate(sql, ROLE).approved


# --------------------------------------------------------------------------- pedidos

@pytest.mark.parametrize("question,intent", [
    ("¿Cuál fue el importe vendido por canal de pedido en noviembre de 2026?", "realizadas"),
    ("¿Cuánto se vendió para llevar en octubre?", "realizadas"),
    ("¿Cuántos pedidos cerrados hubo en noviembre?", "realizadas"),
    ("¿Cuál fue el importe de los pedidos por canal en noviembre?", "registrados"),
    ("¿Cuántos pedidos se registraron ayer?", "registrados"),
    ("¿Cuántos pedidos pendientes de cobro hay?", "pendientes"),
    ("¿Qué pedidos siguen abiertos en la mesa 4?", "pendientes"),
    ("¿Cuántos pedidos cancelados hubo?", None),  # otro estado explícito: no se impone nada
    ("¿Cuántos pedidos hubo por estado?", None),
    ("¿Cuánto se facturó en noviembre?", None),
])
def test_order_state_intent(question, intent):
    assert robust.order_state_intent(question) == intent


SALES_BY_CHANNEL = ("SELECT so.order_type, SUM(oi.subtotal) AS total FROM public.sales_order AS so JOIN public.order_item AS oi "
                    "ON oi.order_id = so.id WHERE so.ordered_at >= CAST('2026-11-01' AS DATE) "
                    "AND so.ordered_at < CAST('2026-12-01' AS DATE){extra} GROUP BY so.order_type LIMIT 200")


def test_realized_sales_replace_a_contradicting_status_filter():
    sql = SALES_BY_CHANNEL.format(extra=" AND so.status <> 'Cancelled'")
    out, notes = robust.apply_order_state(sql, "realizadas")
    assert "so.status = 'Closed'" in out and "<> 'Cancelled'" not in out
    assert notes == ["ventas_realizadas: pedidos 'Closed' (sustituye un filtro de estado distinto)"]
    assert approved(out)


def test_registered_orders_keep_or_add_not_cancelled():
    assert robust.apply_order_state(SALES_BY_CHANNEL.format(extra=" AND so.status <> 'Cancelled'"), "registrados")[1] == []
    out, notes = robust.apply_order_state(SALES_BY_CHANNEL.format(extra=""), "registrados")
    assert "so.status <> 'Cancelled'" in out and notes == ["pedidos_importes: sin pedidos 'Cancelled'"] and approved(out)


def test_pending_orders_count():
    sql = ("SELECT COUNT(*) AS pedidos FROM public.sales_order AS so WHERE so.ordered_at >= CAST('2026-11-01' AS DATE) "
           "AND so.ordered_at < CAST('2026-12-01' AS DATE) LIMIT 200")
    out, notes = robust.apply_order_state(sql, "pendientes")
    assert "NOT so.status IN ('Closed', 'Cancelled')" in out and notes and approved(out)
    # «registrados» es una definición de importes: un conteo no cambia.
    assert robust.apply_order_state(sql, "registrados") == (sql, [])


def test_realized_sales_already_closed_is_untouched():
    sql = SALES_BY_CHANNEL.format(extra=" AND so.status = 'Closed'")
    assert robust.apply_order_state(sql, "realizadas") == (sql, [])


def test_other_tables_are_not_touched():
    sql = "SELECT SUM(si.total_amount) FROM public.sales_invoice AS si WHERE si.status = 'Issued' LIMIT 200"
    assert robust.apply_order_state(sql, "realizadas") == (sql, [])


def test_canonical_filters_use_the_order_state():
    out, notes = robust.add_canonical_filters(SALES_BY_CHANNEL.format(extra=""), "", order_state="realizadas")
    assert "so.status = 'Closed'" in out and notes == ["ventas_realizadas: pedidos 'Closed'"]
    out, notes = robust.add_canonical_filters(SALES_BY_CHANNEL.format(extra=""), "")  # sin la opción: regla anterior
    assert "so.status <> 'Cancelled'" in out


# --------------------------------------------------------------------------- inventario

@pytest.mark.parametrize("question,reason", [
    ("¿Cuántas unidades de cada producto salieron por ventas en noviembre de 2026?", "Sale"),
    ("¿Cuántas salidas por merma hubo en octubre?", "Shrinkage"),
    ("Movimientos de inventario por ajuste en octubre", "Adjustment"),
    ("¿Qué insumos ingresaron al inventario por compras?", "Purchase"),
])
def test_inventory_movement_questions(question, reason):
    assert _inventory_question(question)
    free = _inventory_free_query(question)
    assert free is not None and free.filters[0].value == reason and "inventory_movement" in free.tablas
    assert free.concepto_tiempo == "moved_at" and free.usa_periodo


@pytest.mark.parametrize("question", [
    "¿Cuánto stock hay de pollo?",             # stock actual, no movimientos
    "¿Qué plato se vendió más en noviembre?",  # platos vendidos (pedidos)
    "Ventas por plato de octubre",
])
def test_not_inventory_movements(question):
    assert not _inventory_question(question)


def test_movement_word_without_reason_keeps_previous_behaviour():
    assert _inventory_question("¿Cuántos pedidos salieron para llevar?")
    assert _inventory_free_query("¿Cuántos pedidos salieron para llevar?") is None


# --------------------------------------------------------------------------- pronósticos y períodos

@pytest.mark.parametrize("question", [
    "¿Cuánto vamos a vender el próximo año?", "¿Cuánto venderemos en diciembre?", "Dame un pronóstico de ventas",
    "¿Cuál es la proyección de ventas para 2027?", "Estima los ingresos del próximo mes",
])
def test_forecast_requests(question):
    assert robust.is_forecast_request(question)


@pytest.mark.parametrize("question", [
    "¿Qué facturas de compra vencen el próximo mes?", "¿Cuánto vendimos el mes pasado?",
    "¿Cuánto se facturó en noviembre de 2026?", "¿Cuál es la proyección de la consulta por mesa?",
])
def test_not_forecast(question):
    assert not robust.is_forecast_request(question)


NOV = (date(2026, 11, 1), date(2026, 11, 30))


@pytest.mark.parametrize("sql,problem", [
    ("SELECT SUM(si.total_amount) FROM sales_invoice AS si WHERE si.issued_at >= CAST('2026-11-01' AS DATE) "
     "AND si.issued_at < CAST('2026-12-01' AS DATE)", None),
    ("SELECT SUM(si.total_amount) FROM sales_invoice AS si WHERE si.issued_at >= CAST('2026-11-01' AS DATE) "
     "AND si.issued_at < CAST('2027-01-01' AS DATE)", "PERIOD_MISMATCH"),  # F16
    ("SELECT COUNT(*) FROM sales_order AS so WHERE so.ordered_at >= CAST('2026-10-01 00:00:00' AS TIMESTAMP) "
     "AND so.ordered_at < CAST('2026-12-01 00:00:00' AS TIMESTAMP)", "PERIOD_MISMATCH"),
    ("SELECT COUNT(*) FROM sales_order AS so WHERE so.ordered_at BETWEEN CAST('2026-11-01' AS DATE) AND CAST('2026-11-30' AS DATE)",
     None),
    ("SELECT COUNT(*) FROM sales_order AS so WHERE so.status = 'Closed'", None),  # sin fechas: nada que comparar
])
def test_period_problem(sql, problem):
    assert robust.period_problem(sql, *NOV) == problem


# --------------------------------------------------------------------------- jerarquía contable

TREE = [
    {"id": 1, "code": "1", "parent_id": None, "name": "Activo"},
    {"id": 2, "code": "101", "parent_id": 1, "name": "Caja"},
    {"id": 3, "code": "1011", "parent_id": 2, "name": "Caja principal"},
    {"id": 4, "code": "10111", "parent_id": 3, "name": "Caja chica"},
    {"id": 5, "code": "4", "parent_id": None, "name": "Pasivo"},
    {"id": 6, "code": "401", "parent_id": 5, "name": "Gobierno central"},
    {"id": 7, "code": "4011", "parent_id": 6, "name": "IGV"},
    {"id": 8, "code": "4017", "parent_id": 5, "name": "Impuesto a la renta"},  # el ERP la cuelga de «4», no de 401
]


def test_account_subtree_follows_the_ledger_tree():
    assert account_subtree("101", TREE) == ("101", "1011", "10111")
    assert account_subtree("1011", TREE) == ("1011", "10111")
    assert account_subtree("401", TREE) == ("401", "4011")  # 4017 no cuelga de 401 en el catálogo
    assert account_subtree("999", TREE) is None


@pytest.mark.parametrize("message,scope,code", [
    ("¿Cuál fue el saldo de la cuenta 101 en octubre de 2026?", "cuenta", "101"),
    ("Saldo de la divisionaria 1011 en octubre", "cuenta", "1011"),
    ("Movimientos registrados directamente en la cuenta 101 en octubre", "directa", "101"),
    ("Saldo de la cuenta 101 sin sus divisionarias", "directa", "101"),
    ("¿Cuál fue el saldo neto del elemento contable 1 en enero de 2026?", "elemento", "1"),
])
def test_account_reference_with_hierarchy(message, scope, code):
    ref = parse_account_ref(message, max_digits=10, extended=True)
    assert ref is not None and (ref.scope, ref.prefix) == (scope, code)


def test_without_hierarchy_three_digit_accounts_keep_the_balance_route():
    assert parse_account_ref("¿Cuál fue el saldo de la cuenta 101 en octubre de 2026?", extended=True) is None


def test_account_sql_uses_the_exact_list_and_passes_the_validator():
    period = Period(desde=date(2026, 10, 1), hasta=date(2026, 10, 31))
    sql = account_group_sql("101", period, ("101", "1011"))
    assert "aa.code IN ('101', '1011')" in sql and approved(sql)
    total = account_total_sql("101", period, ("101", "1011"))
    assert "aa.code IN ('101', '1011')" in total and approved(total)
    tree = account_tree_sql("101")
    assert "aa.code LIKE '101%'" in tree and approved(tree)
    with pytest.raises(ValueError):
        account_tree_sql("10%'")
    with pytest.raises(ValueError):
        account_group_sql("101", period, ("101'; DROP TABLE x; --",))


# --------------------------------------------------------------------------- orquestación (sin modelos reales)

LEDGER_ROWS = [
    {"account_code": "101", "account_name": "Caja", "account_type": "Activo", "total_debit": "893.50", "total_credit": "1946.19"},
    {"account_code": "1011", "account_name": "Caja principal", "account_type": "Activo", "total_debit": "10.00", "total_credit": "0"},
]


class _Interpreter:
    def __init__(self) -> None:
        self.calls = 0

    def interpret(self, request):
        self.calls += 1
        return Interpretation(intencion="consulta_financiera")


class _Explainer:
    def explain(self, *, figures, text_labels=None, **kw):
        return render_verified("Resultado: " + " ".join(f"{{{{{f.marcador}}}}}" for f in figures) + ".", figures, text_labels)


class _Executor:
    """Catálogo de cuentas para la consulta del árbol; movimientos por cuenta para el resto (filtrados por la lista)."""

    def __init__(self) -> None:
        self.sql: list[str] = []

    def execute(self, verdict):
        assert verdict.approved
        sql = verdict.normalized_sql
        self.sql.append(sql)
        if "parent_id" in sql:
            prefix = sql.split("LIKE '")[1].split("%")[0]
            return [dict(r) for r in TREE if r["code"].startswith(prefix)]  # como la consulta real: candidatas por prefijo
        wanted = set(sqlglot.parse_one(sql, read="postgres").sql().split("IN (")[1].split(")")[0].replace("'", "").split(", ")) \
            if "IN (" in sql else None
        rows = [r for r in LEDGER_ROWS if wanted is None or r["account_code"] in wanted]
        if "AS saldo" in sql:
            debit = sum(Decimal(r["total_debit"]) for r in rows)
            credit = sum(Decimal(r["total_credit"]) for r in rows)
            return [{"saldo": str(debit - credit)}]
        return rows


class _NoGenerator:
    def generate(self, plan, fragments):
        raise AssertionError("XiYanSQL no debe invocarse")


class _NoRetriever:
    def retrieve(self, query, k):
        return []


class _NoFinance:
    def compute(self, plan, rows):
        raise AssertionError("motor genérico no usado")


def build(robust_options):
    interpreter, executor = _Interpreter(), _Executor()
    orch = Orchestrator(
        interpreter=interpreter, retriever=_NoRetriever(), generator=_NoGenerator(), validator=VALIDATOR,
        executor=executor, finance=_NoFinance(), explainer=_Explainer(), audit_sink=InMemoryAuditSink(),
        pseudonymizer=Pseudonymizer(bytes.fromhex(secrets.token_hex(32))), allowed_roles=frozenset(ALLOWLIST.roles),
        clock=lambda: datetime(2026, 11, 30, tzinfo=timezone.utc), metrics_catalog=True,
        integral=frozenset({"cuentas"}), robust=frozenset(robust_options),
    )
    return orch, interpreter, executor


def ask(orch, message):
    payload = {"id_traza": "traza-defs-0001", "usuario": {"id": 1, "rol": ROLE}, "mensaje": message, "contexto": None,
               "historial": [], "fecha_referencia_lima": date(2026, 11, 30).isoformat()}
    return orch.handle(payload, diagnostics=True)


class HierarchyRouteTest(unittest.TestCase):
    def test_consolidated_balance_includes_divisionarias(self) -> None:  # F09
        orch, _i, executor = build({"jerarquia", "metricas"})
        out = ask(orch, "¿Cuál fue el saldo de la cuenta 101 en octubre de 2026?")
        body = out.body
        self.assertEqual(body.estado, "respondida", body.texto)
        self.assertEqual(out.trace.ruta, "metrica")
        self.assertEqual(body.cifras[0].valor, Decimal("-1042.69"))  # (893.50 + 10.00) − 1946.19, naturaleza deudora
        self.assertEqual((body.cifras[1].valor, body.cifras[2].valor), (Decimal("903.50"), Decimal("1946.19")))
        self.assertTrue(any("IN ('101', '1011', '10111')" in s for s in executor.sql))
        self.assertIn("divisionarias", body.detalle.titulo)

    def test_direct_movements_only(self) -> None:
        orch, _i, executor = build({"jerarquia"})
        body = ask(orch, "Movimientos registrados directamente en la cuenta 101 en octubre de 2026").body
        self.assertEqual(body.cifras[0].valor, Decimal("-1052.69"))
        self.assertTrue(any("IN ('101')" in s for s in executor.sql))
        self.assertIn("no incluye sus divisionarias", body.texto)

    def test_specific_divisionaria(self) -> None:
        orch, _i, executor = build({"jerarquia"})
        body = ask(orch, "¿Cuál fue el saldo de la divisionaria 1011 en octubre de 2026?").body
        self.assertEqual(body.cifras[0].valor, Decimal("10.00"))
        self.assertTrue(any("IN ('1011', '10111')" in s for s in executor.sql))

    def test_unknown_account(self) -> None:
        orch, _i, _e = build({"jerarquia"})
        body = ask(orch, "¿Cuál fue el saldo de la cuenta 999 en octubre de 2026?").body
        self.assertEqual(body.estado, "no_resoluble")
        self.assertIn("plan de cuentas", body.texto)
        self.assertEqual(body.cifras, [])


class ForecastTest(unittest.TestCase):
    def test_forecast_is_declined_without_calling_any_model(self) -> None:  # F16
        orch, interpreter, executor = build({"pronosticos"})
        body = ask(orch, "¿Cuánto vamos a vender el próximo año?").body
        self.assertEqual(body.estado, "no_resoluble")
        self.assertIn("No hago pronósticos", body.texto)
        self.assertEqual((interpreter.calls, executor.sql, body.cifras), (0, [], []))

    def test_without_the_option_the_question_follows_the_normal_flow(self) -> None:
        orch, interpreter, _e = build(set())
        ask(orch, "¿Cuánto vamos a vender el próximo año?")
        self.assertEqual(interpreter.calls, 1)


# --------------------------------------------------------------------------- Zilliz: colección explícita

def test_milvus_requires_an_explicit_collection():
    """Sin AI_RAG_MILVUS_COLLECTION el servicio no arranca en modo Milvus (antes usaba en silencio erp_ai_rag_v1)."""
    from ai_service.config.settings import ServiceConfigError, _load_rag_settings

    base = {"AI_RAG_MODE": "milvus", "ZILLIZ_CLOUD_URI": "https://in01-ficticio.zillizcloud.invalid",
            "ZILLIZ_CLOUD_TOKEN": "t" * 40, "AI_RAG_REMOTE_CORPUS_SHA256": "0" * 64}
    with pytest.raises(ServiceConfigError, match="AI_RAG_MILVUS_COLLECTION"):
        _load_rag_settings(base, {})
    assert _load_rag_settings({**base, "AI_RAG_MILVUS_COLLECTION": "erp_ai_rag_v2"}, {}).collection == "erp_ai_rag_v2"
    assert _load_rag_settings({"AI_RAG_MODE": "lexico"}, {}).collection == ""  # sin Milvus no hace falta
