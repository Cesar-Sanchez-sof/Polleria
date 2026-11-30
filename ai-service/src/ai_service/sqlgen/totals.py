"""Totales sin filas → 0 (``AI_SEMANTIC_REPAIR``), corrección determinista posterior a la generación.

En PostgreSQL ``SUM`` sobre un conjunto vacío devuelve NULL; para el negocio "el total del período" sin
movimientos es 0 (el Estado de Resultados del ERP también devuelve 0.00, FR-020). La evaluación del 17-11
encontró 32 casos correctos por EX que fallaban TS solo por esto.

Alcance acotado: solo ``SUM`` en la proyección del SELECT exterior **sin** ``GROUP BY`` (una fila de totales).
No cambia ``AVG``/``MIN``/``MAX`` (NULL significa "no hay datos" y 0 sería un valor inventado), ni las filas
agrupadas (sin filas no hay grupo), ni un ``SUM`` que ya esté dentro de ``COALESCE``.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError


def coalesce_totals(sql: str) -> tuple[str, bool]:
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return sql, False
    select = tree if isinstance(tree, exp.Select) else None
    if select is None or select.args.get("group") is not None:
        return sql, False
    changed = False
    for projection in select.expressions:
        target = projection.this if isinstance(projection, exp.Alias) else projection
        if isinstance(target, exp.Sum):
            wrapped = exp.Coalesce(this=target.copy(), expressions=[exp.Literal.number(0)])
            if isinstance(projection, exp.Alias):
                projection.set("this", wrapped)
            else:
                projection.replace(exp.alias_(wrapped, "sum"))  # mismo nombre que PostgreSQL daba a la columna
            changed = True
    return (tree.sql(dialect="postgres"), True) if changed else (sql, False)
