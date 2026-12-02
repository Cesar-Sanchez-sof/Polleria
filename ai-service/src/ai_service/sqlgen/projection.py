"""Proyección determinista de la ruta de familia (``AI_INTEGRAL=proyeccion``).

Las consultas entrenadas devuelven siempre la misma forma: el desglose por su etiqueta (tipo de comprobante,
medio de pago, proveedor…), con el identificador y todas sus métricas. Cuando la pregunta pide otra cosa, la
respuesta tiene las cifras correctas pero columnas de más. Esta capa ajusta la forma **sin volver a generar**:

- **Total sin desglose** ("¿cuál fue el importe total de los comprobantes emitidos en enero?") en una familia
  agrupada → ``SELECT COALESCE(SUM(m), 0) AS m FROM (<sql de la familia>) AS proyeccion``.
- **Columnas no pedidas** → se envuelve el SQL proyectando solo lo pedido:
  - el identificador (``*_id``) cuando la familia ya devuelve un nombre legible;
  - las métricas de otra unidad: importes (PEN) frente a conteos y unidades (N), según la pregunta.

Las reglas salen solo de la pregunta y de los metadatos de la familia (``query_families_v1.json``: ``shape``,
``labels``, ``metrics`` y su unidad), nunca de un SQL de referencia. El SQL envuelto vuelve a pasar por el SQL
Validator y por el Executor de solo lectura: ningún control se omite. Las familias contables (P-4) y las formas
escalares no se tocan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ai_service.sqlgen.families import QueryFamily

_TOTAL_RE = re.compile(r"\b(total|totales|en\s+total|global|en\s+conjunto|sumad[oa]s?)\b", re.IGNORECASE)
# Pide desglose: "por cada…", "por tipo/medio/proveedor…", "cada", "desglose", "según", "agrupado".
_BREAKDOWN_RE = re.compile(
    r"\bpor\s+(cada|tipo|tipos|medio|medios|m[eé]todo|forma|proveedor|proveedores|cliente|clientes|producto|"
    r"productos|plato|platos|mesa|mesas|categor[ií]a|categor[ií]as|d[ií]a|d[ií]as|mes|meses|comprobante|"
    r"comprobantes|usuario|cajero|almac[eé]n|insumo|insumos|estado)\b|\bcada\b|desglos|detall|\bseg[uú]n\b|"
    r"agrupad|\bqu[eé]\s+(productos|platos|proveedores|clientes|medios|tipos)\b|\bcu[aá]les\b",
    re.IGNORECASE,
)
# Conteos o unidades frente a importes.
_COUNT_RE = re.compile(r"\bcu[aá]nt[oa]s\b|\bn[uú]mero\s+de\b|\bcantidad\b|\bunidades\b|\bveces\b", re.IGNORECASE)
# Señal fuerte de importe; los verbos (cobrar, facturar, vender…) solo cuentan si no se pide un conteo
# ("¿cuántos cobros hubo?" es un conteo, "¿cuánto se cobró?" un importe).
_MONEY_RE = re.compile(
    r"\bcu[aá]nto\b(?!\s+(?:veces|unidades))|\bimporte|\bmonto|\bsoles\b|\bS/|\bdinero\b|\bvalor",
    re.IGNORECASE,
)
_MONEY_VERB_RE = re.compile(r"\bfactur|\bcobr|\bpag[oóa]|\bvend|\bcompr|\bgast|\bingres", re.IGNORECASE)
_ID_RE = re.compile(r"(^id$|_id$)")


@dataclass(frozen=True)
class Projection:
    """Ajuste de forma decidido en el plan; se aplica al SQL ya generado."""

    collapse: bool  # total sin desglose
    units: frozenset[str]  # unidades de métrica pedidas ({"PEN"}, {"N"} o ambas)
    reason: str


def decide(message: str, family: QueryFamily, metric: str | None = None) -> Projection | None:
    """Proyección pedida por la pregunta, o ``None`` si la forma de la familia ya es la pedida."""
    if family.contable or family.shape not in ("agrupada", "ranking"):
        return None
    breakdown = bool(_BREAKDOWN_RE.search(message))
    collapse = family.shape == "agrupada" and not breakdown and bool(_TOTAL_RE.search(message))
    family_units = {unit for unit, _label in family.metrics.values()}
    if metric is not None and metric in family.metrics:
        units = frozenset({family.metrics[metric][0]})
    else:
        asked = set()
        counts = bool(_COUNT_RE.search(message))
        if counts:
            asked.add("N")
        if _MONEY_RE.search(message) or (not counts and _MONEY_VERB_RE.search(message)):
            asked.add("PEN")
        units = frozenset(asked & family_units) or frozenset(family_units)
    # Las columnas reales (identificadores, alias) solo se conocen con el SQL: ``apply`` decide si cambia algo.
    return Projection(collapse=collapse, units=units, reason="total sin desglose" if collapse else "columnas pedidas")


# Ruta libre: la pregunta pide expresamente el identificador interno.
ASKS_IDENTIFIER_RE = re.compile(r"\b(id|ids|identificador(?:es)?)\b", re.IGNORECASE)
# Marcador del plan de la ruta libre: quitar identificadores internos no pedidos.
FREE_IDENTIFIERS = Projection(collapse=False, units=frozenset(), reason="sin identificadores internos")


def drop_identifiers(sql: str) -> tuple[str, str | None]:
    """Ruta libre: quita de la proyección exterior las columnas ``id``/``*_id`` cuando el resultado ya trae un nombre
    legible (``p.id AS product_id, p.name …``). El ``GROUP BY`` no cambia (los grupos siguen separados por id); no
    se aplica con ``DISTINCT`` (cambiaría las filas) ni si el ``ORDER BY`` usa la columna."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return sql, None
    if not isinstance(tree, exp.Select) or tree.args.get("distinct") is not None:
        return sql, None
    order = tree.args.get("order")
    ordered = {c.name for c in order.find_all(exp.Column)} if order is not None else set()
    keep, dropped = [], []
    for projection in tree.expressions:
        target = projection.this if isinstance(projection, exp.Alias) else projection
        name = projection.alias_or_name
        if (isinstance(target, exp.Column) and name and _ID_RE.search(name) and _ID_RE.search(target.name)
                and name not in ordered):
            dropped.append(name)
        else:
            keep.append(projection)
    readable = [p for p in keep if isinstance(p.this if isinstance(p, exp.Alias) else p, exp.Column)
                and not _ID_RE.search(p.alias_or_name or "")]
    if not dropped or not readable:
        return sql, None  # sin un nombre legible, el identificador es la única etiqueta: se conserva
    tree.set("expressions", keep)
    return tree.sql(dialect="postgres"), "sin identificadores internos: " + ", ".join(dropped)


