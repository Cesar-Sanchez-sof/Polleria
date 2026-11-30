"""Catálogo de métricas contables con definición verificada en el ERP.

Cada métrica declara su fórmula (la del Estado de Resultados del ERP), su fuente y su significado. Las
consultas son **plantillas fijas** con parámetros resueltos en el backend (período y prefijo de cuenta,
ambos validados aquí); el SQL resultante pasa igualmente por el SQL Validator y el Executor de solo
lectura del pipeline. El cálculo se hace con ``Decimal`` (``metrics.accounting``).

La detección de un indicador es determinista (sinónimos en español). Se aplica al mensaje y al campo
``indicador`` que ya devuelve el intérprete; no se añaden llamadas a modelos.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ai_service.finance.money import round2
from ai_service.http.schemas import Figure, Period
from ai_service.metrics.accounting import (
    ELEMENT_NATURE,
    ELEMENTS,
    LINE_PREFIXES,
    AccountBalance,
    AccountRef,
    IncomeStatement,
    balances_from_rows,
    income_statement,
    is_detail_account,
    nature_of,
)
from ai_service.orchestrator.ports import FinanceResult

ERP_SOURCE = "lib/accounting/income-statement.ts"
MAX_ACCOUNT_FIGURES = 12
COST_OF_SALES_NOTE = (
    "El costo de ventas que registra el ERP es una estimación (40 % del subtotal de cada venta), no el costo "
    "real del kardex."
)
NO_OPEX_NOTE = "El plan de cuentas no tiene cuentas 94 ni 95, por lo que los gastos de administración y de ventas valen 0."


def normalize(text: str) -> str:
    """Minúsculas y sin tildes (para comparar sinónimos)."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


@dataclass(frozen=True)
class Component:
    """Una cifra del cálculo: atributo de :class:`IncomeStatement`, etiqueta y significado (sin dígitos)."""

    key: str
    label: str
    meaning: str


@dataclass(frozen=True)
class Metric:
    id: str
    titulo: str  # sin dígitos (va al explicador)
    formula: str  # con códigos PCGE (solo para el detalle)
    pattern: re.Pattern[str]
    components: tuple[Component, ...]  # el primero es la cifra principal
    unit: str = "PEN"
    ratio: tuple[str, str] | None = None  # (numerador, denominador) para márgenes en %
    notes: tuple[str, ...] = ()
    explain_all: bool = True  # el explicador recibe todas las cifras (fórmulas cortas)


