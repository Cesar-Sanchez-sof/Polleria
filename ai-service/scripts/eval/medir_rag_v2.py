"""Medición LOCAL de recuperación: corpus v1 (aprobado, el de Milvus) frente a v2 (v1 + reglas verificadas,
PCGE y tablas de los 7 módulos). Sin Zilliz ni APIs: léxico + E5 ONNX en CPU (``build_local_retriever``).

Las consultas y sus documentos relevantes se redactaron a partir del inventario de reglas (no del benchmark).
Métricas: cobertura (la respuesta existe en el corpus), Recall@5 y MRR@5 (``retrieval.metrics``).

    set PYTHONPATH=src && .venv\\Scripts\\python.exe scripts\\eval\\medir_rag_v2.py --salida <archivo.json>
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from ai_service.knowledge.corpus import build_corpus, load_json
from ai_service.metrics.accounting import ELEMENT_NATURE, ELEMENTS
from ai_service.orchestrator.ports import Fragment
from ai_service.retrieval.factory import build_local_retriever
from ai_service.retrieval.metrics import evaluate
from ai_service.sqlgen.modules import load_erp_modules

SERVICE = Path(__file__).resolve().parents[2]
KNOWLEDGE = SERVICE / "knowledge"
SEED = SERVICE.parent / "prisma" / "seed-accounts.ts"

# (consulta, fuentes relevantes en v1 ∪ v2)
QUERIES: list[tuple[str, list[str]]] = [
    ("ingreso total de operaciones", ["regla2:er_ingresos_operativos"]),
    ("ingresos de actividades ordinarias del mes", ["regla2:er_ingresos_operativos"]),
    ("total de ingresos de la cuenta 7", ["regla2:pcge_elemento_vs_cuenta", "pcge:7"]),
    ("qué incluye la clase 7 del plan contable", ["regla2:pcge_elemento_vs_cuenta", "pcge:7"]),
    ("saldo de la cuenta 70 y sus subcuentas", ["regla2:pcge_elemento_vs_cuenta", "pcge:70"]),
    ("costo de ventas del periodo", ["regla2:er_costo_ventas", "pcge:69"]),
    ("utilidad bruta y margen bruto", ["regla2:er_utilidad_bruta"]),
    ("utilidad operativa de la empresa", ["regla2:er_utilidad_operativa"]),
    ("resultado del ejercicio o utilidad neta", ["regla2:er_utilidad_neta"]),
    ("por qué el dashboard muestra otra utilidad que el estado de resultados", ["regla2:dash_definicion_distinta"]),
    ("saldo deudor o acreedor de una cuenta", ["regla2:pcge_naturaleza", "rule:naturaleza-saldo"]),
    ("las devoluciones sobre ventas restan de los ingresos", ["regla2:pcge_naturaleza", "regla2:er_ingresos_operativos"]),
    ("total del debe de una cuenta en el mes", ["metric:total-debe"]),
    ("total del haber de una cuenta", ["metric:total-haber"]),
    ("asientos anulados en el libro mayor", ["regla2:libro_mayor_anulados", "metric:asiento-registrado"]),
    ("diferencia entre facturación y cobros", ["regla2:ventas_cobros", "regla2:ventas_facturacion"]),
    ("ventas facturadas sin IGV", ["regla2:ventas_facturacion", "modulo:sales_invoice"]),
    ("IGV de las ventas del mes", ["regla2:ventas_facturacion", "modulo:sales_invoice"]),
    ("dinero cobrado por medio de pago", ["regla2:ventas_cobros", "modulo:sales_payment", "modulo:payment_type"]),
    ("facturas pendientes de cobro", ["regla2:ventas_pendiente_cobro"]),
    ("compras a proveedores con comprobante", ["regla2:compras_facturadas", "modulo:purchase_invoice"]),
    ("IGV crédito fiscal de compras", ["regla2:compras_facturadas", "pcge:40"]),
    ("cuánto debemos a los proveedores", ["regla2:compras_obligaciones", "modulo:purchase_payment"]),
    ("pagos realizados a proveedores", ["regla2:compras_obligaciones", "modulo:purchase_payment"]),
    ("gastos de alquiler luz y agua", ["regla2:gastos_operativos", "modulo:informal_purchase"]),
    ("valor del inventario al costo promedio", ["regla2:inventario_valorizacion", "modulo:product"]),
    ("costo promedio ponderado de un insumo", ["regla2:inventario_valorizacion"]),
    ("entradas y salidas del kardex", ["regla2:inventario_movimientos", "modulo:inventory_movement"]),
    ("mermas de inventario", ["regla2:inventario_movimientos", "modulo:inventory_movement"]),
    ("productos por debajo del stock mínimo", ["regla2:inventario_minimo", "modulo:product"]),
    ("ingresos y egresos de caja", ["regla2:caja_movimientos", "modulo:cash_movement"]),
    ("faltante o sobrante en el arqueo de caja", ["regla2:caja_movimientos", "modulo:cash_session"]),
    ("monto esperado de la sesión de caja", ["regla2:caja_movimientos", "modulo:cash_session"]),
    ("importe de los pedidos para llevar", ["regla2:pedidos_importes", "modulo:sales_order", "modulo:order_item"]),
    ("pedidos cancelados", ["regla2:pedidos_importes", "modulo:sales_order"]),
    ("platos más vendidos por unidades", ["modulo:order_item"]),
]


def pcge_fragments() -> list[Fragment]:
    """Elementos (PCGE 2019) y cuentas del plan del ERP (solo códigos y nombres del seed, sin movimientos)."""
    out = [Fragment(tipo="regla", fuente=f"pcge:{code}", version="pcge-2019",
                    contenido=f"Elemento {code} del PCGE: {name}. Naturaleza {ELEMENT_NATURE[code]}. "
                              f"Incluye todas las cuentas cuyo código empieza por {code}.")
           for code, name in ELEMENTS.items()]
    accounts = re.findall(r'\["(\d{2,3})",\s*"([^"]+)",\s*"([^"]+)"', SEED.read_text(encoding="utf-8"))
    by_two: dict[str, list[str]] = {}
    for code, name, _type in accounts:
        by_two.setdefault(code[:2], []).append(f"{code} {name}")
    for two, names in sorted(by_two.items()):
        out.append(Fragment(tipo="regla", fuente=f"pcge:{two}", version="pcge-2019",
                            contenido=f"Cuenta {two} del plan contable del ERP y sus subcuentas: {'; '.join(names)}. "
                                      f"Elemento {two[0]} ({ELEMENTS.get(two[0], '')})."))
    return out


def corpora() -> dict[str, list[Fragment]]:
    base = [load_json(KNOWLEDGE / "erp_schema_metadata.json"), load_json(KNOWLEDGE / "glossary_v1.json"),
            load_json(KNOWLEDGE / "rules_v1.json"), load_json(KNOWLEDGE / "metrics_v1.json"),
            load_json(KNOWLEDGE / "sql_examples_v1.json")]
    v1 = build_corpus(*base)
    rules = load_json(KNOWLEDGE / "business_rules_v2.json")
    extra = [Fragment(tipo="regla", fuente=f"regla2:{r['id']}", version=rules["version"],
                      contenido=f"{r['indicador']}. {r['texto']} Fórmula: {r['formula']}.") for r in rules["reglas"]]
    modules = load_erp_modules(KNOWLEDGE / "erp_modules_v1.json").fragments()
    return {"v1": v1, "v2": v1 + extra + pcge_fragments() + modules}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()
    report: dict[str, object] = {"consultas": len(QUERIES)}
    for name, fragments in corpora().items():
        ids = {f.fuente for f in fragments}
        items = [{"id": f"Q{i:02d}", "pregunta": q, "fragmentos_relevantes": [r for r in rel if r in ids]}
                 for i, (q, rel) in enumerate(QUERIES, start=1)]
        covered = [i for i in items if i["fragmentos_relevantes"]]
        for mode in ("lexico", "hibrido"):
            retriever, label = build_local_retriever(fragments, mode)
            started = time.perf_counter()
            result = evaluate(covered, lambda q, k: [f.fuente for f in retriever.retrieve(q, k)], 5) if covered else None
            ms = int((time.perf_counter() - started) * 1000)
            # Recall@5 y MRR sobre TODAS las consultas (las no cubiertas cuentan 0: el corpus no tiene la respuesta).
            n = len(items)
            recall_all = (result.recall_at_k * len(covered) / n) if result else 0.0
            mrr_all = (result.mrr * len(covered) / n) if result else 0.0
            report[f"{name}_{mode}"] = {
                "fragmentos": len(fragments), "cobertura": f"{len(covered)}/{n}",
                "recall@5_cubiertas": round(result.recall_at_k, 3) if result else None,
                "mrr@5_cubiertas": round(result.mrr, 3) if result else None,
                "recall@5_total": round(recall_all, 3), "mrr@5_total": round(mrr_all, 3), "ms": ms, "recuperador": label,
            }
    Path(args.salida).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
