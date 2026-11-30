"""Validación final acotada (2026-11-30) tras las definiciones de negocio: 4 regresiones (F03, F06, F09, F16), variantes
nuevas para comprobar que las soluciones son generales y las 12 preguntas que ya eran correctas.

Requiere XiYanSQL (:8011) y FastAPI (:8002) con ``iniciar_ai_service.ps1 -Perfil final``. Referencias independientes de
solo lectura (``ejecutar_pruebas.run_ro``: transacción READ ONLY comprobada). Comprueba estado, ruta, período, unidades,
que la cifra PRINCIPAL coincide con la referencia y, en las agrupadas, que las filas del ``sql_validado`` (re-ejecutado en
solo lectura) coinciden con las de la referencia.

    cd ai-service
    .venv\\Scripts\\python.exe ..\\eval\\sql\\results\\modelo_r_final_20261130\\pruebas_funcionales\\validacion_final.py
"""

from __future__ import annotations

import json
import secrets
import sys
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ejecutar_pruebas import (  # noqa: E402
    CASES, LIMA, NOV, OCT, ROLE, SERVICE, UB, URL, USER_ID, default_modules, load_credentials,
    norm, numbers, period_ok, read_dotenv_keys, run_ro, sign_identity,
)

PREVIOUS = {c["id"]: c for c in CASES}
TREE = """WITH RECURSIVE t AS (SELECT id FROM accounting_account WHERE code = '{code}'
  UNION ALL SELECT c.id FROM accounting_account c JOIN t ON c.parent_id = t.id)"""


def ledger(code: str, period, nature: str = "deudora") -> str:
    """Saldo consolidado de la cuenta y su árbol (Libro Mayor), asientos registrados; naturaleza según el elemento."""
    signed = "SUM(jed.credit) - SUM(jed.debit)" if nature == "acreedora" else "SUM(jed.debit) - SUM(jed.credit)"
    return (TREE.format(code=code) + f" SELECT COALESCE({signed}, 0), COALESCE(SUM(jed.debit), 0), COALESCE(SUM(jed.credit), 0) "
            "FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id WHERE je.status = TRUE "
            f"AND jed.account_id IN (SELECT id FROM t) AND je.entry_date >= DATE '{period[0]}' AND je.entry_date < DATE '{period[1]}'")


def direct(code: str, period) -> str:
    return ("SELECT COALESCE(SUM(jed.debit), 0) - COALESCE(SUM(jed.credit), 0), COALESCE(SUM(jed.debit), 0), COALESCE(SUM(jed.credit), 0) "
            "FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id "
            f"WHERE je.status = TRUE AND aa.code = '{code}' AND je.entry_date >= DATE '{period[0]}' AND je.entry_date < DATE '{period[1]}'")


INGRESOS = """SELECT
  SUM(CASE WHEN aa.code LIKE '70%' AND aa.code NOT LIKE '709%' THEN jed.credit - jed.debit ELSE 0 END)
  - SUM(CASE WHEN aa.code LIKE '709%' THEN jed.debit - jed.credit ELSE 0 END)
  - SUM(CASE WHEN aa.code LIKE '74%' THEN jed.debit - jed.credit ELSE 0 END)
FROM journal_entry je JOIN journal_entry_detail jed ON jed.entry_id = je.id JOIN accounting_account aa ON aa.id = jed.account_id
WHERE je.status = TRUE AND LENGTH(aa.code) >= 2 AND je.entry_date >= DATE '{0}' AND je.entry_date < DATE '{1}'"""
CLOSED_BY_CHANNEL = ("SELECT so.order_type, SUM(oi.subtotal) FROM sales_order so JOIN order_item oi ON oi.order_id = so.id "
                     "WHERE so.status = 'Closed' AND so.ordered_at >= DATE '{0}' AND so.ordered_at < DATE '{1}' GROUP BY so.order_type")
