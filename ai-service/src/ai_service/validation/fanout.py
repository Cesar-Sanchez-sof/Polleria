"""Detección de JOIN que multiplica importes antes de agregarlos (fan-out), sin ejecutar nada.

Caso típico: ``SUM(si.total_amount) FROM sales_invoice si LEFT JOIN sales_payment sp ON sp.sales_invoice_id = si.id``.
Si una factura tiene dos pagos, su importe se suma dos veces. Con los datos actuales puede "coincidir" (una
factura, un pago), pero el resultado no es correcto en general (lo detecta la evaluación TS).

Regla (solo estructura del SQL, en cada SELECT por separado):

- En una condición de JOIN ``a.x_id = b.id``, la tabla de ``a`` es el lado "muchos" y la de ``b`` el lado "uno".
- Hay fan-out si en ese mismo SELECT se agrega (``SUM``, ``AVG`` o ``COUNT`` sin ``DISTINCT``) una columna de una
  tabla del lado "uno" mientras otra tabla del lado "muchos" de esa relación está unida.

No se marcan: agregados sobre el lado "muchos" (``SUM(oi.subtotal)`` uniendo ``sales_order``), ``COUNT(DISTINCT)``,
ni agregados dentro de subconsultas o CTE (se evalúan con su propio SELECT).
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError


def _own_select(node: exp.Expression) -> exp.Select | None:
    parent = node.parent
    while parent is not None and not isinstance(parent, exp.Select):
        parent = parent.parent
    return parent


def _aliases(select: exp.Select) -> dict[str, str]:
    out: dict[str, str] = {}
    for table in select.find_all(exp.Table):
        if _own_select(table) is select:
            out[table.alias_or_name] = table.name
    return out


def join_fanout(sql: str) -> list[tuple[str, str]]:
    """Pares ``(tabla_agregada, tabla_que_la_multiplica)``; vacío si no hay riesgo detectable."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return []
    problems: list[tuple[str, str]] = []
    # Un CTE unido por su clave suele estar ya agregado (una fila por clave): no se trata como lado "muchos".
    ctes = {cte.alias_or_name for cte in tree.find_all(exp.CTE)}
    for select in tree.find_all(exp.Select):
        aliases = _aliases(select)
        if len(set(aliases.values())) < 2:
            continue
        many_of: dict[str, set[str]] = {}  # tabla "uno" → tablas "muchos" unidas a ella
        for join in select.args.get("joins") or []:
            condition = join.args.get("on")
            if condition is None:
                continue
            for eq in condition.find_all(exp.EQ):
                left, right = eq.this, eq.expression
                if not (isinstance(left, exp.Column) and isinstance(right, exp.Column)):
                    continue
                lt, rt = aliases.get(left.table), aliases.get(right.table)
                if not lt or not rt or lt == rt:
                    continue
                ln, rn = left.name.lower(), right.name.lower()
                if rn == "id" and ln != "id" and ln.endswith("_id"):
                    many_of.setdefault(rt, set()).add(lt)
                elif ln == "id" and rn != "id" and rn.endswith("_id"):
                    many_of.setdefault(lt, set()).add(rt)
        if not many_of:
            continue
        # Agrupar por el lado "muchos" (o por una tabla que este referencia, p. ej. GROUP BY mesa uniendo
        # pedido → pedido_mesa → mesa) cuenta por esa relación: cada grupo es una fila del lado "muchos" y no
        # se duplica nada dentro de él.
        group = select.args.get("group")
        grouped = {aliases.get(c.table) for c in group.find_all(exp.Column) if c.table} if group else set()
        for agg in select.find_all(exp.Sum, exp.Avg, exp.Count):
            if _own_select(agg) is not select:
                continue
            if isinstance(agg, exp.Count) and (agg.find(exp.Distinct) is not None or agg.find(exp.Star) is not None):
                continue
            tables = {aliases.get(c.table) for c in agg.find_all(exp.Column) if c.table}
            for table in tables - {None}:
                for many in many_of.get(table, ()):  # type: ignore[arg-type]
                    by_many = many in grouped or any(many in many_of.get(g, ()) for g in grouped if g and g != table)
                    if many not in tables and many not in ctes and not by_many:
                        problems.append((table, many))  # type: ignore[arg-type]
    return list(dict.fromkeys(problems))
