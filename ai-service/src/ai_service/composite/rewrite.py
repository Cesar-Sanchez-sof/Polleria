"""El SQL ya validado de un paso, con las fechas de otro período: mismos filtros, tablas y definiciones.

Se sustituyen solo los literales de fecha que delimitan el período ejecutado (inicio, fin incluido o fin exclusivo
= día siguiente), conservando la hora si la tiene. Si no se encuentran el inicio y el fin, no se reescribe (el
pipeline no supone nada).

Vista consistente: cuando el SQL devuelve exactamente una fila (agregados sin ``GROUP BY``), todos los períodos se
leen en UNA sentencia (``CROSS JOIN`` de subconsultas, que el SQL Validator admite; ``UNION`` no se admite) y
PostgreSQL usa la misma instantánea para todas. Con resultados agrupados cada período es una sentencia aparte.
"""

from __future__ import annotations

import re
from datetime import timedelta

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ai_service.http.schemas import Period

_DATE_LITERAL_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(.*)$")


def with_period(sql: str, executed: Period, target: Period) -> str | None:
    """``sql`` (ejecutado para ``executed``) leyendo ``target``; ``None`` si sus límites no se pueden identificar."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return None
    start = executed.desde.isoformat()
    mapping = {
        start: target.desde.isoformat(),
        executed.hasta.isoformat(): target.hasta.isoformat(),
        (executed.hasta + timedelta(days=1)).isoformat(): (target.hasta + timedelta(days=1)).isoformat(),
    }
    seen_start = seen_end = False
    for literal in list(tree.find_all(exp.Literal)):
        if not literal.is_string:
            continue
        match = _DATE_LITERAL_RE.match(literal.this)
        if not match or match.group(1) not in mapping:
            continue
        day = match.group(1)
        if day == start:
            seen_start = True
            if executed.desde == executed.hasta:
                seen_end = True  # un solo día: el mismo literal es inicio y fin
        else:
            seen_end = True
        literal.replace(exp.Literal.string(mapping[day] + match.group(2)))
    if not (seen_start and seen_end):
        return None
    return tree.sql(dialect="postgres")


def single_row_columns(sql: str) -> list[str] | None:
    """Columnas de un SQL que devuelve exactamente una fila (todas las columnas agregadas, sin ``GROUP BY`` ni
    ``DISTINCT``); ``None`` si puede devolver varias filas o no se conocen sus nombres."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return None
    if not isinstance(tree, exp.Select) or tree.args.get("group") or tree.args.get("distinct") or tree.args.get("having"):
        return None
    names = []
    for projection in tree.expressions:
        target = projection.this if isinstance(projection, exp.Alias) else projection
        if isinstance(target, exp.Star) or target.find(exp.AggFunc) is None:
            return None
        if not projection.alias_or_name:
            return None
        names.append(projection.alias_or_name)
    return names if len(set(names)) == len(names) else None


def grouped_columns(sql: str) -> tuple[list[str], list[str]] | None:
    """``(claves, métricas)`` de un SQL agrupado: las columnas sin agregado (las del ``GROUP BY``) identifican cada
    entidad; las agregadas son sus métricas. ``None`` si no hay ``GROUP BY``, hay ``DISTINCT`` o nombres repetidos."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return None
    if isinstance(tree, exp.Select) and not tree.args.get("group") and not tree.args.get("distinct"):
        # Proyección de familia (``AI_INTEGRAL=proyeccion``): SELECT columnas FROM (<SQL agrupado>) AS proyeccion.
        source = tree.args.get("from_") or tree.args.get("from")
        inner = source.this if source is not None else None
        if isinstance(inner, exp.Subquery) and isinstance(inner.this, exp.Select) and not tree.args.get("joins"):
            found = grouped_columns(inner.this.sql(dialect="postgres"))
            if found is None:
                return None
            inner_keys, inner_metrics = found
            names = [p.alias_or_name for p in tree.expressions]
            refs = [p.this.name if isinstance(p, exp.Alias) and isinstance(p.this, exp.Column) else
                    (p.name if isinstance(p, exp.Column) else None) for p in tree.expressions]
            if None in refs or any(isinstance(p.this if isinstance(p, exp.Alias) else p, exp.AggFunc) for p in tree.expressions):
                return None
            keys = [n for n, r in zip(names, refs) if r in inner_keys]
            metrics = [n for n, r in zip(names, refs) if r in inner_metrics]
            return (keys, metrics) if keys and metrics and len(keys) + len(metrics) == len(names) else None
    if not isinstance(tree, exp.Select) or not tree.args.get("group") or tree.args.get("distinct"):
        return None
    keys, metrics = [], []
    for projection in tree.expressions:
        target = projection.this if isinstance(projection, exp.Alias) else projection
        name = projection.alias_or_name
        if isinstance(target, exp.Star) or not name:
            return None
        (metrics if target.find(exp.AggFunc) is not None else keys).append(name)
    names = keys + metrics
    if not keys or not metrics or len(set(names)) != len(names):
        return None
    return keys, metrics


def full_join(sqls: list[str], keys: list[str], metrics: list[str]) -> str:
    """Una sola sentencia con las métricas de cada período por entidad, emparejadas por sus CLAVES (nunca por la
    posición de la fila). Una entidad sin registros en un período queda NULL (ausente, distinto de cero). Las claves NULL
    no se emparejan (``=``); el SQL Validator limita la sentencia a 4 JOIN: si la rechaza, se ejecuta un período por sentencia."""
    def key_of(i: int, k: str) -> str:
        return f'COALESCE({", ".join(f"t{j}.{_q(k)}" for j in range(1, i + 1))})' if i > 1 else f"t1.{_q(k)}"

    select = [f"{key_of(len(sqls), k)} AS {_q(k)}" for k in keys]
    select += [f't{i}.{_q(m)} AS {_q(f"p{i}__{m}")}' for i in range(1, len(sqls) + 1) for m in metrics]
    source = f"({sqls[0]}) AS t1"
    for i, sql in enumerate(sqls[1:], start=2):
        on = " AND ".join(f"{key_of(i - 1, k)} = t{i}.{_q(k)}" for k in keys)  # el validador no admite IS NOT DISTINCT FROM
        source += f" FULL OUTER JOIN ({sql}) AS t{i} ON {on}"
    return f"SELECT {', '.join(select)} FROM {source}"


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def cross_join(sqls: list[str], columns: list[str]) -> str:
    """Una sola sentencia con la fila de cada período: columnas ``p{i}__{columna}``."""
    select = ", ".join(f't{i}."{c}" AS "p{i}__{c}"' for i in range(1, len(sqls) + 1) for c in columns)
    sources = " CROSS JOIN ".join(f"({sql}) AS t{i}" for i, sql in enumerate(sqls, start=1))
    return f"SELECT {select} FROM {sources}"


def split_row(row: dict, count: int, columns: list[str]) -> list[list[dict]]:
    """La fila de ``cross_join`` separada en la fila de cada período (con los nombres de columna originales)."""
    return [[{c: row.get(f"p{i}__{c}") for c in columns}] for i in range(1, count + 1)]