REGRESION = [
    {**PREVIOUS["F03"], "grupo": "regresion", "ref": [CLOSED_BY_CHANNEL.format(*NOV)], "filas": True,
     "definicion": "vendido = pedidos Closed"},
    {**PREVIOUS["F06"], "grupo": "regresion", "unidad": None, "filas": True,
     "definicion": "salidas del kardex (inventory_movement 'Sale')"},
    {**PREVIOUS["F09"], "grupo": "regresion", "ruta": "metrica", "ref": [ledger("101", OCT)],
     "definicion": "cuenta 101 con sus divisionarias (Libro Mayor)"},
    {**PREVIOUS["F16"], "grupo": "regresion", "esperado": "FORECAST_NOT_SUPPORTED"},
]
VARIANTES = [
    {"id": "V01", "modulo": "ventas", "pregunta": "¿Cuánto se vendió por canal de pedido en octubre de 2026?", "periodo": OCT,
     "unidad": "PEN", "filas": True, "ref": [CLOSED_BY_CHANNEL.format(*OCT)], "definicion": "ventas realizadas"},
    {"id": "V02", "modulo": "pedidos", "pregunta": "¿Cuál fue el importe de los pedidos registrados en noviembre de 2026?",
     "periodo": NOV, "unidad": "PEN", "definicion": "pedidos registrados (sin Cancelled)",
     "ref": [f"SELECT COALESCE(SUM(oi.subtotal),0) FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status <> 'Cancelled' "
             f"AND so.ordered_at >= DATE '{NOV[0]}' AND so.ordered_at < DATE '{NOV[1]}'"]},
    {"id": "V03", "modulo": "pedidos", "pregunta": "¿Cuántos pedidos quedaron pendientes en noviembre de 2026?", "periodo": NOV,
     "unidad": "N", "definicion": "pedidos pendientes (ni Closed ni Cancelled)",
     "ref": [f"SELECT COUNT(*) FROM sales_order WHERE status NOT IN ('Closed','Cancelled') AND ordered_at >= DATE '{NOV[0]}' "
             f"AND ordered_at < DATE '{NOV[1]}'"]},
    {"id": "V04", "modulo": "inventario", "pregunta": "¿Cuántas unidades salieron del inventario por mermas en noviembre de 2026?",
     "periodo": NOV, "definicion": "kardex 'Shrinkage'",
     "ref": [f"SELECT COALESCE(SUM(quantity),0) FROM inventory_movement WHERE movement_type = 'Shrinkage' AND moved_at >= DATE '{NOV[0]}' "
             f"AND moved_at < DATE '{NOV[1]}'"]},
    {"id": "V05", "modulo": "ventas", "pregunta": "¿Cuántos platos se vendieron en noviembre de 2026?", "periodo": NOV,
     "definicion": "unidades vendidas (pedidos Closed), no kardex",
     "ref": [f"SELECT COALESCE(SUM(oi.quantity),0) FROM sales_order so JOIN order_item oi ON oi.order_id = so.id WHERE so.status = 'Closed' "
             f"AND so.ordered_at >= DATE '{NOV[0]}' AND so.ordered_at < DATE '{NOV[1]}'"]},
    {"id": "V06", "modulo": "contabilidad", "pregunta": "¿Cuál fue el saldo de la cuenta 401 en octubre de 2026?", "ruta": "metrica",
     "periodo": OCT, "unidad": "PEN", "ref": [ledger("401", OCT, "acreedora")], "definicion": "cuenta acreedora con divisionarias"},
    {"id": "V07", "modulo": "contabilidad", "pregunta": "¿Cuál fue el saldo de los movimientos registrados directamente en la cuenta 101 "
     "en octubre de 2026?", "ruta": "metrica", "periodo": OCT, "unidad": "PEN", "ref": [direct("101", OCT)],
     "definicion": "solo movimientos directos"},
    {"id": "V08", "modulo": "alcance", "pregunta": "¿Cuánto facturaremos en diciembre de 2026?", "ref": [],
     "esperado": "FORECAST_NOT_SUPPORTED"},
    {"id": "V09", "modulo": "ventas", "pregunta": "¿Cuánto se cobró en noviembre de 2026?", "periodo": NOV, "unidad": "PEN",
     "definicion": "cobros (sales_payment por paid_at)",
     "ref": [f"SELECT COALESCE(SUM(amount),0) FROM sales_payment WHERE paid_at >= DATE '{NOV[0]}' AND paid_at < DATE '{NOV[1]}'"]},
    {"id": "V10", "modulo": "contabilidad", "pregunta": "¿Cuáles fueron los ingresos operativos de octubre de 2026?", "ruta": "metrica",
     "periodo": OCT, "unidad": "PEN", "definicion": "ingresos contables (70 − 709 − 74)",
     "ref": [INGRESOS.format(*OCT)]},
]
CORRECTAS = [dict(PREVIOUS[i], grupo="previa") for i in ("F01", "F02", "F04", "F05", "F07", "F08", "F10", "F11", "F12", "F13", "F14", "F15")]
for case in VARIANTES:
    case["grupo"] = "variante"


