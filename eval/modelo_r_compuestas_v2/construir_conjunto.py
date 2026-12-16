"""Conjunto v2 de consultas compuestas (2026-11-26), construido y sellado ANTES de implementar las mejoras v2.

Cubre las limitaciones detectadas en v1: identidad contable (ingresos operativos ≠ facturación ≠ cobros), filtros que
deben conservarse en cada paso, comparaciones agrupadas por dimensión (con entidades que solo aparecen en un período),
rangos temporales continuos y desgloses mensuales, consultas entre módulos, preguntas SIMPLES (deben seguir la ruta
rápida) y preguntas ambiguas (deben pedir aclaración).

Preguntas redactadas desde el esquema y las reglas del ERP, sin leer el benchmark de 350. Control de contaminación
frente al benchmark y a todos los conjuntos anteriores (incluido ``modelo_r_compuestas`` v1).

Claves por caso (cifras que deben aparecer en la respuesta, tolerancia 0,01):
- ``c_*``: componentes. En las comparaciones agrupadas: ``c_<entidad>__<período>``; un valor nulo = la entidad no
  tiene registros en ese período (no debe inventarse una cifra);
- ``r_*``: resultados de operaciones (nulo = no calculable).
``esperado``: ``respondida``, ``simple`` (respondida sin plan compuesto), ``aclaracion`` o ``sin_suma``.

Uso (desde ai-service):  .venv/Scripts/python.exe ../eval/modelo_r_compuestas_v2/construir_conjunto.py
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("base", ROOT / "eval" / "modelo_r_sin_entrenamiento" / "construir_conjunto.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)  # type: ignore[union-attr]
per, SI, PI, SP, PP, ER = base.per, base.SI, base.PI, base.SP, base.PP, base.ER

SEED = 20261128
FECHA_REFERENCIA = "2026-11-26"
JAN_JUN = ("2026-01-01", "2026-07-01")
AUG_NOV = ("2026-08-01", "2026-12-01")
Q3 = ("2026-07-01", "2026-10-01")
YTD = ("2026-01-01", "2026-11-27")
LAST6 = ("2026-06-01", "2026-11-27")  # "últimos seis meses": del 1 de junio a la fecha (6 meses calendario con el actual)
M = {m: (f"2026-{m:02d}-01", f"2026-{m + 1:02d}-01" if m < 12 else "2027-01-01") for m in range(1, 13)}
OCT, NOV = M[10], M[11]

ERI = lambda p: f"SELECT ingresos FROM ({ER.format(d=p[0], h=p[1])}) e"  # noqa: E731
ERC = lambda p: f"SELECT costo FROM ({ER.format(d=p[0], h=p[1])}) e"  # noqa: E731
PAY = lambda name, p: (f"SELECT COALESCE(SUM(sp.amount), 0) FROM sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id "  # noqa: E731
                       f"WHERE pt.name = '{name}' AND {per('sp.paid_at', p)}")
ORD = lambda p, extra="": f"SELECT COUNT(*) FROM sales_order WHERE {per('ordered_at', p)} {extra}"  # noqa: E731
UNITS = lambda p, extra="": (f"SELECT COALESCE(SUM(oi.quantity), 0) FROM order_item oi JOIN sales_order so ON so.id = oi.order_id "  # noqa: E731
                             f"JOIN product p ON p.id = oi.product_id WHERE so.status <> 'Cancelled' AND {per('so.ordered_at', p)} {extra}")
SUPPLIER = lambda name, p: (f"SELECT COALESCE(SUM(pi.total_amount), 0) FROM purchase_invoice pi JOIN supplier s ON s.id = pi.supplier_id "  # noqa: E731
                            f"WHERE pi.active = TRUE AND s.business_name = '{name}' AND {per('pi.issued_at', p)}")
INF = lambda p, extra="": f"SELECT COALESCE(SUM(amount_paid), 0) FROM informal_purchase WHERE annulled = FALSE {extra} AND {per('date', p)}"  # noqa: E731
CS = lambda col, p: f"SELECT COALESCE(SUM({col}), 0) FROM cash_session WHERE {per('opened_at', p)}"  # noqa: E731
KX = lambda t, p: f"SELECT COALESCE(SUM(quantity), 0) FROM inventory_movement WHERE movement_type = '{t}' AND {per('moved_at', p)}"  # noqa: E731
ACC = lambda prefix, col, p: (f"SELECT COALESCE(SUM(d.{col}), 0) FROM journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id "  # noqa: E731
                              f"JOIN accounting_account a ON a.id = d.account_id WHERE e.status = TRUE AND a.code LIKE '{prefix}%' AND {per('e.entry_date', p)}")


def cmp2(q1: str, q2: str) -> str:
    return (f"SELECT a AS c_a, b AS c_b, b - a AS r_dif, ROUND((b - a) * 100.0 / NULLIF(a, 0), 2) AS r_var "
            f"FROM ({q1}) AS x(a), ({q2}) AS y(b)")


def pct(part: str, whole: str) -> str:
    return f"SELECT p AS c_parte, t AS c_total, ROUND(p * 100.0 / NULLIF(t, 0), 2) AS r_pct FROM ({part}) AS x(p), ({whole}) AS y(t)"


def dif(q1: str, q2: str) -> str:
    return f"SELECT a AS c_a, b AS c_b, a - b AS r_dif FROM ({q1}) AS x(a), ({q2}) AS y(b)"


def single(q: str) -> str:
    return f"SELECT v AS c_valor FROM ({q}) AS x(v)"


def series(qs: list[str]) -> str:
    cols = ", ".join(f"v{i} AS c_{i}" for i in range(len(qs)))
    srcs = ", ".join(f"({q}) AS t{i}(v{i})" for i, q in enumerate(qs))
    return f"SELECT {cols} FROM {srcs}"


def group(label: str, value: str, src: str, where_a: str, where_b: str, group_by: str | None = None) -> str:
    """Comparación agrupada de dos períodos: una fila por entidad (``k``, ``a``, ``b``); NULL = sin registros."""
    gb = group_by or label
    return (f"SELECT COALESCE(x.k, y.k) AS k, x.v AS a, y.v AS b FROM "
            f"(SELECT {label} AS k, {value} AS v FROM {src} WHERE {where_a} GROUP BY {gb}) x FULL OUTER JOIN "
            f"(SELECT {label} AS k, {value} AS v FROM {src} WHERE {where_b} GROUP BY {gb}) y ON x.k = y.k ORDER BY 1")


PAY_SRC = "sales_payment sp JOIN payment_type pt ON pt.id = sp.payment_type_id"
ORDER_SRC = "sales_order so"
TABLE_SRC = "order_table ot JOIN dining_table dt ON dt.id = ot.table_id JOIN sales_order so ON so.id = ot.order_id"

# (categoría, módulo, nivel, pregunta, sql, esperado, agrupada)
CASOS: list[tuple[str, str, str, str, str, str, bool]] = [
    # ------------------------------------------------------------------ identidad contable
    ("contable", "contabilidad", "dificil", "¿Cuál fue el margen bruto contable de octubre de 2026, en porcentaje sobre los ingresos operativos?",
     f"SELECT i AS c_a, c AS c_b, ROUND((i - c) * 100.0 / NULLIF(i, 0), 2) AS r_margen FROM ({ERI(OCT)}) AS x(i), ({ERC(OCT)}) AS y(c)", "respondida", False),
    ("contable", "contabilidad", "medio", "Compara la utilidad bruta de octubre con la de noviembre de 2026.",
     cmp2(f"SELECT i - c FROM ({ERI(OCT)}) AS x(i), ({ERC(OCT)}) AS y(c)", f"SELECT i - c FROM ({ERI(NOV)}) AS x(i), ({ERC(NOV)}) AS y(c)"), "respondida", False),
    ("contable", "contabilidad", "dificil", "En noviembre de 2026, ¿en cuánto difieren los ingresos operativos contables de lo facturado en comprobantes?",
     dif(ERI(NOV), SI(NOV)), "respondida", False),
    ("contable", "contabilidad", "medio", "¿Qué porcentaje de los ingresos operativos de octubre de 2026 se fue en costo de ventas?",
     pct(ERC(OCT), ERI(OCT)), "respondida", False),
    ("contable", "contabilidad", "dificil", "Los ingresos operativos de noviembre de 2026 frente a lo cobrado a clientes ese mes: dame ambas cifras y la diferencia.",
     dif(ERI(NOV), SP(NOV)), "respondida", False),
    # ------------------------------------------------------------------ filtros dentro de los pasos
    ("filtro", "ventas", "medio", "¿Cuánto se cobró en efectivo en noviembre de 2026 y qué porcentaje del total cobrado representa?",
     pct(PAY("Efectivo", NOV), SP(NOV)), "respondida", False),
    ("filtro", "ventas", "medio", "Compara lo cobrado con Yape en octubre y en noviembre de 2026.", cmp2(PAY("Yape", OCT), PAY("Yape", NOV)), "respondida", False),
    ("filtro", "compras", "dificil", "¿Cuánto le compramos a COMPAÑIA FOOD RETAIL S.A.C. en octubre de 2026 y qué porcentaje de las compras con comprobante de ese mes fue?",
     pct(SUPPLIER("COMPAÑIA FOOD RETAIL S.A.C.", OCT), PI(OCT)), "respondida", False),
    ("filtro", "pedidos", "medio", "¿Cuántas unidades de 1/4 Pollo a la Brasa se vendieron en octubre frente a noviembre de 2026?",
     cmp2(UNITS(OCT, "AND p.name = '1/4 Pollo a la Brasa'"), UNITS(NOV, "AND p.name = '1/4 Pollo a la Brasa'")), "respondida", False),
    ("filtro", "compras", "dificil", "¿Qué porcentaje de las compras sin comprobante de 2026 correspondió a servicios para eventos?",
     pct(INF(("2026-01-01", "2027-01-01"), "AND expense_category = 'EventServices'"), INF(("2026-01-01", "2027-01-01"))), "respondida", False),
    ("filtro", "pedidos", "facil", "De los pedidos de noviembre de 2026, ¿cuántos se cerraron y qué porcentaje del total representan?",
     pct(ORD(NOV, "AND status = 'Closed'"), ORD(NOV)), "respondida", False),
    ("filtro", "ventas", "medio", "¿Cuánto se facturó con boletas en octubre y en noviembre de 2026, y cuánto cambió?",
     cmp2(f"SELECT COALESCE(SUM(total_amount), 0) FROM sales_invoice WHERE voucher_type = 'Boleta' AND {per('issued_at', OCT)}",
          f"SELECT COALESCE(SUM(total_amount), 0) FROM sales_invoice WHERE voucher_type = 'Boleta' AND {per('issued_at', NOV)}"), "respondida", False),
    ("filtro", "contabilidad", "dificil", "Compara el haber registrado en la cuenta 701 en octubre y en noviembre de 2026.",
     cmp2(ACC("701", "credit", OCT), ACC("701", "credit", NOV)), "respondida", False),
    ("filtro", "caja", "medio", "¿Cuánto entró en efectivo según las sesiones de caja de noviembre de 2026 frente a los cobros en efectivo registrados ese mes?",
     dif(CS("sales_cash", NOV), PAY("Efectivo", NOV)), "respondida", False),
    # ------------------------------------------------------------------ comparaciones agrupadas por dimensión
    ("agrupada", "ventas", "dificil", "Compara lo cobrado por cada medio de pago entre octubre y noviembre de 2026.",
     group("pt.name", "SUM(sp.amount)", PAY_SRC, per("sp.paid_at", OCT), per("sp.paid_at", NOV)), "respondida", True),
    ("agrupada", "ventas", "medio", "¿Cómo cambió lo facturado por tipo de comprobante de octubre a noviembre de 2026?",
     group("voucher_type", "SUM(total_amount)", "sales_invoice", per("issued_at", OCT), per("issued_at", NOV)), "respondida", True),
    ("agrupada", "pedidos", "medio", "Compara la cantidad de pedidos por estado en octubre y en noviembre de 2026.",
     group("status", "COUNT(*)", ORDER_SRC, per("ordered_at", OCT), per("ordered_at", NOV)), "respondida", True),
    ("agrupada", "pedidos", "medio", "¿Cuántos pedidos de Mesa y de Llevar hubo en octubre y en noviembre de 2026?",
     group("order_type", "COUNT(*)", ORDER_SRC, per("ordered_at", OCT), per("ordered_at", NOV)), "respondida", True),
    ("agrupada", "pedidos", "dificil", "Compara cuántos pedidos atendió cada mesa en octubre y en noviembre de 2026.",
     group("dt.number", "COUNT(*)", TABLE_SRC, per("so.ordered_at", OCT), per("so.ordered_at", NOV)), "respondida", True),
    ("agrupada", "compras", "dificil", "Compara las compras sin comprobante por tipo de compra entre octubre y noviembre de 2026.",
     group("purchase_type", "SUM(amount_paid)", "informal_purchase", f"annulled = FALSE AND {per('date', OCT)}", f"annulled = FALSE AND {per('date', NOV)}"), "respondida", True),
    ("agrupada", "contabilidad", "dificil", "Compara el debe de los elementos 1, 2 y 4 del plan contable entre octubre y noviembre de 2026.",
     group("left(a.code, 1)", "SUM(d.debit)", "journal_entry_detail d JOIN journal_entry e ON e.id = d.entry_id JOIN accounting_account a ON a.id = d.account_id",
           f"e.status = TRUE AND length(a.code) >= 2 AND left(a.code, 1) IN ('1', '2', '4') AND {per('e.entry_date', OCT)}",
           f"e.status = TRUE AND length(a.code) >= 2 AND left(a.code, 1) IN ('1', '2', '4') AND {per('e.entry_date', NOV)}"), "respondida", True),
    # ------------------------------------------------------------------ rangos temporales
    ("rango", "ventas", "medio", "¿Cuánto se facturó en total de agosto a noviembre de 2026?", single(SI(AUG_NOV)), "respondida", False),
    ("rango", "ventas", "dificil", "Dame lo cobrado mes a mes de agosto a noviembre de 2026.", series([SP(M[m]) for m in (8, 9, 10, 11)]), "respondida", False),
    ("rango", "compras", "medio", "¿Cuánto se compró con comprobante entre enero y junio de 2026?", single(PI(JAN_JUN)), "respondida", False),
    ("rango", "pedidos", "medio", "¿Cuántos pedidos se registraron durante los últimos seis meses?", single(ORD(LAST6)), "respondida", False),
    ("rango", "ventas", "medio", "¿Cuánto se facturó durante el trimestre anterior?", single(SI(Q3)), "respondida", False),
    ("rango", "ventas", "facil", "¿Cuánto se ha cobrado desde principios de año?", single(SP(YTD)), "respondida", False),
    ("rango", "compras", "dificil", "Compara las compras con comprobante del trimestre anterior con las de octubre de 2026.", cmp2(PI(Q3), PI(OCT)), "respondida", False),
    # ------------------------------------------------------------------ entre módulos
    ("multimodulo", "ventas", "dificil", "En noviembre de 2026, ¿cuánto se facturó, cuánto se cobró y cuánto se compró con comprobante?",
     f"SELECT f AS c_a, c AS c_b, p AS c_c FROM ({SI(NOV)}) AS x(f), ({SP(NOV)}) AS y(c), ({PI(NOV)}) AS z(p)", "respondida", False),
    ("multimodulo", "inventario", "dificil", "Compara las unidades vendidas según los pedidos con las salidas por venta del kardex en noviembre de 2026.",
     dif(UNITS(NOV), KX("Sale", NOV)), "respondida", False),
    ("multimodulo", "compras", "medio", "¿Qué parte de lo facturado en octubre de 2026 se fue en compras sin comprobante, en porcentaje?",
     pct(INF(OCT), SI(OCT)), "respondida", False),
    # ------------------------------------------------------------------ simples (ruta rápida, sin plan compuesto)
    ("simple", "ventas", "facil", "¿Cuál fue el total facturado en octubre de 2026?", single(SI(OCT)), "simple", False),
    ("simple", "pedidos", "facil", "¿Cuántos pedidos se registraron en noviembre de 2026?", single(ORD(NOV)), "simple", False),
    ("simple", "contabilidad", "facil", "¿A cuánto llegaron los ingresos operativos de octubre de 2026?", single(ERI(OCT)), "simple", False),
    ("simple", "compras", "facil", "¿Cuánto se pagó a proveedores en noviembre de 2026?", single(PP(NOV)), "simple", False),
    # ------------------------------------------------------------------ aclaración
    ("aclaracion", "ventas", "medio", "Compara los cobros por medio de pago.", "SELECT 1 AS ninguno", "aclaracion", False),
    ("aclaracion", "contabilidad", "medio", "¿Cuánto varió la utilidad bruta?", "SELECT 1 AS ninguno", "aclaracion", False),
]


def slug(text) -> str:
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_") or "x"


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
    for part in ("desarrollo", "reservado"):
        others += [("modelo_r_compuestas", c["id"], c["pregunta"]) for c in
                   json.loads((ROOT / "eval" / "modelo_r_compuestas" / f"entrada_{part}.json").read_text(encoding="utf-8"))["casos"]]
    dsn = dotenv_values(base.SERVICE / ".env")["DATABASE_URL_READONLY"]
    casos, control, descartes = [], [], []
    with psycopg.connect(dsn, connect_timeout=15) as conn:
        conn.read_only = True
        assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        for i, (cat, modulo, nivel, pregunta, sql, esperado, grouped) in enumerate(CASOS, start=1):
            cid = f"CV2-{i:03d}"
            cur = conn.execute(sql)
            names = [c.name for c in cur.description]
            rows = [[base.jsonable(v) for v in r] for r in cur.fetchall()]
            if grouped:
                claves = {}
                for k, a, b in rows:
                    claves[f"c_{slug(k)}__p1"] = a
                    claves[f"c_{slug(k)}__p2"] = b
            else:
                claves = {n: v for n, v in zip(names, rows[0]) if n.startswith(("c_", "r_"))}
            comps = [v for k, v in claves.items() if k.startswith("c_")]
            if esperado in ("respondida", "simple") and all(v in (None, 0, "0", "0.00") for v in comps):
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
                          "historial": [], "esperado": esperado, "agrupada": grouped, "sql_referencia": sql, "columnas": names,
                          "filas": rows, "claves": claves})
        ident = conn.execute("SELECT now()::text, current_setting('transaction_read_only')").fetchone()
    rng = random.Random(SEED)
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for c in casos:
        by_cat[c["categoria"]].append(c)
    for cat in sorted(by_cat):
        group_ = by_cat[cat]
        rng.shuffle(group_)
        cut = (len(group_) + 1) // 2
        for j, c in enumerate(group_):
            c["particion"] = "reservado" if j < cut else "desarrollo"
    for part in ("desarrollo", "reservado"):
        sel = sorted((c for c in casos if c["particion"] == part), key=lambda c: c["id"])
        (HERE / f"referencias_{part}.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1), encoding="utf-8")
        entrada = {"descripcion": f"Consultas compuestas v2 ({part}); sin referencias.",
                   "casos": [{"id": c["id"], "modulo": c["modulo"], "dificultad": c["nivel"], "pregunta": c["pregunta"], "historial": []}
                             for c in sel]}
        (HERE / f"entrada_{part}.json").write_text(json.dumps(entrada, ensure_ascii=False, indent=1), encoding="utf-8")
    meta = {"proposito": "consultas compuestas v2 (identidad contable, filtros, agrupadas, rangos, simples)", "bd": {"now": ident[0], "read_only": ident[1]},
            "fecha_referencia_lima": FECHA_REFERENCIA, "semilla": SEED, "total": len(casos),
            "por_particion": dict(Counter(c["particion"] for c in casos)), "por_categoria": dict(Counter(c["categoria"] for c in casos)),
            "por_modulo": dict(Counter(c["modulo"] for c in casos)), "descartes": descartes,
            "definiciones": {"ultimos_seis_meses": "del 1 de junio de 2026 a la fecha de referencia", "trimestre_anterior": "julio-septiembre de 2026",
                             "desde_principios_de_año": "del 1 de enero de 2026 a la fecha de referencia"},
            "nota": "Construido y sellado antes de implementar las mejoras v2; los criterios de evaluación quedan fijos."}
    (HERE / "control_contaminacion.txt").write_text("\n".join(control) + "\n\nDescartes:\n" + "\n".join(f"{a}\t{b}" for a, b in descartes) + "\n", encoding="utf-8")
    (HERE / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    seal = "".join(f"{hashlib.sha256((HERE / f).read_bytes()).hexdigest()}  {f}\n" for f in ("referencias_desarrollo.json", "referencias_reservado.json"))
    (HERE / "SELLO.sha256").write_text(seal, encoding="utf-8")
    print("total", len(casos), meta["por_particion"], meta["por_categoria"])
    print("descartes", descartes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
