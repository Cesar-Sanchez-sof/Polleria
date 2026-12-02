"""Medición LOCAL de la recuperación para la ruta libre (optimización RAG v2). Sin APIs ni Zilliz.

Corpus comparados:
- ``v1``: corpus aprobado de Milvus (erp_ai_rag_v1, 18 fragmentos: 4 tablas contables, relaciones, reglas, métricas).
- ``v1_modulos``: los 25 fragmentos de tablas que hoy recupera la ruta libre (solo para elegir tablas).
- ``v2``: knowledge/rag_v2_sql_knowledge.json (documentos tipados para el prompt).
Recuperadores: ``lexico``, ``hibrido`` (léxico + E5 ONNX, RRF) y, solo en v2, ``plan`` (híbrido filtrado por las tablas
y la operación del plan; aquí con las tablas y operaciones de la referencia = plan ideal, y además con el plan real de
la corrida C si se indica ``--trazas-c``).

Métricas por consulta (preguntas de eval/modelo_r_rag_v2, etiquetas de relevancia escritas a mano en RELEVANTES):
- Recall@3, Recall@5, Precision@5, MRR@5, nDCG@5 frente a los documentos v2 etiquetados (solo v2).
- Cobertura del conocimiento necesario, comparable entre corpus (texto de los k recuperados): tablas y columnas de la
  referencia, relaciones (las dos columnas de cada JOIN en un mismo documento) y reglas etiquetadas.
- Latencia de recuperación y tokens del texto que llegaría al prompt (tokenizer real de XiYanSQL si se indica).
Además: control de contaminación del corpus v2 frente al SQL Gold y preguntas del benchmark y frente a las referencias.

    set PYTHONPATH=src && .venv\\Scripts\\python.exe scripts\\eval\\medir_rag_v2_sql.py --salida <json> [--tokenizer <tokenizer.json>]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import subprocess
import time
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import sqlglot
from sqlglot import exp

from ai_service.knowledge.corpus import build_corpus, load_json
from ai_service.retrieval.factory import build_local_retriever
from ai_service.retrieval.sql_context import KNOWLEDGE_FILE, SqlContextSelector, load_sql_knowledge
from ai_service.sqlgen.modules import load_erp_modules

SERVICE = Path(__file__).resolve().parents[2]
ROOT = SERVICE.parent
KNOWLEDGE = SERVICE / "knowledge"
SET = ROOT / "eval" / "modelo_r_rag_v2" / "conjunto_completo.json"

RELEVANTES: dict[str, list[str]] = {
    "RAG-001": ["ventas_comprobante", "sql_conteo"], "RAG-002": ["ventas_facturacion", "sql_total_unico"],
    "RAG-004": ["sql_ranking", "ventas_comprobante", "sql_proyeccion"], "RAG-006": ["ventas_cobros_medio", "sql_nombre_no_id"],
    "RAG-007": ["sql_conteo", "sql_fechas"], "RAG-009": ["ventas_comprobante_pedido", "ventas_facturacion"],
    "RAG-014": ["ventas_producto_vendido", "ventas_importe_pedido", "sql_ranking", "ej_unidades_producto"],
    "RAG-015": ["ventas_importe_pedido", "ventas_estados_pedido", "sql_total_unico"],
    "RAG-016": ["ventas_pedidos_mesa", "sql_conteo"], "RAG-017": ["ventas_estado_plato", "sql_conteo"],
    "RAG-018": ["ventas_estados_pedido", "sql_conteo"],
    "RAG-019": ["sql_promedio_por_entidad", "ventas_importe_pedido", "ej_promedio_pedido"],
    "RAG-020": ["ventas_estados_pedido", "sql_conteo"], "RAG-021": ["sql_sin_movimientos", "inv_tipos_producto", "ej_sin_ventas"],
    "RAG-022": ["ventas_producto_vendido", "ventas_importe_pedido"], "RAG-023": ["sql_conteo"],
    "RAG-024": ["sql_conteo", "sql_total_unico"],
    "RAG-025": ["compras_factura_proveedor", "compras_facturadas", "sql_nombre_no_id"], "RAG-026": ["compras_facturadas"],
    "RAG-028": ["compras_ordenes_proveedor", "sql_total_unico"], "RAG-030": ["compras_ordenes_proveedor", "sql_ranking"],
    "RAG-031": ["compras_informales"], "RAG-032": ["compras_lineas_orden"], "RAG-033": ["sql_conteo", "compras_facturadas"],
    "RAG-034": ["compras_informales"], "RAG-035": ["compras_pagos", "sql_conteo"],
    "RAG-037": ["inv_stock", "inv_tipos_producto"], "RAG-038": ["inv_valorizacion"], "RAG-039": ["inv_merma", "inv_kardex"],
    "RAG-040": ["inv_kardex", "sql_conteo"], "RAG-041": ["inv_recetas"], "RAG-042": ["inv_tipos_producto", "sql_conteo"],
    "RAG-043": ["inv_valorizacion", "sql_ranking", "inv_tipos_producto"], "RAG-045": ["inv_kardex"],
    "RAG-046": ["inv_tipos_producto"], "RAG-047": ["inv_tipos_producto", "sql_conteo"], "RAG-048": ["sql_conteo"],
    "RAG-050": ["caja_sesiones", "sql_conteo"], "RAG-052": ["caja_movimientos"], "RAG-055": ["caja_movimientos", "sql_conteo"],
    "RAG-056": ["caja_sesiones"], "RAG-058": ["caja_ultima_sesion", "sql_ranking"],
    "RAG-059": ["ventas_comprobante_caja", "sql_conteo"], "RAG-060": ["conta_movimientos", "conta_asientos", "sql_conteo"],
    "RAG-061": ["conta_movimientos"], "RAG-062": ["conta_asientos"], "RAG-063": ["sql_conteo"],
    "RAG-064": ["conta_movimientos", "sql_having"], "RAG-065": ["conta_origen", "conta_asientos"],
    "RAG-066": ["conta_jerarquia", "conta_movimientos"], "RAG-067": ["sql_conteo"],
    "RAG-068": ["sql_serie_mensual", "conta_movimientos"], "RAG-069": ["conta_asientos"], "RAG-070": ["conta_periodos"],
    "RAG-071": ["conta_movimientos", "sql_ranking"],
}
RULE_TYPES = {"restriccion", "regla", "indicador", "formula", "estado", "jerarquia", "sinonimo"}


def ref_needs(sql: str) -> dict:
    tree = sqlglot.parse_one(sql, read="postgres")
    aliases = {t.alias_or_name: t.name for t in tree.find_all(exp.Table)}
    tables = set(aliases.values())
    columns = {c.name for c in tree.find_all(exp.Column) if c.name not in ("*",) and c.table in aliases or not c.table}
    columns = {c for c in columns if any(c == col.name for t in tables for col in MODULES.tables.get(t, ()).columns)} if MODULES else columns
    relations = []
    for join in tree.find_all(exp.Join):
        cond = join.args.get("on")
        for eq in (cond.find_all(exp.EQ) if cond is not None else []):
            if isinstance(eq.this, exp.Column) and isinstance(eq.expression, exp.Column):
                relations.append((f"{aliases.get(eq.this.table, eq.this.table)}.{eq.this.name}",
                                  f"{aliases.get(eq.expression.table, eq.expression.table)}.{eq.expression.name}"))
    ops = set()
    up = sql.upper()
    if re.search(r"\b(SUM|COUNT|AVG)\(", up):
        ops.add("aggregate")
    if "LIMIT" in up:
        ops.add("ranking")
    if "DATE_TRUNC" in up:
        ops.add("timeseries")
    if "GROUP BY" in up or not ops:
        ops.add("list")
    return {"tablas": tables, "columnas": columns, "relaciones": relations, "operaciones": ops}


MODULES = load_erp_modules(KNOWLEDGE / "erp_modules_v1.json")


def covered(texts: list[str], needs: dict, rules: list[str], got_ids: list[str]) -> dict:
    joined = " ".join(texts).lower()
    t = [x for x in needs["tablas"] if re.search(rf"\b{x}\b", joined)]
    c = [x for x in needs["columnas"] if re.search(rf"\b{x}\b", joined)]
    r = [p for p in needs["relaciones"] if any(p[0].split(".")[1] in d.lower() and p[1].split(".")[1] in d.lower()
                                               and p[0].split(".")[0] in d.lower() and p[1].split(".")[0] in d.lower() for d in texts)]
    rr = [x for x in rules if x in got_ids]
    frac = lambda a, b: (len(a) / len(b)) if b else None  # noqa: E731
    return {"tablas": frac(t, needs["tablas"]), "columnas": frac(c, needs["columnas"]),
            "relaciones": frac(r, needs["relaciones"]), "reglas": frac(rr, rules)}


def ranking_metrics(got: list[str], rel: list[str]) -> dict:
    rel_set = set(rel)
    hits = [1 if g in rel_set else 0 for g in got]
    dcg = sum(h / math.log2(i + 2) for i, h in enumerate(hits[:5]))
    idcg = sum(1 / math.log2(i + 2) for i in range(min(5, len(rel_set))))
    mrr = next((1 / (i + 1) for i, h in enumerate(hits[:5]) if h), 0.0)
    return {"recall@3": len(rel_set & set(got[:3])) / len(rel_set), "recall@5": len(rel_set & set(got[:5])) / len(rel_set),
            "precision@5": sum(hits[:5]) / 5, "mrr@5": mrr, "ndcg@5": dcg / idcg if idcg else 0.0}


def mean(values) -> float | None:
    vals = [v for v in values if v is not None]
    return round(statistics.mean(vals), 3) if vals else None


def contamination(docs) -> dict:
    bench = json.loads(subprocess.run(["git", "show", "245c50ad:eval/sql/benchmark_cases_350.json"], cwd=ROOT,
                                      capture_output=True, check=True).stdout)["casos"]
    cases = json.loads(SET.read_text(encoding="utf-8"))["casos"]
    norm = lambda s: re.sub(r"\s+", " ", re.sub(r"\b(\w+)\.", "", s.lower())).strip()  # noqa: E731  (sin alias)
    out = {"vs_gold_350": [], "vs_referencias": []}
    for d in docs:
        text = d.evidencia
        sql_part = text.split("Example: ", 1)[1] if text.startswith("Example: ") else None
        if sql_part:
            best = max(bench, key=lambda c: SequenceMatcher(None, norm(sql_part), norm(c["sql_gold"])).ratio())
            out["vs_gold_350"].append({"doc": d.id, "gold": best["id"],
                                       "similitud_sql": round(SequenceMatcher(None, norm(sql_part), norm(best["sql_gold"])).ratio(), 2)})
            ref = max(cases, key=lambda c: SequenceMatcher(None, norm(sql_part), norm(c["sql_referencia"])).ratio())
            out["vs_referencias"].append({"doc": d.id, "caso": ref["id"], "particion": ref["particion"],
                                          "similitud_sql": round(SequenceMatcher(None, norm(sql_part), norm(ref["sql_referencia"])).ratio(), 2)})
        qbest = max(bench, key=lambda c: SequenceMatcher(None, d.texto.lower(), c["pregunta"].lower()).ratio())
        sim = SequenceMatcher(None, d.texto.lower(), qbest["pregunta"].lower()).ratio()
        if sim > 0.6:
            out.setdefault("texto_vs_preguntas_350", []).append({"doc": d.id, "pregunta": qbest["id"], "similitud": round(sim, 2)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    ap.add_argument("--tokenizer", default=None)
    ap.add_argument("--trazas-c", default=None, help="trazas de la corrida C (plan real): contexto_candidatos por caso")
    ap.add_argument("--resultados-c", default=None)
    a = ap.parse_args()
    tok = None
    if a.tokenizer:
        from tokenizers import Tokenizer

        tok = Tokenizer.from_file(a.tokenizer)
    ntok = (lambda s: len(tok.encode(s).ids)) if tok else (lambda s: round(len(s) / 3.6))  # noqa: E731

    cases = json.loads(SET.read_text(encoding="utf-8"))["casos"]
    docs = load_sql_knowledge(KNOWLEDGE / KNOWLEDGE_FILE)
    v1 = build_corpus(*(load_json(KNOWLEDGE / f) for f in ("erp_schema_metadata.json", "glossary_v1.json", "rules_v1.json",
                                                           "metrics_v1.json", "sql_examples_v1.json")))
    corpora = {"v1": v1, "v1_modulos": MODULES.fragments(), "v2": [d.fragment() for d in docs]}
    prompt_text = {f"v2:{d.id}": d.evidencia for d in docs}
    report: dict = {"consultas": len(cases), "corpus": {k: len(v) for k, v in corpora.items()}, "configuraciones": {}}
    real_plan: dict[str, list[str]] = {}
    if a.trazas_c and a.resultados_c:
        by_trace = {json.loads(l)["id_traza"]: json.loads(l) for l in Path(a.trazas_c).read_text(encoding="utf-8").splitlines() if l.strip()}
        for line in Path(a.resultados_c).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            p = (by_trace.get(r["id_traza"]) or {}).get("prompt_sql") or {}
            if "contexto_candidatos" in p:
                real_plan[r["id"]] = p["contexto_candidatos"]
    for name, fragments in corpora.items():
        modes = ["lexico", "hibrido"] + (["plan_ideal", "plan_prio_ideal"] + (["plan_real"] if real_plan else []) if name == "v2" else [])
        for mode in modes:
            retriever, label = build_local_retriever(fragments, "lexico" if mode == "lexico" else "semantico")
            selector = (SqlContextSelector(docs, retriever, mode="plan_prio" if mode.startswith("plan_prio") else "plan", k=5)
                        if mode.startswith("plan") else None)
            retriever.retrieve("warm up", 1)
            rows, lat = [], []
            for c in cases:
                needs = ref_needs(c["sql_referencia"])
                started = time.perf_counter()
                if mode in ("plan_ideal", "plan_prio_ideal"):
                    got_docs = selector.select(c["pregunta"], sorted(needs["tablas"]), {"intent": sorted(needs["operaciones"])[0],
                                                                                         "metrics": ["total"] if "aggregate" in needs["operaciones"] else [],
                                                                                         "limit": 1 if "ranking" in needs["operaciones"] else None})
                    got = [f"v2:{d.id}" for d in got_docs]
                elif mode == "plan_real":
                    if c["id"] not in real_plan:
                        continue
                    got = [f"v2:{i}" for i in real_plan[c["id"]]]
                else:
                    got = [f.fuente for f in retriever.retrieve(c["pregunta"], 5)]
                lat.append((time.perf_counter() - started) * 1000)
                by_id = {f.fuente: f for f in fragments}
                texts = [by_id[g].contenido for g in got if g in by_id]
                ids = [g.removeprefix("v2:") for g in got]
                rules = [r for r in RELEVANTES[c["id"]] if next((d.tipo for d in docs if d.id == r), "") in RULE_TYPES]
                row = {"id": c["id"], "modulo": c["modulo"], "particion": c["particion"],
                       "cobertura": covered(texts, needs, rules if name == "v2" else [], ids),
                       "tokens_prompt": sum(ntok(prompt_text.get(g, by_id[g].evidencia_modelo or by_id[g].contenido)) for g in got if g in by_id)}
                if name == "v2":
                    row["ranking"] = ranking_metrics(ids, RELEVANTES[c["id"]])
                    row["recuperados"] = ids
                rows.append(row)

            def agg(sel):
                out = {f"cobertura_{k}": mean(r["cobertura"][k] for r in sel) for k in ("tablas", "columnas", "relaciones", "reglas")}
                if name == "v2":
                    out.update({k: mean(r["ranking"][k] for r in sel) for k in ("recall@3", "recall@5", "precision@5", "mrr@5", "ndcg@5")})
                out["tokens_prompt_media"] = mean(r["tokens_prompt"] for r in sel)
                out["n"] = len(sel)
                return out

            entry = {"recuperador": label, "latencia_ms_media": round(statistics.mean(lat), 2) if lat else None,
                     "global": agg(rows), "desarrollo": agg([r for r in rows if r["particion"] == "desarrollo"]),
                     "por_modulo": {m: agg([r for r in rows if r["modulo"] == m]) for m in sorted({r["modulo"] for r in rows})},
                     "detalle": rows}
            report["configuraciones"][f"{name}_{mode}"] = entry
            g = entry["global"]
            print(f"{name:11} {mode:10} n={g['n']:2} tablas={g['cobertura_tablas']} columnas={g['cobertura_columnas']} "
                  f"relaciones={g['cobertura_relaciones']} reglas={g['cobertura_reglas']} R@3={g.get('recall@3')} R@5={g.get('recall@5')} "
                  f"P@5={g.get('precision@5')} MRR={g.get('mrr@5')} nDCG={g.get('ndcg@5')} tok={g['tokens_prompt_media']} ms={entry['latencia_ms_media']}")
    report["contaminacion"] = contamination(docs)
    Path(a.salida).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