def _output_names(select: exp.Select) -> list[str] | None:
    names = []
    for projection in select.expressions:
        if isinstance(projection, exp.Star):
            return None
        name = projection.alias_or_name
        if not name:
            return None
        names.append(name)
    return names


def apply(sql: str, family: QueryFamily, projection: Projection) -> tuple[str, str | None]:
    """SQL con la forma pedida (envolviendo el de la familia) y el motivo; sin cambios si no se puede aplicar."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return sql, None
    if not isinstance(tree, exp.Select):
        return sql, None
    names = _output_names(tree)
    if not names or len(set(names)) != len(names):
        return sql, None
    metric_unit = {}
    for metric, (unit, _label) in family.metrics.items():
        for column in (metric, *family.aliases.get(metric, ())):
            metric_unit[column] = unit
    metrics = [n for n in names if n in metric_unit]
    kept_metrics = [n for n in metrics if metric_unit[n] in projection.units] or metrics
    if not kept_metrics:
        return sql, None
    labels = [n for n in names if n not in metric_unit]
    readable = [n for n in labels if not _ID_RE.search(n)]
    kept_labels = readable or labels  # el identificador solo se quita si queda un nombre legible

    def ident(name: str) -> exp.Expression:
        return exp.column(name, table="proyeccion", quoted=True)

    if projection.collapse:
        money = [n for n in kept_metrics if metric_unit[n] == "PEN"] or kept_metrics
        columns = [exp.alias_(exp.Coalesce(this=exp.Sum(this=ident(n)), expressions=[exp.Literal.number(0)]),
                              n, quoted=True) for n in money]
        order: list[exp.Expression] = []
        reason = projection.reason
    else:
        if kept_labels == labels and kept_metrics == metrics:
            return sql, None  # ya tiene la forma pedida
        dropped = [n for n in names if n not in kept_labels and n not in kept_metrics]
        reason = "sin columnas no pedidas: " + ", ".join(dropped)
        columns = [exp.alias_(ident(n), n, quoted=True) for n in (*kept_labels, *kept_metrics)]
        # Mismo orden que pedía la familia (por la métrica que se conserva), ahora explícito en la consulta exterior.
        order = []
        inner_order = tree.args.get("order")
        if inner_order is not None:
            for item in inner_order.expressions:
                target = item.this
                name = target.alias_or_name if isinstance(target, exp.Expression) else None
                if name in kept_metrics or name in kept_labels:
                    order.append(exp.Ordered(this=ident(name), desc=bool(item.args.get("desc"))))
    outer = exp.select(*columns).from_(exp.Subquery(this=tree.copy(), alias=exp.TableAlias(this=exp.to_identifier("proyeccion"))))
    if order:
        outer = outer.order_by(*order)
    return outer.sql(dialect="postgres"), reason
