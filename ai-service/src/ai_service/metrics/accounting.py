"""Reglas contables del ERP replicadas en Python (fuente única para el chatbot).

Fuente verificada (no se inventan reglas):

- ``lib/accounting/income-statement.ts`` (Estado de Resultados por función, PCGE 2019):
  ``isDetailAccount`` (código de 2 o más dígitos), ``natureOf`` (7 acreedora; 6, 8 y 9 deudoras),
  ``lineOf`` (clasificación por PREFIJO de código, nunca por el campo ``type``) y las fórmulas de
  ``computeIncomeStatement``.
- ``lib/services/income-statement.service.ts``: solo asientos registrados (``journal_entry.status``),
  cuentas activas y ``entry_date`` dentro del rango (ambos extremos incluidos).
- PCGE 2019 (MEF): elementos 1-9 y su naturaleza para las consultas por elemento o cuenta que no son
  del Estado de Resultados (1, 2, 3 deudoras: activo; 4 y 5 acreedoras: pasivo y patrimonio).

Decisión del equipo (2026-11-25): la definición canónica de ingresos, costos y utilidad es la del
Estado de Resultados (por prefijo), no la del Dashboard (por ``type``).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from ai_service.finance.money import round2, to_decimal

Nature = Literal["deudora", "acreedora"]

# PCGE 2019: denominación de cada elemento (primer dígito del código).
ELEMENTS: dict[str, str] = {
    "1": "Activo disponible y exigible",
    "2": "Activo realizable",
    "3": "Activo inmovilizado",
    "4": "Pasivo",
    "5": "Patrimonio",
    "6": "Gastos por naturaleza",
    "7": "Ingresos",
    "8": "Saldos intermediarios de gestión y determinación de resultados",
    "9": "Contabilidad analítica de explotación",
}
# Naturaleza del saldo por elemento. 6-9 exactamente como ``natureOf`` del ERP; 1-5 según el PCGE.
ELEMENT_NATURE: dict[str, Nature] = {
    "1": "deudora", "2": "deudora", "3": "deudora", "4": "acreedora", "5": "acreedora",
    "6": "deudora", "7": "acreedora", "8": "deudora", "9": "deudora",
}
# Subcuentas que dentro de un elemento tienen naturaleza contraria (no todo el elemento se trata igual):
# 709 devoluciones sobre ventas y 74 descuentos concedidos restan de los ingresos (``lineOf`` del ERP).
CONTRA_PREFIXES: dict[str, Nature] = {"709": "deudora", "74": "deudora"}

# Líneas del Estado de Resultados (``lineOf``), en el MISMO orden de evaluación que el ERP.
_LINES: tuple[tuple[str, str], ...] = (
    ("709", "devoluciones"),
    ("70", "ingresos_ordinarios"),
    ("74", "descuentos"),
    ("776", "diferencia_cambio_ingreso"),
    ("77", "ingresos_financieros"),
    ("75", "otros_ingresos"),
    ("76", "otros_ingresos"),
    ("69", "costo_ventas"),
    ("676", "diferencia_cambio_gasto"),
    ("67", "gastos_financieros"),
    ("65", "otros_gastos"),
    ("66", "otros_gastos"),
    ("94", "gastos_administracion"),
    ("95", "gastos_distribucion"),
    ("88", "impuesto_renta"),
)
_LINE_NATURE: dict[str, Nature] = {
    "devoluciones": "deudora", "ingresos_ordinarios": "acreedora", "descuentos": "deudora",
    "diferencia_cambio_ingreso": "acreedora", "ingresos_financieros": "acreedora", "otros_ingresos": "acreedora",
    "costo_ventas": "deudora", "diferencia_cambio_gasto": "deudora", "gastos_financieros": "deudora",
    "otros_gastos": "deudora", "gastos_administracion": "deudora", "gastos_distribucion": "deudora",
    "impuesto_renta": "deudora",
}
# Prefijos que contiene cada línea (para el detalle "de dónde sale la cifra").
LINE_PREFIXES: dict[str, str] = {
    "ingresos_ordinarios": "70 (excepto 709)", "devoluciones": "709", "descuentos": "74",
    "costo_ventas": "69", "gastos_administracion": "94", "gastos_distribucion": "95",
    "otros_ingresos": "75, 76", "otros_gastos": "65, 66", "ingresos_financieros": "77 (excepto 776)",
    "gastos_financieros": "67 (excepto 676)", "diferencia_cambio_ingreso": "776",
    "diferencia_cambio_gasto": "676", "impuesto_renta": "88",
}


def is_detail_account(code: str) -> bool:
    """``isDetailAccount`` del ERP: excluye la cabecera de elemento (un dígito)."""
    return len(code) >= 2


def nature_of(code: str) -> Nature | None:
    """Naturaleza de una cuenta: subcuenta correctora (709, 74) o la de su elemento."""
    for prefix, nature in CONTRA_PREFIXES.items():
        if code.startswith(prefix):
            return nature
    return ELEMENT_NATURE.get(code[:1])


def line_of(code: str) -> str | None:
    """``lineOf`` del ERP: línea del Estado de Resultados por prefijo, o ``None`` ("otra")."""
    for prefix, line in _LINES:
        if code.startswith(prefix):
            return line
    return None


@dataclass(frozen=True)
class AccountBalance:
    code: str
    name: str
    type: str
    debit: Decimal
    credit: Decimal

    def balance(self, nature: Nature | None = None) -> Decimal:
        """Saldo según la naturaleza (acreedora: haber − debe; deudora: debe − haber)."""
        nature = nature or nature_of(self.code) or "deudora"
        return self.credit - self.debit if nature == "acreedora" else self.debit - self.credit


def balances_from_rows(rows: Iterable[dict]) -> list[AccountBalance]:
    """Filas ``account_code, account_name, account_type, total_debit, total_credit`` (NULL → 0)."""
    out: list[AccountBalance] = []
    for row in rows:
        code = str(row.get("account_code") or "").strip()
        if not code:
            continue
        out.append(AccountBalance(
            code=code,
            name=str(row.get("account_name") or "").strip(),
            type=str(row.get("account_type") or "").strip(),
            debit=to_decimal(row.get("total_debit") if row.get("total_debit") is not None else "0"),
            credit=to_decimal(row.get("total_credit") if row.get("total_credit") is not None else "0"),
        ))
    return out


@dataclass(frozen=True)
class IncomeStatement:
    """Resultado de ``computeIncomeStatement`` del ERP (mismas fórmulas, ``Decimal`` y ROUND_HALF_UP)."""

    lines: dict[str, Decimal]
    ordinary_income: Decimal
    operating_income: Decimal
    cost_of_sales: Decimal
    gross_profit: Decimal
    operating_expenses: Decimal
    operating_profit: Decimal
    other_net: Decimal
    exchange_net: Decimal
    financial_income: Decimal
    financial_expenses: Decimal
    result_before_taxes: Decimal
    income_tax: Decimal
    net_profit: Decimal
    accounts: tuple[AccountBalance, ...]

    def value(self, key: str) -> Decimal:
        return getattr(self, key) if hasattr(self, key) and key not in ("lines", "accounts") else self.lines.get(key, Decimal("0"))


def income_statement(balances: Iterable[AccountBalance]) -> IncomeStatement:
    acc: dict[str, list[Decimal]] = {}
    used: list[AccountBalance] = []
    for b in balances:
        if not is_detail_account(b.code):
            continue
        line = line_of(b.code)
        if line is None:
            continue
        entry = acc.setdefault(line, [Decimal("0"), Decimal("0")])
        entry[0] += b.debit
        entry[1] += b.credit
        used.append(b)

    def settle(line: str) -> Decimal:
        debit, credit = acc.get(line, [Decimal("0"), Decimal("0")])
        return credit - debit if _LINE_NATURE[line] == "acreedora" else debit - credit

    lines = {line: round2(settle(line)) for line in _LINE_NATURE}
    ordinary = settle("ingresos_ordinarios") - settle("devoluciones") - settle("descuentos")
    operating_income = round2(ordinary)  # "subarriendo y otros ingresos" = 0 en el ERP
    cost = round2(settle("costo_ventas"))
    gross = round2(operating_income - cost)
    opex = round2(round2(settle("gastos_distribucion")) + round2(settle("gastos_administracion")))
    op_profit = round2(gross - opex)
    other = round2(round2(settle("otros_ingresos")) - round2(settle("otros_gastos")))
    exchange = round2(settle("diferencia_cambio_ingreso") - settle("diferencia_cambio_gasto"))
    fin_in = round2(settle("ingresos_financieros"))
    fin_out = round2(settle("gastos_financieros"))
    before = round2(op_profit + other + exchange + fin_in - fin_out)
    tax = round2(settle("impuesto_renta"))
    return IncomeStatement(
        lines=lines, ordinary_income=round2(ordinary), operating_income=operating_income, cost_of_sales=cost,
        gross_profit=gross, operating_expenses=opex, operating_profit=op_profit, other_net=other,
        exchange_net=exchange, financial_income=fin_in, financial_expenses=fin_out, result_before_taxes=before,
        income_tax=tax, net_profit=round2(before - tax), accounts=tuple(sorted(used, key=lambda b: b.code)),
    )


# --------------------------------------------------------------------------- referencias a cuentas

AccountScope = Literal["elemento", "cuenta", "directa"]
# ``AI_ROBUST=jerarquia``: la pregunta pide solo los movimientos registrados en la propia cuenta (sin divisionarias).
_DIRECT_ONLY_RE = re.compile(
    r"directamente|exclusivamente|[uú]nicamente\s+(?:en\s+)?(?:la\s+)?cuenta|\bsolo\s+(?:en\s+)?(?:la\s+)?cuenta\s+\d|"
    r"sin\s+(?:sus\s+|las\s+|incluir\s+(?:sus\s+|las\s+)?)?(?:divisionarias|subcuentas)|movimientos\s+propios|propi[oa]s?\s+de\s+la\s+cuenta",
    re.IGNORECASE)
_ACCOUNT_REF_RE = re.compile(
    r"\b(?P<word>elemento|clase|cuentas?|subcuentas?|divisionarias?)\s+"
    r"(?:(?:n[°ºo]\.?|n[uú]mero|nro\.?|num\.?|c[oó]digo)\s*)?(?P<code>\d{1,10})\b",
    re.IGNORECASE,
)
# ``AI_INTEGRAL=cuentas``: además admite un calificativo entre la palabra y el código, como se escribe en el
# PCGE y en el propio ERP ("elemento contable 2", "cuenta contable 70", "clase 7 del plan contable" ya entraba).
_ACCOUNT_REF_EXT_RE = re.compile(
    r"\b(?P<word>elemento|clase|cuentas?|subcuentas?|divisionarias?)\s+"
    r"(?:contables?\s+|del\s+(?:pcge|plan\s+(?:contable|de\s+cuentas))\s+)?"
    r"(?:(?:n[°ºo]\.?|n[uú]mero|nro\.?|num\.?|c[oó]digo)\s*)?(?P<code>\d{1,10})\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class AccountRef:
    """Referencia a una parte del plan de cuentas, resuelta sin modelos.

    - ``elemento``: un dígito ("cuenta 7", "elemento 7", "clase 7") → todas las cuentas cuyo código
      empieza por ese dígito, excepto la cabecera de un dígito (como ``isDetailAccount``).
    - ``cuenta``: dos dígitos ("cuenta 70") → la cuenta y sus subcuentas/divisionarias por prefijo (701,
      7011…), que es la jerarquía del PCGE; el ERP guarda el padre de 701 como "7", no "70".
    - ``AI_ROBUST=jerarquia`` (3 o más dígitos): ``cuenta`` = la cuenta y sus descendientes en el árbol del catálogo
      (``parent_id``), como el Libro Mayor del ERP (``app/api/general-ledger``); ``directa`` = solo los movimientos
      registrados en la propia cuenta. ``codes`` son las cuentas incluidas, resueltas en el orquestador.
    """

    scope: AccountScope
    prefix: str
    literal: str
    codes: tuple[str, ...] = ()

    @property
    def element(self) -> str:
        return self.prefix[:1]


def parse_account_ref(message: str, max_digits: int = 2, extended: bool = False) -> AccountRef | None:
    """Referencia explícita a un elemento o a una cuenta de hasta ``max_digits`` dígitos, o ``None``.

    Las cuentas de 3 o más dígitos siguen la ruta de saldo de cuenta existente (código exacto)."""
    match = (_ACCOUNT_REF_EXT_RE if extended else _ACCOUNT_REF_RE).search(message)
    if not match:
        return None
    code = match.group("code")
    if len(code) > max_digits or code[0] == "0":
        return None
    word = match.group("word").lower()
    scope: AccountScope = "elemento" if len(code) == 1 or word in ("elemento", "clase") else "cuenta"
    if scope == "cuenta" and max_digits > 2 and _DIRECT_ONLY_RE.search(message):
        scope = "directa"
    if scope == "elemento":
        code = code[:1]
    return AccountRef(scope=scope, prefix=code, literal=match.group(0))
