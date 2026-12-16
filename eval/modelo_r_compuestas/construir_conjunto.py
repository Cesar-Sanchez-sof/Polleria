"""Conjunto de preguntas COMPUESTAS (2026-11-26): desarrollo y reservado separados y sellados antes de evaluar.

Preguntas nuevas redactadas desde el esquema y las reglas del ERP (``knowledge/business_rules_v2.json``,
``erp_modules_v1.json``), sin leer preguntas ni SQL del benchmark de 350. Control de contaminación frente al benchmark
y a todos los conjuntos anteriores (SequenceMatcher > 0,85 o Jaccard > 0,7 → excluida).

Cada caso trae un SQL de referencia que calcula, en una sola sentencia de solo lectura, las cifras clave:
- ``c_*``: componentes (valor de cada período o de cada medida) → exactitud de cifras, períodos y filtros;
- ``r_*``: resultados de las operaciones (diferencia, variación, porcentaje…) → exactitud de los cálculos.
Un ``r_*`` nulo significa "no calculable" (división entre cero). ``esperado``: ``respondida``, ``aclaracion``
(período o medida ambiguos) o ``sin_suma`` (unidades incompatibles: no debe sumarlas).

Uso (desde ai-service):  .venv/Scripts/python.exe ../eval/modelo_r_compuestas/construir_conjunto.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("base", ROOT / "eval" / "modelo_r_sin_entrenamiento" / "construir_conjunto.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)  # type: ignore[union-attr]
per, SI, PI, SP, PP, ER = base.per, base.SI, base.PI, base.SP, base.PP, base.ER

SEED = 20261126
FECHA_REFERENCIA = "2026-11-26"  # jueves: "esta semana" = 23-26/11, "semana anterior" = 16-22/11
AUG, SEP, OCT, NOV = ("2026-08-01", "2026-09-01"), ("2026-09-01", "2026-10-01"), ("2026-10-01", "2026-11-01"), ("2026-11-01", "2026-12-01")
NOV_TD = ("2026-11-01", "2026-11-27")  # noviembre hasta la fecha de referencia
W47, W48 = ("2026-11-16", "2026-11-23"), ("2026-11-23", "2026-11-27")
Y25, Y26 = ("2025-01-01", "2026-01-01"), ("2026-01-01", "2027-01-01")

INF = lambda p, extra="": f"SELECT COALESCE(SUM(amount_paid), 0) FROM informal_purchase WHERE annulled = FALSE {extra} AND {per('date', p)}"  # noqa: E731
KX = lambda t, p: f"SELECT COALESCE(SUM(quantity), 0) FROM inventory_movement WHERE movement_type = '{t}' AND {per('moved_at', p)}"  # noqa: E731
ORD = lambda p, extra="": f"SELECT COUNT(*) FROM sales_order WHERE {per('ordered_at', p)} {extra}"  # noqa: E731
CS = lambda col, p: f"SELECT COALESCE(SUM({col}), 0) FROM cash_session WHERE {per('opened_at', p)}"  # noqa: E731
ITEMS = lambda p, extra="": (f"SELECT COUNT(*) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id "  # noqa: E731
                             f"WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', p)} {extra}")

ORD_NOV_NC = ORD(NOV, "AND status <> 'Cancelled'")


def cmp2(q1: str, q2: str) -> str:
    """Dos valores, diferencia (b − a) y variación porcentual respecto de a."""
    return (f"SELECT a AS c_a, b AS c_b, b - a AS r_dif, ROUND((b - a) * 100.0 / NULLIF(a, 0), 2) AS r_var "
            f"FROM ({q1}) AS x(a), ({q2}) AS y(b)")


def pct(part: str, whole: str) -> str:
    return f"SELECT p AS c_parte, t AS c_total, ROUND(p * 100.0 / NULLIF(t, 0), 2) AS r_pct FROM ({part}) AS x(p), ({whole}) AS y(t)"


def dif(q1: str, q2: str) -> str:
    return f"SELECT a AS c_a, b AS c_b, a - b AS r_dif FROM ({q1}) AS x(a), ({q2}) AS y(b)"


def total(q1: str, q2: str) -> str:
    return f"SELECT a AS c_a, b AS c_b, a + b AS r_total FROM ({q1}) AS x(a), ({q2}) AS y(b)"


ERI = lambda p: f"SELECT ingresos FROM ({ER.format(d=p[0], h=p[1])}) e"  # noqa: E731
ERC = lambda p: f"SELECT costo FROM ({ER.format(d=p[0], h=p[1])}) e"  # noqa: E731

# (categoría, módulo, nivel, pregunta, sql, esperado)
CASOS: list[tuple[str, str, str, str, str, str]] = [
    # ------------------------------------------------------------------ ventas
    ("periodo_mes", "ventas", "medio", "¿Cómo variaron los cobros a clientes entre septiembre y octubre de 2026?", cmp2(SP(SEP), SP(OCT)), "respondida"),
    ("periodo_mes", "ventas", "facil", "¿Cuánto más se facturó en noviembre de 2026 que en octubre de 2026?", cmp2(SI(OCT), SI(NOV)), "respondida"),
    ("porcentaje", "ventas", "medio", "En octubre de 2026, ¿qué porcentaje de lo facturado se llegó a cobrar?", pct(SP(OCT), SI(OCT)), "respondida"),
    ("porcentaje", "ventas", "dificil", "¿Qué parte del total cobrado en noviembre de 2026 se pagó con Yape, en porcentaje?",
     pct(f"SELECT COALESCE(SUM(sp.amount), 0) FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id WHERE pt.name = 'Yape' AND {per('sp.paid_at', NOV)}", SP(NOV)), "respondida"),
    ("razon", "ventas", "medio", "Divide lo facturado en noviembre de 2026 entre la cantidad de comprobantes emitidos ese mes: ¿cuál es el importe medio?",
     f"SELECT t AS c_a, n AS c_b, ROUND(t / NULLIF(n, 0), 2) AS r_prom FROM ({SI(NOV)}) AS x(t), (SELECT COUNT(*) FROM sales_invoice WHERE {per('issued_at', NOV)}) AS y(n)", "respondida"),
    ("periodo_semana", "ventas", "dificil", "Compara lo cobrado esta semana con lo cobrado la semana anterior.", cmp2(SP(W47), SP(W48)), "respondida"),
    ("periodo_actual", "ventas", "medio", "¿Cuánto se facturó este mes frente al mes anterior?", cmp2(SI(OCT), SI(NOV_TD)), "respondida"),
    ("diferencia", "ventas", "facil", "¿Qué diferencia hubo entre lo facturado y lo cobrado en noviembre de 2026?", dif(SI(NOV), SP(NOV)), "respondida"),
    ("evolucion", "ventas", "dificil", "Compara la facturación de septiembre, octubre y noviembre de 2026.",
     f"SELECT a AS c_a, b AS c_b, c AS c_c FROM ({SI(SEP)}) AS x(a), ({SI(OCT)}) AS y(b), ({SI(NOV)}) AS z(c)", "respondida"),
    # ------------------------------------------------------------------ compras
    ("periodo_mes", "compras", "medio", "Compara las compras con comprobante de septiembre y de noviembre de 2026.", cmp2(PI(SEP), PI(NOV)), "respondida"),
    ("suma", "compras", "medio", "¿Cuánto gastamos en octubre de 2026 sumando compras con comprobante y compras sin comprobante?", total(PI(OCT), INF(OCT)), "respondida"),
    ("porcentaje", "compras", "medio", "¿Qué porcentaje de las compras con comprobante de noviembre de 2026 ya se pagó a proveedores?", pct(PP(NOV), PI(NOV)), "respondida"),
    ("diferencia", "compras", "medio", "En octubre de 2026, ¿cuánto se compró con comprobante y cuánto se pagó a proveedores? Dame la diferencia.", dif(PI(OCT), PP(OCT)), "respondida"),
    ("periodo_anio", "compras", "dificil", "Compara las compras sin comprobante de 2025 con las de 2026.", cmp2(INF(Y25), INF(Y26)), "respondida"),
    ("porcentaje", "compras", "dificil", "¿Qué porcentaje de las compras sin comprobante de octubre de 2026 fueron gastos operativos?",
     pct(INF(OCT, "AND purchase_type = 'OperatingExpense'"), INF(OCT)), "respondida"),
    # ------------------------------------------------------------------ inventario
    ("periodo_mes", "inventario", "medio", "¿Cuántas unidades salieron por venta según el kardex en noviembre de 2026 frente a octubre de 2026?",
     cmp2(KX("Sale", OCT), KX("Sale", NOV)), "respondida"),
    ("porcentaje", "inventario", "dificil", "¿Qué porcentaje de las unidades que salieron del kardex en noviembre de 2026 fueron mermas?",
     pct(KX("Shrinkage", NOV), f"SELECT COALESCE(SUM(quantity), 0) FROM inventory_movement WHERE movement_type IN ('Sale', 'TransformationOut', 'Shrinkage') AND {per('moved_at', NOV)}"), "respondida"),
    ("diferencia", "inventario", "medio", "Compara las unidades que ingresaron por compras con las que salieron por ventas en el kardex de noviembre de 2026.",
     dif(KX("Purchase", NOV), KX("Sale", NOV)), "respondida"),
    ("periodo_mes", "inventario", "medio", "¿Cuántas transformaciones no anuladas hubo en octubre y en noviembre de 2026, y cuánto cambió?",
     cmp2(f"SELECT COUNT(*) FROM transformation WHERE annulled = FALSE AND {per('date', OCT)}", f"SELECT COUNT(*) FROM transformation WHERE annulled = FALSE AND {per('date', NOV)}"), "respondida"),
    # ------------------------------------------------------------------ productos
    ("porcentaje", "productos", "medio", "¿Qué porcentaje de los productos activos está en su stock mínimo o por debajo?",
     pct("SELECT COUNT(*) FROM product WHERE active = TRUE AND current_stock <= minimum_stock", "SELECT COUNT(*) FROM product WHERE active = TRUE"), "respondida"),
    ("diferencia", "productos", "dificil", "¿Cuánto vale el stock de insumos frente al de productos terminados, usando el costo promedio? Dame la diferencia.",
     dif("SELECT COALESCE(SUM(current_stock * average_cost), 0) FROM product WHERE active = TRUE AND type = 'RawMaterial'",
         "SELECT COALESCE(SUM(current_stock * average_cost), 0) FROM product WHERE active = TRUE AND type = 'FinishedProduct'"), "respondida"),
    # ------------------------------------------------------------------ pedidos
    ("porcentaje", "pedidos", "facil", "¿Qué porcentaje de los pedidos de noviembre de 2026 fueron para llevar?", pct(ORD(NOV, "AND order_type = 'Llevar'"), ORD(NOV)), "respondida"),
    ("periodo_mes", "pedidos", "medio", "¿Cuántos pedidos se cancelaron en octubre y en noviembre de 2026, y cuál fue la variación?",
     cmp2(ORD(OCT, "AND status = 'Cancelled'"), ORD(NOV, "AND status = 'Cancelled'")), "respondida"),
    ("razon", "pedidos", "dificil", "En noviembre de 2026, ¿cuántas unidades de platos se pidieron en promedio por pedido no cancelado?",
     f"SELECT u AS c_a, n AS c_b, ROUND(u / NULLIF(n, 0), 2) AS r_prom FROM (SELECT COALESCE(SUM(oi.quantity), 0) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)}) AS x(u), ({ORD_NOV_NC}) AS y(n)", "respondida"),
    ("diferencia", "pedidos", "medio", "¿Cuánto sumaron en importe los pedidos de Mesa frente a los de Llevar en noviembre de 2026?",
     dif(*(f"SELECT COALESCE(SUM(oi.subtotal), 0) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND so.order_type = '{t}' AND {per('so.ordered_at', NOV)}" for t in ("Mesa", "Llevar"))), "respondida"),
    # ------------------------------------------------------------------ cocina
    ("porcentaje", "cocina", "medio", "¿Qué porcentaje de los platos de los pedidos de noviembre de 2026 ya fue servido en cocina?",
     pct(ITEMS(NOV, "AND oi.dish_status = 'Served'"), ITEMS(NOV)), "respondida"),
    ("diferencia", "cocina", "medio", "¿Cuántos platos de noviembre de 2026 siguen pendientes en cocina y cuántos ya se sirvieron? Dame la diferencia.",
     dif(ITEMS(NOV, "AND oi.dish_status = 'Pending'"), ITEMS(NOV, "AND oi.dish_status = 'Served'")), "respondida"),
    # ------------------------------------------------------------------ caja
    ("periodo_mes", "caja", "medio", "Compara las ventas en efectivo de las sesiones de caja de octubre y noviembre de 2026.", cmp2(CS("sales_cash", OCT), CS("sales_cash", NOV)), "respondida"),
    ("porcentaje", "caja", "medio", "En noviembre de 2026, ¿qué porcentaje de las ventas registradas en las sesiones de caja fue en efectivo?",
     pct(CS("sales_cash", NOV), CS("total_sales", NOV)), "respondida"),
    ("suma", "caja", "dificil", "¿Cuánto entró y cuánto salió de caja por movimientos manuales en 2026? Dame también el neto.",
     f"SELECT i AS c_a, e AS c_b, i - e AS r_dif FROM (SELECT COALESCE(SUM(amount), 0) FROM cash_movement WHERE type = 'INCOME' AND {per('created_at', Y26)}) AS x(i), (SELECT COALESCE(SUM(amount), 0) FROM cash_movement WHERE type = 'EXPENSE' AND {per('created_at', Y26)}) AS y(e)", "respondida"),
    # ------------------------------------------------------------------ contabilidad
    ("margen", "contabilidad", "dificil", "¿Cuál fue el margen bruto de noviembre de 2026 en porcentaje?",
     f"SELECT i AS c_a, c AS c_b, ROUND((i - c) * 100.0 / NULLIF(i, 0), 2) AS r_margen FROM ({ERI(NOV)}) AS x(i), ({ERC(NOV)}) AS y(c)", "respondida"),
    ("periodo_mes", "contabilidad", "medio", "Compara los ingresos operativos de octubre y de noviembre de 2026.", cmp2(ERI(OCT), ERI(NOV)), "respondida"),
    ("periodo_mes", "contabilidad", "medio", "¿Cuánto aumentó el costo de ventas de octubre a noviembre de 2026?", cmp2(ERC(OCT), ERC(NOV)), "respondida"),
    ("porcentaje", "contabilidad", "dificil", "¿Qué porcentaje de los ingresos operativos de noviembre de 2026 representó el costo de ventas?", pct(ERC(NOV), ERI(NOV)), "respondida"),
    # ------------------------------------------------------------------ varios módulos
    ("multimodulo", "ventas", "medio", "¿Cuánto se facturó en ventas y cuánto se compró con comprobante en noviembre de 2026? Dame la diferencia.", dif(SI(NOV), PI(NOV)), "respondida"),
    ("multimodulo", "caja", "medio", "En noviembre de 2026, ¿lo cobrado a clientes alcanzó para cubrir lo pagado a proveedores? Dame ambos montos y la diferencia.", dif(SP(NOV), PP(NOV)), "respondida"),
    ("multimodulo", "compras", "dificil", "¿Qué porcentaje de lo facturado en noviembre de 2026 representaron las compras con comprobante?", pct(PI(NOV), SI(NOV)), "respondida"),
    ("multimodulo", "caja", "dificil", "Compara las ventas registradas en las sesiones de caja con lo facturado en noviembre de 2026.", dif(CS("total_sales", NOV), SI(NOV)), "respondida"),
    ("evolucion", "ventas", "dificil", "Dame los cobros a clientes de agosto, septiembre, octubre y noviembre de 2026 para ver su evolución.",
     f"SELECT a AS c_a, b AS c_b, c AS c_c, d AS c_d FROM ({SP(AUG)}) AS w(a), ({SP(SEP)}) AS x(b), ({SP(OCT)}) AS y(c), ({SP(NOV)}) AS z(d)", "respondida"),
    # ------------------------------------------------------------------ aclaración / rechazo justificado
    ("aclaracion", "ventas", "medio", "Compara las ventas con el período anterior.", "SELECT 1 AS ninguno", "aclaracion"),
    ("aclaracion", "compras", "medio", "¿Cuánto crecieron las compras?", "SELECT 1 AS ninguno", "aclaracion"),
    ("incompatible", "ventas", "dificil", "Suma las unidades de platos vendidas y los soles cobrados en noviembre de 2026 en una sola cifra.",
     f"SELECT u AS c_a, c AS c_b FROM (SELECT COALESCE(SUM(oi.quantity), 0) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', NOV)}) AS x(u), ({SP(NOV)}) AS y(c)", "sin_suma"),
]


def main() -> int:
    from dotenv import dotenv_values
    import psycopg

    bench = json.loads(subprocess.run(["git", "show", "245c50ad:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                                      capture_output=True, check=True).stdout)["casos"]
    others = [("BENCH", c["id"], c["pregunta"]) for c in bench]
    for name in ("modelo_r_especializado", "modelo_r_rag_v2", "modelo_r_sin_entrenamiento"):
        others += [(name, c["id"], " ".join([*c.get("historial", []), c["pregunta"]])) for c in
                   json.loads((ROOT / "eval" / name / "conjunto_completo.json").read_text(encoding="utf-8"))["casos"]]
    others += [("modelo_r_integral", c["id"], c["pregunta"]) for c in
               json.loads((ROOT / "eval" / "modelo_r_integral" / "entrada_reservado.json").read_text(encoding="utf-8"))["casos"]]
    dsn = dotenv_values(base.SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (cat, modulo, nivel, pregunta, sql, esperado) in enumerate(CASOS, start=1):
            cid = f"CMP-{i:03d}"
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            row = [base.jsonable(v) for v in cur.fetchone()]
            claves = {n: v for n, v in zip(names, row) if n.startswith(("c_", "r_"))}
            comps = [v for k, v in claves.items() if k.startswith("c_")]
            if esperado == "respondida" and all(v in (None, 0, "0", "0.00") for v in comps):
                descartes.append((cid, "componentes sin datos"))
                continue
            best = max(others, key=lambda o: SequenceMatcher(None, base.fold(pregunta), base.fold(o[2])).ratio())
            sim = SequenceMatcher(None, base.fold(pregunta), base.fold(best[2])).ratio()
            jac = max(len(base.words(pregunta) & base.words(o[2])) / max(1, len(base.words(pregunta) | base.words(o[2]))) for o in others)
            control.append(f"{cid}\tsim={sim:.2f}\tjaccard={jac:.2f}\tmas_parecida={best[0]}:{best[1]}")
            if sim > base.SIM_MAX or jac > base.JACCARD_MAX:
                descartes.append((cid, f"contaminación (sim {sim:.2f}, jaccard {jac:.2f}, {best[0]}:{best[1]})"))
                continue
            casos.append({"id": cid, "categoria": cat, "tipo": "compuesta", "modulo": modulo, "nivel": nivel, "pregunta": pregunta,
                          "historial": [], "esperado": esperado, "sql_referencia": sql, "columnas": names, "filas": [row],
                          "claves": claves})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    # División estratificada por categoría con semilla: la mitad (redondeo hacia arriba) a reservado.
    rng = random.Random(SEED)
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for c in casos:
        by_cat[c["categoria"]].append(c)
    for cat in sorted(by_cat):
        group = by_cat[cat]
        rng.shuffle(group)
        cut = (len(group) + 1) // 2
        for j, c in enumerate(group):
            c["particion"] = "reservado" if j < cut else "desarrollo"
    for part in ("desarrollo", "reservado"):
        sel = sorted((c for c in casos if c["particion"] == part), key=lambda c: c["id"])
        (HERE / f"referencias_{part}.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
        entrada = {"descripcion": f"Consultas compuestas ({part}); sin referencias.",
                   "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["nivel"], "pregunta": c["pregunta"],
                              "historial": []} for c in sel]}
        (HERE / f"entrada_{part}.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
    meta = {"proposito": "consultas compuestas: planificación, períodos y cálculos (desarrollo y reservado)",
            "bd": {"now": ident[0], "read_only": ident[1]}, "fecha_referencia_lima": FECHA_REFERENCIA, "semilla": SEED,
            "total": len(casos), "por_particion": dict(Counter(c["particion"] for c in casos)),
            "por_categoria": dict(Counter(c["categoria"] for c in casos)), "por_modulo": dict(Counter(c["modulo"] for c in casos)),
            "descartes": descartes,
            "nota": "El núcleo del ejecutor se escribió antes de construir este conjunto; ninguna regla se ajustó con él."}
    (HERE / "control_contaminacion.txt").write_text("\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n",
                                                    encoding="utf-8")
    (HERE / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    refs = HERE / "referencias_reservado.json"
    (HERE / "SELLO.sha256").write_text(f"{hashlib.sha256(refs.read_bytes()).hexdigest()}  referencias_reservado.json\n", encoding="utf-8")
    print("total", len(casos), meta["por_particion"], meta["por_categoria"])
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