def _p(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


_OPERATING_INCOME = Component("operating_income", "Ingresos operativos (70 − 709 − 74)",
                              "ingresos operativos: ventas menos devoluciones y descuentos")
_SALES = Component("line:ingresos_ordinarios", "Ventas · cuenta 70 (haber − debe)", "ventas registradas en contabilidad")
_RETURNS = Component("line:devoluciones", "Devoluciones sobre ventas · 709 (debe − haber)", "devoluciones sobre ventas")
_DISCOUNTS = Component("line:descuentos", "Descuentos concedidos · 74 (debe − haber)", "descuentos concedidos")
_COST = Component("cost_of_sales", "Costo de ventas · 69 (debe − haber)", "costo de ventas")
_GROSS = Component("gross_profit", "Utilidad bruta = ingresos operativos − costo de ventas", "utilidad bruta")
_OPEX = Component("operating_expenses", "Gastos de administración y ventas · 94 + 95", "gastos de administración y de ventas")
_OP_PROFIT = Component("operating_profit", "Utilidad operativa = utilidad bruta − gastos 94/95", "utilidad operativa")
_OTHER = Component("other_net", "Otros ingresos (75, 76) − otros gastos (65, 66)", "otros ingresos menos otros gastos")
_FIN_IN = Component("financial_income", "Ingresos financieros · 77", "ingresos financieros")
_FIN_OUT = Component("financial_expenses", "Gastos financieros · 67", "gastos financieros")
_EXCHANGE = Component("exchange_net", "Diferencia de cambio neta (776 − 676)", "diferencia de cambio neta")
_BEFORE = Component("result_before_taxes", "Resultado antes de impuestos", "resultado antes del impuesto a la renta")
_TAX = Component("income_tax", "Impuesto a la renta · 88", "impuesto a la renta")
_RESULT_KEYS = frozenset({"gross_profit", "operating_profit", "result_before_taxes", "net_profit", "other_net"})
_NET = Component("net_profit", "Utilidad neta del período", "utilidad o pérdida neta del período")

METRICS: dict[str, Metric] = {m.id: m for m in (
    Metric(
        "estado_resultados", "Estado de resultados", "Estado de Resultados por función (PCGE 2019)",
        _p(r"estado de (resultados|ganancias y perdidas)|\bp\s?&\s?l\b"),
        (_NET, _OPERATING_INCOME, _COST, _GROSS, _OPEX, _OP_PROFIT, _OTHER, _FIN_IN, _FIN_OUT, _EXCHANGE, _BEFORE, _TAX),
        notes=(COST_OF_SALES_NOTE, NO_OPEX_NOTE), explain_all=False,
    ),
    Metric(
        "margen_bruto", "Margen bruto", "Margen bruto = utilidad bruta ÷ ingresos operativos × 100",
        _p(r"margen (de (utilidad|ganancia) )?brut[oa]"), (_GROSS, _OPERATING_INCOME, _COST), unit="%",
        ratio=("gross_profit", "operating_income"), notes=(COST_OF_SALES_NOTE,),
    ),
    Metric(
        "margen_neto", "Margen neto", "Margen neto = utilidad neta ÷ ingresos operativos × 100",
        _p(r"margen (de (utilidad|ganancia) )?net[oa]"), (_NET, _OPERATING_INCOME), unit="%",
        ratio=("net_profit", "operating_income"), notes=(COST_OF_SALES_NOTE,),
    ),
    Metric(
        "resultado_antes_impuestos", "Resultado antes de impuestos",
        "Utilidad operativa + otros + diferencia de cambio + 77 − 67",
        _p(r"(resultado|utilidad|ganancia)s? antes de(l)? impuestos?"),
        (_BEFORE, _OP_PROFIT, _OTHER, _FIN_IN, _FIN_OUT), notes=(COST_OF_SALES_NOTE,), explain_all=False,
    ),
    Metric(
        "utilidad_neta", "Utilidad neta", "Resultado antes de impuestos − impuesto a la renta (88)",
        _p(r"(utilidad|ganancia|perdida|resultado)s? net[ao]s?|(resultado|utilidad|ganancia|perdida)s? del (ejercicio|periodo)"
           r"|(gane|ganamos|perdimos|perdi)\b.*\b(neto|en total)"
           # «¿Cuánto ganamos?», «¿pérdida o ganancia?»: el resultado del período (Estado de Resultados), salvo que
           # la pregunta nombre ventas o compras (entonces es otra magnitud: margen de un producto, ventas − compras).
           r"|^(?!.*\b(ventas?|compras?|vend\w+|compr\w+|margen)\b).*\b(ganancias?|perdidas?|ganamos|perdimos|gano|perdio)\b"),
        (_NET, _OPERATING_INCOME, _COST, _BEFORE), notes=(COST_OF_SALES_NOTE, NO_OPEX_NOTE), explain_all=False,
    ),
    Metric(
        "utilidad_operativa", "Utilidad operativa", "Utilidad bruta − gastos de administración (94) y ventas (95)",
        _p(r"(utilidad|ganancia|resultado)s? (operativ[ao]s?|operacional(es)?|de (la )?operacion)"),
        (_OP_PROFIT, _GROSS, _OPEX), notes=(COST_OF_SALES_NOTE, NO_OPEX_NOTE),
    ),
    Metric(
        "utilidad_bruta", "Utilidad bruta", "Ingresos operativos (70 − 709 − 74) − costo de ventas (69)",
        _p(r"(utilidad|ganancia|resultado)s? brut[ao]s?"), (_GROSS, _OPERATING_INCOME, _COST), notes=(COST_OF_SALES_NOTE,),
    ),
    Metric(
        "costo_ventas", "Costo de ventas", "Saldo deudor de la cuenta 69 (debe − haber)",
        _p(r"costos? (de (lo )?)?(las )?ventas?|costos? de lo vendido|costos? de (las )?mercaderias vendidas"),
        (_COST,), notes=(COST_OF_SALES_NOTE,),
    ),
    Metric(
        "ingresos_operativos", "Ingresos operativos", "Cuenta 70 (haber − debe) − devoluciones 709 − descuentos 74",
        _p(r"ingresos? (operativ[oa]s?|operacional(es)?|ordinari[oa]s?|de (las )?actividades ordinarias)"
           r"|ingresos? (total(es)? )?(de|por) (las )?operacion(es)?|ingresos? de operacion(es)?"
           r"|total de (los )?ingresos? (de|por) (las )?operacion(es)?"),
        (_OPERATING_INCOME, _SALES, _RETURNS, _DISCOUNTS),
    ),
)}
# Orden de detección: del más específico al más general.
DETECTION_ORDER = ("estado_resultados", "margen_bruto", "margen_neto", "resultado_antes_impuestos", "utilidad_neta",
                   "utilidad_operativa", "utilidad_bruta", "costo_ventas", "ingresos_operativos")


# Indicadores financieros con nombre propio que el ERP no calcula: se dice en lugar de improvisar una fórmula.
UNAVAILABLE_RE = re.compile(
    r"\b(rotacion|liquidez|prueba acida|razon corriente|capital de trabajo|endeudamiento|apalancamiento|solvencia"
    r"|rentabilidad (sobre|del) (el )?(patrimonio|activo)|roe|roa|ebitda|punto de equilibrio|dias de (cobro|pago))\b"
)
AVAILABLE_TEXT = ("Puedo calcular, según el Estado de Resultados del ERP: ingresos operativos, costo de ventas, utilidad "
                  "bruta, operativa y neta, resultado antes de impuestos, márgenes bruto y neto, y los saldos de un "
                  "elemento o cuenta del plan contable.")


def unavailable_indicator(*texts: str | None) -> bool:
    return any(UNAVAILABLE_RE.search(normalize(t)) for t in texts if t)


def detect_metric(*texts: str | None) -> Metric | None:
    """Primera métrica cuyos sinónimos aparecen en alguno de los textos (mensaje, indicador del intérprete)."""
    normalized = [normalize(t) for t in texts if t]
    for metric_id in DETECTION_ORDER:
        metric = METRICS[metric_id]
        if any(metric.pattern.search(t) for t in normalized):
            return metric
    return None


# --------------------------------------------------------------------------- SQL (plantillas fijas)

_BASE_SELECT = (
    "SELECT aa.code AS account_code, aa.name AS account_name, aa.type AS account_type, "
    "COALESCE(SUM(jed.debit), 0) AS total_debit, COALESCE(SUM(jed.credit), 0) AS total_credit "
    "FROM journal_entry_detail AS jed "
    "JOIN journal_entry AS je ON je.id = jed.entry_id "
    "JOIN accounting_account AS aa ON aa.id = jed.account_id "
)
_PREFIX_RE = re.compile(r"^[1-9][0-9]{0,9}$")
_CODE_RE = re.compile(r"^[0-9]{1,10}$")  # código exacto de una cuenta del catálogo (AI_ROBUST=jerarquia)


def _date_range(period: Period) -> str:
    desde: date = period.desde
    hasta: date = period.hasta
    return (f"je.entry_date >= CAST('{desde.isoformat()}' AS DATE) "
            f"AND je.entry_date <= CAST('{hasta.isoformat()}' AS DATE)")


def income_statement_sql(period: Period) -> str:
    """Movimientos por cuenta de los elementos 6-9 (como ``income-statement.service.ts``): asientos
    registrados, cuentas activas, fecha del asiento dentro del rango (extremos incluidos)."""
    return (
        _BASE_SELECT
        + f"WHERE je.status = TRUE AND aa.active = TRUE AND {_date_range(period)} "
        "AND (aa.code LIKE '6%' OR aa.code LIKE '7%' OR aa.code LIKE '8%' OR aa.code LIKE '9%') "
        "GROUP BY aa.code, aa.name, aa.type ORDER BY aa.code"
    )


def _accounts_filter(prefix: str, codes: tuple[str, ...] = ()) -> str:
    """Prefijo del PCGE (``aa.code LIKE 'p%'``) o, con ``codes`` (``AI_ROBUST=jerarquia``), la lista exacta de cuentas
    del árbol del catálogo. Solo dígitos: nunca texto del usuario en el SQL."""
    if not _PREFIX_RE.match(prefix):
        raise ValueError("Prefijo de cuenta inválido.")
    if codes:
        if not all(_CODE_RE.match(c) for c in codes):
            raise ValueError("Código de cuenta inválido.")
        return f"aa.code IN ({', '.join(repr(c) for c in sorted(set(codes)))})"
    return f"aa.code LIKE '{prefix}%'"


def account_group_sql(prefix: str, period: Period, codes: tuple[str, ...] = ()) -> str:
    """Movimientos por cuenta de un elemento o una cuenta y sus subcuentas (prefijo o lista validada)."""
    return (
        _BASE_SELECT
        + f"WHERE je.status = TRUE AND {_date_range(period)} AND {_accounts_filter(prefix, codes)} "
        "GROUP BY aa.code, aa.name, aa.type ORDER BY aa.code"
    )


def account_tree_sql(code: str) -> str:
    """Candidatas del subárbol de ``code``: las cuentas cuyo código empieza por él (en el PCGE, y en el catálogo del ERP,
    el código de una divisionaria extiende el de su padre). :func:`account_subtree` se queda solo con las que cuelgan de
    ``code`` por ``parent_id``, como el Libro Mayor (p. ej. descarta 4017 si el ERP la cuelga de «4»). Pocas filas: el
    catálogo entero superaría el límite del ejecutor."""
    if not _CODE_RE.match(code):
        raise ValueError("Código de cuenta inválido.")
    return f"SELECT aa.id, aa.code, aa.parent_id, aa.name FROM accounting_account AS aa WHERE aa.code LIKE '{code}%' ORDER BY aa.code"


def account_subtree(code: str, rows) -> tuple[str, ...] | None:
    """La cuenta ``code`` y todas sus descendientes por ``parent_id`` (como el Libro Mayor del ERP), o ``None`` si la
    cuenta no existe. Un movimiento está en UNA sola cuenta: sumar el subárbol no duplica importes."""
    by_id = {r["id"]: r for r in rows}
    root = next((r for r in rows if str(r["code"]) == code), None)
    if root is None:
        return None
    children: dict[object, list] = {}
    for r in rows:
        if r.get("parent_id") is not None:
            children.setdefault(r["parent_id"], []).append(r["id"])
    out, queue = [], [root["id"]]
    while queue:
        current = queue.pop()
        out.append(str(by_id[current]["code"]))
        queue.extend(children.get(current, []))
    return tuple(sorted(set(out)))



def account_total_sql(prefix: str, period: Period, codes: tuple[str, ...] = ()) -> str:
    """``AI_ROBUST=metricas``: el saldo neto de un elemento o cuenta en UNA cifra, con la convención del ERP (naturaleza
    del elemento: deudora = debe − haber; acreedora = haber − debe) y las mismas reglas que ``compute_account_group``
    (asientos registrados, sin la cabecera de un dígito). Sirve para verificar la cifra calculada en Python."""
    accounts = _accounts_filter(prefix, codes)
    debit, credit = "COALESCE(SUM(jed.debit), 0)", "COALESCE(SUM(jed.credit), 0)"
    signed = f"{credit} - {debit}" if ELEMENT_NATURE.get(prefix[:1], "deudora") == "acreedora" else f"{debit} - {credit}"
    return (f"SELECT {signed} AS saldo FROM journal_entry_detail AS jed JOIN journal_entry AS je ON je.id = jed.entry_id "
            f"JOIN accounting_account AS aa ON aa.id = jed.account_id WHERE je.status = TRUE AND {_date_range(period)} "
            f"AND {accounts} AND aa.code <> '{prefix[:1]}'")  # sin la cabecera de un dígito (isDetailAccount)


# --------------------------------------------------------------------------- cálculo

_EXPECTED_TYPES: dict[str, tuple[str, ...]] = {
    "1": ("activo",), "2": ("activo",), "3": ("activo",), "4": ("pasivo",), "5": ("patrimonio",),
    "6": ("gasto", "costo"), "7": ("ingreso",), "8": ("gasto", "costo", "ingreso"), "9": ("gasto", "costo"),
}


def type_inconsistencies(accounts: Sequence[AccountBalance]) -> list[str]:
    """Cuentas cuyo ``type`` no corresponde a su elemento PCGE (el ERP las clasifica por código)."""
    out = []
    for b in accounts:
        expected = _EXPECTED_TYPES.get(b.code[:1], ())
        if b.type and expected and normalize(b.type) not in expected:
            out.append(f"{b.code} «{b.name[:40]}» tiene tipo {b.type} pero por su código pertenece al elemento "
                       f"{b.code[:1]}; se clasificó por código, como el ERP.")
    return out


@dataclass(frozen=True)
class MetricOutcome:
    """Resultado de una métrica para el pipeline (cifras, etiquetas y trazabilidad del cálculo)."""

    result: FinanceResult
    titulo: str
    formula: str
    limitations: tuple[str, ...] = ()
    explained: tuple[str, ...] = ()  # marcadores que recibe el explicador
    breakdown: tuple[str, ...] = field(default_factory=tuple)


def _value(statement: IncomeStatement, key: str) -> Decimal:
    if key.startswith("line:"):
        return statement.lines.get(key[5:], Decimal("0"))
    return getattr(statement, key)


def compute_metric(metric: Metric, rows: Sequence[dict], period_label: str) -> MetricOutcome:
    """Cifras de una métrica del Estado de Resultados a partir de las filas por cuenta."""
    accounts = balances_from_rows(rows)
    statement = income_statement(accounts)
    figures: list[Figure] = []
    labels: dict[str, str] = {}
    meanings: dict[str, str] = {}
    limitations = list(metric.notes)
    marker = 1
    if metric.ratio is not None:
        num, den = (_value(statement, k) for k in metric.ratio)
        if den == 0:
            limitations.insert(0, "Los ingresos operativos del período son 0: el margen no es calculable (división entre cero).")
        else:
            pct = round2(num / den * 100)
            figures.append(Figure(marcador="c1", valor=pct, unidad="%", origen="motor"))
            labels["c1"] = f"{metric.titulo} (%)"[:80]
            meanings["c1"] = f"{metric.titulo.lower()} en porcentaje"
            marker = 2
    for component in metric.components:
        m = f"c{marker}"
        figures.append(Figure(marcador=m, valor=_value(statement, component.key), unidad="PEN", origen="motor"))
        labels[m] = component.label[:80]
        value = _value(statement, component.key)
        # El signo de un resultado se dice en palabras (no es una cifra): "utilidad bruta" negativa es una pérdida.
        meanings[m] = (f"{component.meaning}; en este período es una pérdida (valor negativo)"
                       if value < 0 and component.key in _RESULT_KEYS else component.meaning)
        marker += 1
    primary_count = len(figures) if metric.explain_all else (2 if metric.ratio else 1)
    primary = tuple(f.marcador for f in figures[: min(primary_count, 4)])
    breakdown = tuple(f"{b.code} {b.name[:40]}: debe {b.debit} / haber {b.credit}" for b in statement.accounts)
    limitations += type_inconsistencies(statement.accounts)
    if not statement.accounts:
        limitations.insert(0, "No hubo movimientos registrados en las cuentas del Estado de Resultados en el período.")
    return MetricOutcome(
        result=FinanceResult(figures=tuple(figures), labels=labels, primary=primary,
                             meanings={k: v for k, v in meanings.items() if k in primary}, no_data=False),
        titulo=metric.titulo, formula=metric.formula, limitations=tuple(limitations), explained=primary,
        breakdown=breakdown,
    )


def compute_account_group(ref: AccountRef, rows: Sequence[dict]) -> MetricOutcome:
    """Totales de un elemento (cabecera de un dígito excluida) o de una cuenta con sus subcuentas."""
    all_accounts = balances_from_rows(rows)
    header = [b for b in all_accounts if not is_detail_account(b.code)]
    accounts = [b for b in all_accounts if is_detail_account(b.code)]
    element = ref.element
    nature = ELEMENT_NATURE.get(element, "deudora")
    debit = round2(sum((b.debit for b in accounts), Decimal("0")))
    credit = round2(sum((b.credit for b in accounts), Decimal("0")))
    net = round2(credit - debit if nature == "acreedora" else debit - credit)
    side = "haber − debe" if nature == "acreedora" else "debe − haber"
    scope = (f"elemento {element} ({ELEMENTS.get(element, '')})" if ref.scope == "elemento"
             else f"cuenta {ref.prefix} sin divisionarias" if ref.scope == "directa"
             else f"cuenta {ref.prefix} y divisionarias" if ref.codes else f"cuenta {ref.prefix} y subcuentas")
    figures = [
        Figure(marcador="c1", valor=net, unidad="PEN", origen="motor"),
        Figure(marcador="c2", valor=debit, unidad="PEN", origen="motor"),
        Figure(marcador="c3", valor=credit, unidad="PEN", origen="motor"),
    ]
    labels = {"c1": f"Saldo neto del {scope} ({side})"[:80], "c2": "Total del debe", "c3": "Total del haber"}
    is_income = element == "7"
    meanings = {
        "c1": "ingresos netos del grupo de cuentas (abonos menos cargos)" if is_income else
              f"saldo neto del grupo de cuentas según su naturaleza {nature}",
        "c2": "total de cargos (debe)",
        "c3": "total de abonos (haber)",
    }
    for i, b in enumerate(accounts[:MAX_ACCOUNT_FIGURES], start=4):
        own_nature = nature_of(b.code) or nature
        figures.append(Figure(marcador=f"c{i}", valor=round2(b.balance(own_nature)), unidad="PEN", origen="motor"))
        rule = "haber − debe" if own_nature == "acreedora" else "debe − haber"
        labels[f"c{i}"] = f"{b.code} {b.name}"[: 80 - len(rule) - 3] + f" ({rule})"
    limitations: list[str] = []
    if len(accounts) > MAX_ACCOUNT_FIGURES:
        limitations.append(f"Se detallan {MAX_ACCOUNT_FIGURES} de {len(accounts)} cuentas; los totales usan todas.")
    if header:
        limitations.append(f"La cabecera del elemento {element} tiene movimientos directos (debe {header[0].debit}, "
                           f"haber {header[0].credit}); no se suman, como en el Estado de Resultados del ERP.")
    contra = [b.code for b in accounts if b.code.startswith(("709", "74")) and element == "7"]
    if contra:
        limitations.append("Incluye cuentas correctoras de naturaleza deudora (" + ", ".join(contra[:4]) +
                           ") que restan de los ingresos.")
    limitations += type_inconsistencies(accounts)
    if ref.scope == "cuenta" and any(b.code == ref.prefix for b in accounts) and any(len(b.code) > len(ref.prefix) for b in accounts):
        limitations.append(f"La cuenta {ref.prefix} y sus subcuentas tienen movimientos propios; ambos se suman.")
    if ref.scope == "directa":
        limitations.append(f"Solo los movimientos registrados directamente en la cuenta {ref.prefix}; no incluye sus divisionarias.")
    elif ref.codes and len(ref.codes) > 1:
        limitations.append(f"Saldo consolidado: la cuenta {ref.prefix} y sus divisionarias del plan de cuentas del ERP "
                           f"({', '.join(c for c in ref.codes if c != ref.prefix)[:120]}), como en el Libro Mayor.")
    text_label = (f"el elemento {element} ({ELEMENTS.get(element, '')})" if ref.scope == "elemento"
                  else f"la cuenta {ref.prefix}, sin sus divisionarias" if ref.scope == "directa"
                  else f"la cuenta {ref.prefix} y sus divisionarias" if ref.codes else f"la cuenta {ref.prefix} y sus subcuentas")
    titulo = "Ingresos de un elemento del plan contable" if is_income and ref.scope == "elemento" else \
        "Movimientos de un grupo de cuentas contables"
    result = FinanceResult(
        figures=tuple(figures), labels=labels, primary=("c1", "c2", "c3"),
        meanings={**meanings, "e1": "nombre del grupo de cuentas consultado, con artículo"},
        text_labels={"e1": text_label}, no_data=not all_accounts,
    )
    formula = (f"Saldo neto = Σ {side} de la cuenta {ref.prefix} (solo sus movimientos directos; asientos registrados)"
               if ref.scope == "directa" else
               f"Saldo neto = Σ {side} de la cuenta {ref.prefix} y sus divisionarias del catálogo (asientos registrados)"
               if ref.codes else f"Saldo neto = Σ {side} de las cuentas que empiezan por {ref.prefix} (asientos registrados)")
    return MetricOutcome(result=result, titulo=titulo, formula=formula, limitations=tuple(limitations),
                         explained=("c1", "c2", "c3"),
                         breakdown=tuple(f"{b.code} {b.name[:40]}: debe {b.debit} / haber {b.credit}" for b in accounts))


def line_prefixes() -> dict[str, str]:
    return dict(LINE_PREFIXES)
