"""Robustez semántica del SQL de la ruta libre (``AI_ROBUST``): que la consulta conserve su significado cuando la base
cambia (entidades con el mismo nombre, otros estados, filas nuevas), no solo con los datos actuales.

Reglas generales, derivadas del esquema y de las reglas verificadas del ERP (``knowledge/business_rules_v2.json``);
ninguna sale de un SQL de referencia:

- ``claves`` (identificación inequívoca de entidades): un ``GROUP BY`` por una columna descriptiva (nombre, razón
  social, número) de una tabla DIMENSIÓN unida por su clave (``dim.id = hecho.fk``) agrupa por el nombre, que no es
  único: dos entidades distintas con el mismo nombre se fusionarían. Se añade ``dim.id`` al ``GROUP BY`` (las columnas
  de salida no cambian).
- ``estados`` (definiciones del ERP): la facturación es de comprobantes emitidos (``sales_invoice.status = 'Issued'``),
  las compras con comprobante son las activas (``purchase_invoice.active = TRUE``), los gastos sin comprobante excluyen
  los anulados (``informal_purchase.annulled = FALSE``) y los importes de pedidos excluyen los cancelados
  (``sales_order.status <> 'Cancelled'`` cuando se suman ``order_item.subtotal``/``quantity``). Se añaden solo si la
  consulta no filtra ya esa columna y la pregunta no trata de otro estado (anulados, cancelados, inactivos…). En una
  tabla de un ``LEFT JOIN`` la condición va en el ``ON`` (en el ``WHERE`` anularía el JOIN externo).
- ``pedidos`` (definiciones de negocio aprobadas, 2026-11-30): sobre ``sales_order`` se distingue lo que pide la
  pregunta (:func:`order_state_intent`): **ventas realizadas** = pedidos ``Closed`` (cobrados y con comprobante),
  **pedidos pendientes** = ni ``Closed`` ni ``Cancelled`` y **pedidos registrados** (importes) = sin ``Cancelled``.
  A diferencia de ``estados``, un filtro de estado del pedido que contradiga esa definición se **sustituye** (el
  modelo había escrito ``<> 'Cancelled'`` para «importe vendido»). Si la pregunta nombra otro estado (cancelados,
  por estado…), no se toca.
- ``inventario``: :data:`INVENTORY_RE` reconoce preguntas sobre movimientos de inventario (salidas, entradas, kardex);
  :func:`inventory_reason` da el ``movement_type`` que nombra la pregunta. Las usa el orquestador para no responder
  una pregunta de inventario con una familia de ventas de platos.
- ``pronosticos``: :data:`FORECAST_RE` reconoce peticiones de predicción; Modelo R no tiene una metodología predictiva
  verificada y no presenta estimaciones futuras.
- ``periodos``: :func:`period_problem` comprueba que las fechas del SQL no salgan del período del plan.

Todo SQL resultante vuelve a pasar por el SQL Validator; nada se ejecuta aquí.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError


@dataclass(frozen=True)
class Canonical:
    table: str
    column: str
    build: str  # condición con {a} = alias
    rule: str  # regla del ERP de la que sale
    needs_sum_of: tuple[str, ...] = ()  # solo si se suma alguna de estas columnas (de la tabla indicada)
    sum_table: str = ""


CANONICAL: tuple[Canonical, ...] = (
    Canonical("sales_invoice", "status", "{a}.status = 'Issued'", "ventas_facturacion: status 'Issued'"),
    Canonical("purchase_invoice", "active", "{a}.active = TRUE", "compras_facturadas: active = TRUE"),
    Canonical("informal_purchase", "annulled", "{a}.annulled = FALSE", "gastos_operativos: annulled = FALSE"),
    Canonical("sales_order", "status", "{a}.status <> 'Cancelled'", "pedidos_importes: sin pedidos Cancelled",
              needs_sum_of=("subtotal", "quantity"), sum_table="order_item"),
)
CANONICAL_COLUMNS = frozenset((c.table, c.column) for c in CANONICAL)
# ``AI_ROBUST=pedidos``: estado del pedido según lo que se pregunta (verificado en app/api/sales/route.ts: cobrar un
# pedido emite el comprobante 'Issued', registra los pagos y lo pasa a 'Closed'; app/api/orders/route.ts: los pedidos
# activos son los que no están 'Closed' ni 'Cancelled').
ORDER_STATE_CONDITIONS: dict[str, str] = {
    "realizadas": "{a}.status = 'Closed'",
    "pendientes": "{a}.status NOT IN ('Closed', 'Cancelled')",
    "registrados": "{a}.status <> 'Cancelled'",
}
ORDER_STATE_RULES: dict[str, str] = {
    "realizadas": "ventas_realizadas: pedidos 'Closed'",
    "pendientes": "pedidos_pendientes: ni 'Closed' ni 'Cancelled'",
    "registrados": "pedidos_importes: sin pedidos 'Cancelled'",
}
# La pregunta trata de otro estado: no se impone la definición por defecto.
OTHER_STATE_RE = re.compile(
    r"anulad|cancelad|inactiv|eliminad|de\s+baja|todos\s+los\s+estados|cualquier\s+estado|por\s+estado|cada\s+estado|"
    r"estado\s+de|annul|cancel|inactive|any\s+status|all\s+status|by\s+status|per\s+status|each\s+status|deleted",
    re.IGNORECASE)
_PENDING_RE = re.compile(
    r"pendientes?|abiert[oa]s|en\s+curso|en\s+proceso|en\s+preparaci[oó]n|sin\s+cobrar|por\s+cobrar|no\s+cobrad|sin\s+cerrar|"
    r"no\s+cerrad|todav[ií]a\s+no|a[uú]n\s+no|\bactiv[oa]s\b", re.IGNORECASE)
_SOLD_RE = re.compile(
    r"\bvend(?:id[oa]s?|i[oó]|ieron|imos|emos|en|e|er|o)\b|\bventas?\b|realizad[oa]s|concretad[oa]s|\bcerrad[oa]s?\b|"
    r"\bcobrad[oa]s?\b", re.IGNORECASE)
_ORDERS_RE = re.compile(r"\bpedid[oa]s?\b|\bcomandas?\b", re.IGNORECASE)


def order_state_intent(question: str) -> str | None:
    """``realizadas`` / ``pendientes`` / ``registrados`` según la pregunta (en español), o ``None`` si nombra otro estado
    (cancelados, por estado…) o no habla de ventas ni de pedidos. Pendiente tiene prioridad: «ventas pendientes de
    cobro» son pedidos abiertos, no ventas realizadas."""
    if not question or OTHER_STATE_RE.search(question):
        return None
    if _PENDING_RE.search(question):
        return "pendientes"
    if _SOLD_RE.search(question):
        return "realizadas"
    if _ORDERS_RE.search(question):
        return "registrados"
    return None


# ``AI_ROBUST=inventario``: movimientos de inventario (kardex), distintos de las unidades vendidas en pedidos.
# Solo palabras de MOVIMIENTO (salidas, entradas, kardex): «stock» o «existencias» a secas son el saldo actual.
INVENTORY_RE = re.compile(
    r"\bsal(?:ida|idas|ieron|i[oó])\b|\bentrad[ao]s?\s+(?:al|de|en)\s+(?:inventario|almac[eé]n|stock)|"
    r"\bingres(?:aron|[oó])\s+(?:al|en\s+el)\s+(?:inventario|almac[eé]n)|\bkardex\b|"
    r"\bmovimientos?\s+de\s+(?:inventario|stock|almac[eé]n|existencias)", re.IGNORECASE)
_INVENTORY_REASONS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bvent|\bvend", re.IGNORECASE), "Sale"),
    (re.compile(r"\bmermas?\b|p[eé]rdidas?|desperdicio|vencid", re.IGNORECASE), "Shrinkage"),
    (re.compile(r"transformaci|producci|consum", re.IGNORECASE), "TransformationOut"),
    (re.compile(r"\bajustes?\b", re.IGNORECASE), "Adjustment"),
    (re.compile(r"\bcompras?\b|comprad", re.IGNORECASE), "Purchase"),
)


def inventory_reason(question: str) -> str | None:
    """``movement_type`` del kardex que nombra la pregunta (venta, merma, transformación, ajuste, compra), o ``None``."""
    for pattern, value in _INVENTORY_REASONS:
        if pattern.search(question or ""):
            return value
    return None


# ``AI_ROBUST=pronosticos``: peticiones de predicción (no de datos históricos ni de vencimientos ya registrados).
FORECAST_RE = re.compile(
    r"pron[oó]stic|predic|proyecci[oó]n\s+de\s+(?:las\s+)?(?:ventas|ingresos|compras|gastos|utilidad|demanda)|"
    r"\b(?:vamos|van|va)\s+a\s+(?:vender|ganar|facturar|comprar|gastar|cobrar|perder)|"
    r"\b(?:vender|ganar|facturar|comprar|gastar|cobrar|perder)(?:[eé]mos|[aá]n?|[eé])\b|"
    r"\bse\s+(?:vender|facturar|comprar|ganar)[aá]n?\b|\bcu[aá]nto\s+(?:se\s+)?(?:vender|ganar|facturar)[aá]|"
    r"\bestim(?:a|ar|aci[oó]n|ado)\b[^?]*\b(?:pr[oó]xim|siguiente|futur|que\s+viene)", re.IGNORECASE)


def is_forecast_request(question: str) -> bool:
    return bool(FORECAST_RE.search(question or ""))


_DESCRIPTIVE_RE = re.compile(r"^(name|business_name|number|code|description|title|label)$|_name$")


def _parse(sql: str):
    try:
        return sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return None


def _sources(select: exp.Select) -> list[tuple[str, str, exp.Join | None]]:
    """``(tabla, alias, join)`` de las tablas leídas DIRECTAMENTE por este SELECT (FROM y JOIN)."""
    out = []
    source = select.args.get("from_") or select.args.get("from")
    if source is not None and isinstance(source.this, exp.Table):
        out.append((source.this.name, source.this.alias_or_name, None))
    for join in select.args.get("joins") or []:
        if isinstance(join.this, exp.Table):
            out.append((join.this.name, join.this.alias_or_name, join))
    return out


def _filters_column(select: exp.Select, alias: str, column: str, join: exp.Join | None) -> bool:
    places = [select.args.get("where")]
    if join is not None:
        places.append(join.args.get("on"))
    for place in places:
        if place is None:
            continue
        for col in place.find_all(exp.Column):
            if col.name == column and (col.table in (alias, "") or not col.table):
                return True
    return False


def _status_predicates(select: exp.Select, alias: str, join: exp.Join | None) -> list[exp.Expression]:
    """Comparaciones del estado del pedido (``alias.status``) en el WHERE o en el ON: =, <>, IN y NOT IN."""
    out = []
    for place in (select.args.get("where"), join.args.get("on") if join is not None else None):
        if place is None:
            continue
        for node in list(place.find_all(exp.EQ, exp.NEQ, exp.In)):
            col = node.this
            if isinstance(col, exp.Column) and col.name == "status" and col.table in (alias, ""):
                out.append(node.parent if isinstance(node.parent, exp.Not) else node)
    return out


def _reads_orders(select: exp.Select, aliases: dict[str, str]) -> bool:
    """Agrega importes o cantidades de ``order_item`` o cuenta pedidos."""
    for agg in select.find_all(exp.Sum, exp.Count, exp.Avg):
        cols = list(agg.find_all(exp.Column))
        if isinstance(agg, exp.Count) and (not cols or any(aliases.get(c.table) == "sales_order" for c in cols)):
            return True
        if any(c.name in ("subtotal", "quantity") and aliases.get(c.table) == "order_item" for c in cols):
            return True
    return False


def apply_order_state(sql: str, intent: str | None) -> tuple[str, list[str]]:
    """``AI_ROBUST=pedidos``: el filtro de ``sales_order.status`` que corresponde a ``intent`` (ver
    :data:`ORDER_STATE_CONDITIONS`). Se añade si falta y se SUSTITUYE si el SQL trae otro. ``registrados`` se aplica a
    importes y cantidades de ``order_item`` (la definición aprobada es de importes); ``realizadas`` y ``pendientes``
    también a conteos de pedidos."""
    if intent not in ORDER_STATE_CONDITIONS:
        return sql, []
    tree = _parse(sql)
    if tree is None:
        return sql, []
    applied: list[str] = []
    for select in list(tree.find_all(exp.Select)):
        sources = _sources(select)
        aliases = {a: t for t, a, _j in sources}
        for table, alias, join in sources:
            if table != "sales_order":
                continue
            sums_items = any(c.name in ("subtotal", "quantity") and aliases.get(c.table) == "order_item"
                             for s in select.find_all(exp.Sum, exp.Avg) for c in s.find_all(exp.Column))
            if not (sums_items if intent == "registrados" else _reads_orders(select, aliases)):
                continue
            wanted = sqlglot.condition(ORDER_STATE_CONDITIONS[intent].format(a=alias), dialect="postgres")
            current = _status_predicates(select, alias, join)
            if current and all(p.sql(dialect="postgres") == wanted.sql(dialect="postgres") for p in current):
                continue  # ya es la definición pedida
            if current:
                for node in current:
                    node.replace(wanted.copy())
                applied.append(f"{ORDER_STATE_RULES[intent]} (sustituye un filtro de estado distinto)")
                continue
            side = (join.args.get("side") or "").upper() if join is not None else ""
            if join is not None and side in ("LEFT", "RIGHT", "FULL"):
                join.set("on", exp.and_(join.args.get("on"), wanted) if join.args.get("on") else wanted)
            else:
                where = select.args.get("where")
                select.set("where", exp.Where(this=exp.and_(where.this, wanted) if where is not None else wanted))
            applied.append(ORDER_STATE_RULES[intent])
    return (tree.sql(dialect="postgres"), applied) if applied else (sql, [])


def add_canonical_filters(sql: str, asked: str = "", order_state: str | None = None) -> tuple[str, list[str]]:
    """El SQL con los filtros de estado que exigen las reglas del ERP (ver ``CANONICAL``) y la lista de reglas aplicadas.

    ``order_state`` (``AI_ROBUST=pedidos``): estado del pedido que pide la pregunta; tiene prioridad sobre la regla
    genérica de importes de pedidos (ver :func:`apply_order_state`)."""
    applied: list[str] = []
    if order_state is not None:
        sql, applied = apply_order_state(sql, order_state)
    if OTHER_STATE_RE.search(asked or ""):
        return sql, applied
    tree = _parse(sql)
    if tree is None:
        return sql, applied
    rewritten = False
    for select in list(tree.find_all(exp.Select)):
        sources = _sources(select)
        aliases = {a: t for t, a, _j in sources}
        for table, alias, join in sources:
            for rule in CANONICAL:
                if rule.table != table or _filters_column(select, alias, rule.column, join):
                    continue
                if rule.needs_sum_of:
                    sums = [s for s in select.find_all(exp.Sum)
                            if any(c.name in rule.needs_sum_of and aliases.get(c.table) == rule.sum_table for c in s.find_all(exp.Column))]
                    if not sums:
                        continue
                condition = sqlglot.condition(rule.build.format(a=alias), dialect="postgres")
                side = (join.args.get("side") or "").upper() if join is not None else ""
                if join is not None and side in ("LEFT", "RIGHT", "FULL"):
                    join.set("on", exp.and_(join.args.get("on"), condition) if join.args.get("on") else condition)
                else:
                    where = select.args.get("where")
                    select.set("where", exp.Where(this=exp.and_(where.this, condition) if where is not None else condition))
                applied.append(rule.rule)
                rewritten = True
    return (tree.sql(dialect="postgres"), applied) if rewritten else (sql, applied)


# ``AI_ROBUST=periodos``: fechas del SQL frente al período del plan.
_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def _literal_date(node: exp.Expression):
    from datetime import date

    lit = node.this if isinstance(node, exp.Cast) else node
    if isinstance(node, exp.Cast) or isinstance(lit, exp.Literal):
        value = lit.this if isinstance(lit, exp.Literal) and lit.is_string else None
    else:
        value = None
    if value is None and isinstance(node, (exp.TsOrDsToDate, exp.StrToDate)):
        value = node.this.this if isinstance(node.this, exp.Literal) else None
    match = _ISO_DATE_RE.match(value or "")
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def period_problem(sql: str, desde, hasta) -> str | None:
    """``PERIOD_MISMATCH`` si alguna comparación de fecha del SQL sale del período ``[desde, hasta]`` del plan (p. ej. el
    modelo filtró hasta 2027 cuando el plan y la explicación dicen «noviembre de 2026»)."""
    from datetime import timedelta

    tree = _parse(sql)
    if tree is None:
        return None
    end_exclusive = hasta + timedelta(days=1)
    for cmp in tree.find_all(exp.GT, exp.GTE, exp.LT, exp.LTE, exp.EQ):
        left, right = cmp.this, cmp.expression
        if isinstance(left, exp.Column):
            value = _literal_date(right)
            op = type(cmp)
        elif isinstance(right, exp.Column):
            value = _literal_date(left)
            op = {exp.GT: exp.LT, exp.GTE: exp.LTE, exp.LT: exp.GT, exp.LTE: exp.GTE, exp.EQ: exp.EQ}[type(cmp)]
        else:
            continue
        if value is None:
            continue
        if op in (exp.GT, exp.GTE, exp.EQ) and not desde <= value <= hasta:
            return "PERIOD_MISMATCH"
        if op is exp.LT and not desde < value <= end_exclusive:
            return "PERIOD_MISMATCH"
        if op is exp.LTE and not desde <= value <= hasta:
            return "PERIOD_MISMATCH"
    for between in tree.find_all(exp.Between):
        low, high = _literal_date(between.args["low"]), _literal_date(between.args["high"])
        if (low and not desde <= low <= hasta) or (high and not desde <= high <= end_exclusive):
            return "PERIOD_MISMATCH"
    return None


def add_entity_keys(sql: str) -> tuple[str, list[str]]:
    """``GROUP BY`` por una columna descriptiva de una tabla dimensión (unida por ``dim.id``) → se añade ``dim.id``."""
    tree = _parse(sql)
    if tree is None:
        return sql, []
    added: list[str] = []
    for select in list(tree.find_all(exp.Select)):
        group = select.args.get("group")
        if group is None or select.args.get("distinct"):
            continue
        dimensions = set()
        for _t, alias, join in _sources(select):
            on = join.args.get("on") if join is not None else None
            if on is None:
                continue
            for eq in on.find_all(exp.EQ):
                for side in (eq.this, eq.expression):
                    if isinstance(side, exp.Column) and side.name == "id" and side.table == alias:
                        dimensions.add(alias)
        present = {(c.table, c.name) for c in group.find_all(exp.Column)}
        for col in list(group.find_all(exp.Column)):
            if col.table in dimensions and _DESCRIPTIVE_RE.search(col.name) and (col.table, "id") not in present:
                group.append("expressions", exp.column("id", table=col.table))
                present.add((col.table, "id"))
                added.append(f"{col.table}.id")
    return (tree.sql(dialect="postgres"), added) if added else (sql, [])


# Entidades sin movimientos: "incluso los que no tuvieron", "aunque no tengan", "sin movimientos".
WANTS_ALL_ENTITIES_RE = re.compile(
    r"\b(?:incluso|incluyendo|incluidos?|incluidas?|aunque)\b[^.?]*\bno\b|\bque\s+no\s+(?:tuvieron|tengan|tienen|registraron)\b"
    r"|\bsin\s+(?:movimientos|registros|ventas|cobros|sesiones|compras)\b", re.IGNORECASE)


def has_outer_join(sql: str) -> bool:
    tree = _parse(sql)
    if tree is None:
        return True  # no se puede analizar: no se acusa
    if any((j.args.get("side") or "").upper() in ("LEFT", "RIGHT", "FULL") for j in tree.find_all(exp.Join)):
        return True
    return any(isinstance(n.this, exp.Exists) for n in tree.find_all(exp.Not)) or tree.find(exp.Exists) is not None


# ``empates``: la pregunta pide explícitamente todos los empatados ("si empatan", "el plato o los platos").
TIES_RE = re.compile(r"empat|\b(?:o|y)\s+(?:los|las)\s+\w+\s+(?:con|que)\b|\bel\s+\w+\s+o\s+(?:los|las)\s+\w+|\bplato\s+o\s+platos\b"
                     r"|\bproveedor\s+o\s+proveedores\b|\bmedio\s+o\s+medios\b|\btodos\s+los\s+que\s+(?:tuvieron|alcanzaron)", re.IGNORECASE)


def include_ties(sql: str) -> tuple[str, bool]:
    """``SELECT … GROUP BY … ORDER BY <métrica> DESC LIMIT 1`` → todos los grupos que alcanzan el máximo (un LIMIT 1
    elegiría uno al azar entre los empatados). Solo con una métrica agregada con alias y sin DISTINCT."""
    tree = _parse(sql)
    if not isinstance(tree, exp.Select) or tree.args.get("distinct") or not tree.args.get("group"):
        return sql, False
    limit, order = tree.args.get("limit"), tree.args.get("order")
    if limit is None or order is None or limit.expression.sql() != "1" or len(order.expressions) != 1:
        return sql, False
    item = order.expressions[0]
    if not item.args.get("desc"):
        return sql, False
    names = [p.alias_or_name for p in tree.expressions]
    target = item.this
    metric = target.name if isinstance(target, exp.Column) and target.name in names else None
    if metric is None:
        for p in tree.expressions:  # ORDER BY SUM(x) DESC con la misma expresión proyectada
            if isinstance(p, exp.Alias) and p.this == target:
                metric = p.alias
    if metric is None or not all(names) or len(set(names)) != len(names):
        return sql, False
    inner = tree.copy()
    inner.set("order", None)
    inner.set("limit", None)
    cols = ", ".join(f'"t"."{n}"' for n in names)
    out = (f'WITH "t" AS ({inner.sql(dialect="postgres")}) SELECT {cols} FROM "t" '
           f'WHERE "t"."{metric}" = (SELECT MAX("m"."{metric}") FROM "t" AS "m")')
    return out, True