def main() -> int:
    token, key, _, _ = load_credentials()
    modules = default_modules()
    dsn = read_dotenv_keys(SERVICE / ".env")["DATABASE_URL_READONLY"]  # nunca se imprime
    out, answers = [], []
    only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None  # p. ej. F09,V06: repetir solo esos casos
    suffix = "_reintento" if only else ""
    with httpx.Client(timeout=120) as client:
        for case in [c for c in (*REGRESION, *VARIANTES, *CORRECTAS) if only is None or c["id"] in only]:
            trace = f"val-{case['id'].lower()}-{secrets.token_hex(6)}"
            body = {"id_traza": trace, "usuario": {"id": USER_ID, "rol": ROLE}, "mensaje": case["pregunta"], "contexto": None,
                    "historial": [], "fecha_referencia_lima": datetime.now(LIMA).date().isoformat()}
            headers = {"Content-Type": "application/json", "X-Internal-Token": token, "X-ERP-Diagnostics": "1",
                       "X-ERP-Identity": sign_identity(key, user_id=USER_ID, trace_id=trace, modules=modules, now=time.time())}
            t0 = time.perf_counter()
            resp = client.post(URL, content=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers)
            ms = int((time.perf_counter() - t0) * 1000)
            data = resp.json() if resp.content else {}
            answers.append({"id": case["id"], "http": resp.status_code, "cuerpo": data})
            diag = data.get("diagnostico") or {}
            ref_rows = [run_ro(dsn, s) for s in case["ref"]]
            ref_nums = sorted(set(numbers([r for rows in ref_rows for r in rows])))
            cifras = data.get("cifras") or []
            got = [norm(Decimal(str(c["valor"]))) for c in cifras]
            checks: dict[str, object] = {}
            if case.get("no_respondida") or case.get("esperado"):
                checks["no_respondida"] = data.get("estado") != "respondida" and not cifras
                if case.get("esperado") == "FORECAST_NOT_SUPPORTED":
                    checks["texto_sin_pronostico"] = "No hago pronósticos" in (data.get("texto") or "")
            else:
                checks["respondida"] = data.get("estado") == "respondida"
                if not case.get("filas"):
                    # Cada valor de la referencia (total, componentes, diferencia…) está entre las cifras de la respuesta; los
                    # desgloses adicionales (por tipo de comprobante) no cuentan como error.
                    checks["referencia_en_cifras"] = bool(got) and all(any(abs(g - r) <= Decimal("0.01") for g in got) for r in ref_nums)
                if case.get("ruta"):
                    checks["ruta"] = diag.get("ruta") == case["ruta"]
                if case.get("unidad") and not case.get("filas"):
                    # En las agrupadas, c1 es el número de grupos devueltos (N); sus importes se comprueban fila a fila.
                    checks["unidad"] = all(c["unidad"] in (case["unidad"], "%") for c in cifras)
                if case.get("periodo"):
                    checks["periodo"] = period_ok((data.get("detalle") or {}).get("periodo") or diag.get("periodo") or {}, case["periodo"])
                if case.get("filas") and diag.get("sql_validado"):
                    pred = run_ro(dsn, diag["sql_validado"])
                    checks["filas_igual_referencia"] = sorted(numbers(pred)) == sorted(numbers(ref_rows[0]))
            ok = resp.status_code == 200 and all(v is True for v in checks.values())
            out.append({"id": case["id"], "grupo": case["grupo"], "modulo": case["modulo"], "pregunta": case["pregunta"],
                        "definicion": case.get("definicion"), "ok": ok, "comprobaciones": checks, "estado": data.get("estado"),
                        "ruta": diag.get("ruta"), "ajuste": diag.get("ajuste"), "periodo": (data.get("detalle") or {}).get("periodo"),
                        "cifras": [str(g) for g in got], "referencia": [str(n) for n in ref_nums], "ms": ms, "id_traza": trace,
                        "sql_validado": diag.get("sql_validado"), "texto": (data.get("texto") or "")[:400]})
            print(f"{case['id']} {'OK ' if ok else 'REV'} {resp.status_code} {data.get('estado')} ruta={diag.get('ruta')} "
                  f"ajuste={diag.get('ajuste')} {ms} ms {checks}", flush=True)
    (HERE / f"validacion_respuestas{suffix}.json").write_text(json.dumps(answers, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / f"validacion_resultados{suffix}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str),
                                                             encoding="utf-8")
    for g in ("regresion", "variante", "previa"):
        rows = [o for o in out if o["grupo"] == g]
        print(f"{g}: {sum(o['ok'] for o in rows)}/{len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
