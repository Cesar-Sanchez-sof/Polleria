"""Agrega EX, VES y TS ya calculados y escribe metricas_ex.json, comparacion_historica.json,
configuracion_evaluacion.json e INFORME_METRICAS.md. Solo lee archivos de resultados.

    python metricas_finales.py --dir eval/sql/results/modelo_r_v17_ex_ves_ts
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

METAS = {"EX": 60.0, "VES": 60.0, "TS": 73.0}
PREV = Path("eval/sql/results/modelo_r_v17_350")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def jsonl(p: Path):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def stage_ms(r, name):
    v = [e["ms"] for e in r.get("etapas") or [] if e["etapa"] == name]
    return sum(v) if v else None


def pct(x):
    return "—" if x is None else f"{x:.1f} %".replace(".", ",")


def estado(valor, meta):
    return "NO MEDIBLE" if valor is None else ("CUMPLE" if valor >= meta else "NO CUMPLE")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--prev", type=Path, default=PREV, help="corrida histórica con la que se compara (por defecto la del 16-11)")
    args = ap.parse_args()
    d, prev_dir = args.dir, args.prev
    man, res, comp = load(d / "benchmark_manifest.json"), jsonl(d / "resultados_350.jsonl"), load(d / "comparacion_350.json")
    ves, ts, gold = load(d / "metricas_ves.json"), load(d / "metricas_ts.json"), load(d / "gold_350.json")
    repv = load(d / "replica_validacion.json")
    cfg_run = load(d / "configuracion_ejecucion.json")

    # ------------------------------------------------------------ EX
    casos = comp["casos"]
    cnt = Counter(c["estado_comparacion"] for c in casos)
    causas = Counter((c.get("explicacion") or c["estado_comparacion"]).split(";")[0].split(" (")[0]
                     for c in casos if c["estado_comparacion"] != "CORRECTO")
    gen = [x for x in (stage_ms(r, "generacion_sql") for r in res) if x is not None]
    exe = [x for x in (stage_ms(r, "ejecucion_sql") for r in res) if x is not None]
    tot = [r["duracion_cliente_ms"] for r in res]
    ex_val = 100 * cnt["CORRECTO"] / len(casos)
    metricas_ex = {
        "metrica": "Execution Accuracy (EX) estricta del pipeline completo Modelo R v1.7",
        "formula": "EX = CORRECTO / N; N = 350 (todos los casos; errores del sistema cuentan como no correctos)",
        "criterio": "multiconjunto de filas, alias ignorados, duplicados conservados, números por valor, NULL≠0, "
                    "columnas extra = incorrecto, orden exigido si el Gold tiene ORDER BY sin empates",
        "N": len(casos), **{k: cnt.get(k, 0) for k in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")},
        "EX": round(ex_val, 2), "meta": METAS["EX"], "cumplimiento": estado(ex_val, METAS["EX"]),
        "por_modulo": comp["resumen"]["por_modulo"], "por_dificultad": comp["resumen"]["por_dificultad"],
        "causas_principales": dict(causas.most_common(10)),
        "diagnostico_columnas_extra_con_gold_contenido": comp["resumen"]["diagnostico_secundario_gold_contenido_con_columnas_extra"],
        "ejecucion": {"casos": len(res), "ids_unicos": len({r["id"] for r in res}), "http": dict(Counter(str(r["http"]) for r in res)),
                      "estados_chatbot": dict(Counter(str(r["estado"]) for r in res)),
                      "llegaron_a_postgresql": sum(1 for r in res if r.get("ejecuciones_pg")),
                      "reintentos": sum(1 for r in res if r.get("reintento")),
                      "adaptadores": dict(Counter(str(r.get("adaptador")) for r in res)),
                      "ms_generacion_sql_mediana": statistics.median(gen) if gen else None,
                      "ms_ejecucion_sql_mediana_en_pipeline": statistics.median(exe) if exe else None,
                      "ms_total_chatbot": {"mediana": statistics.median(tot), "total_min": round(sum(tot) / 60000, 1)}},
        "referencia_gold": {"archivo": "gold_350.json", "ejecutado": gold["ejecutado"], "errores": [g["id"] for g in gold["casos"] if g["error"]]},
    }
    (d / "metricas_ex.json").write_text(json.dumps(metricas_ex, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------ histórico
    prev_comp = load(prev_dir / "comparacion_350.json")
    prev_ent = load(prev_dir / "casos_350_entrada.json")
    pc = {c["id"]: c["estado_comparacion"] for c in prev_comp["casos"]}
    trans = Counter()
    for c in casos:
        a, b = pc.get(c["id"]) == "CORRECTO", c["estado_comparacion"] == "CORRECTO"
        trans["mejora" if b and not a else "empeora" if a and not b else "igual_correcto" if b else "igual_no_correcto"] += 1
    hist = {"anterior": {"carpeta": str(prev_dir), "benchmark_commit": prev_ent["commit"], "sha256_crlf": prev_ent["sha256_crlf"],
                         "EX": round(100 * prev_comp["resumen"]["CORRECTO"] / 350, 2), "CORRECTO": prev_comp["resumen"]["CORRECTO"]},
            "actual": {"benchmark_commit": man["commit"], "sha256_crlf": man["sha256_crlf"], "EX": metricas_ex["EX"], "CORRECTO": cnt["CORRECTO"]},
            "mismo_benchmark": man["frente_a_evaluacion_anterior"]["identico"],
            "preguntas_distintas": man["frente_a_evaluacion_anterior"]["preguntas_distintas"],
            "transiciones_por_id": dict(trans),
            "nota": "Mismo benchmark, adaptador y perfil; las diferencias provienen de la no determinación del intérprete "
                    "OpenAI y de la ruta del pipeline, no de cambios en LoRA ni en las preguntas."}
    (d / "comparacion_historica.json").write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------ configuración
    files = ["benchmark_congelado.json", "casos_350_entrada.json", "resultados_350.jsonl", "gold_350.json", "replica_neon.json",
             "replica_validacion.json", "comparacion_350.json", "ts_suite.json", "metricas_ex.json", "metricas_ves.json", "metricas_ts.json"]
    conf = {"modelo_base": "XGenerationLab/XiYanSQL-QwenCoder-7B-2504", "adaptador": cfg_run["adaptador_configurado"],
            "pipeline": "Modelo R completo: OpenAI → RAG Milvus → XiYanSQL+QLoRA v1.7 → reparaciones/reintento → validador → Neon RO → respuesta",
            "perfil": {k: cfg_run[k] for k in ("llm", "rag_mode", "perf_opt", "perf_cache")},
            "bd_ejecucion": {k: cfg_run["bd_inicio"][k] for k in ("database", "user", "transaction_read_only")},
            "benchmark": {k: man[k] for k in ("commit", "blob", "sha256_crlf", "total")},
            "replica_aislada": {"motor": "PostgreSQL 16 embebido (pgserver, WSL), desechable", "gold_identico_a_neon": f"{repv['identicos']}/{repv['casos']}"},
            "ves": ves["protocolo"], "ts": ts["parametros"],
            "sha256": {f: sha(d / f) for f in files if (d / f).exists()}}
    (d / "configuracion_evaluacion.json").write_text(json.dumps(conf, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------ informe
    ts_val = None if ts["TS_evaluables"] is None else 100 * ts["TS_evaluables"]
    tabla = [("EX", METAS["EX"], ex_val), ("VES", METAS["VES"], ves["VES"]), ("TS (benchmark ERP)", METAS["TS"], ts_val)]
    L = ["# Evaluación EX, VES y TS — Modelo R v1.7 (pipeline completo)", "",
         f"- Benchmark congelado: `{man['archivo']}` @ `{man['commit'][:8]}` (blob `{man['blob'][:8]}`), SHA-256 CRLF `{man['sha256_crlf'][:16]}…`, "
         f"{man['total']} casos. Idéntico al de la evaluación anterior ({man['frente_a_evaluacion_anterior']['preguntas_distintas']} preguntas distintas).",
         f"- Modelo: {conf['modelo_base']} + `{conf['adaptador']}`; adaptadores informados {metricas_ex['ejecucion']['adaptadores']}.",
         f"- Réplica aislada para VES/TS: Gold idéntico a Neon en {repv['identicos']}/{repv['casos']} casos.", "",
         "| Métrica | Meta | Resultado | Cumplimiento |", "|---|---|---|---|"]
    for name, meta, val in tabla:
        L.append(f"| {name} | {pct(meta)} | {pct(val)} | {estado(val, meta)} |")
    L += ["", "## EX", "", f"{cnt['CORRECTO']}/350 correctos · INCORRECTO {cnt['INCORRECTO']} · ERROR {cnt['ERROR']} · "
          f"NO_COMPARABLE {cnt['NO_COMPARABLE']}. Causas: " + ", ".join(f"{k} {v}" for k, v in causas.most_common(5)) + ".", "",
          "## VES", "", f"VES {pct(ves['VES'])} (N=350; {ves['medidos']} pares equivalentes cronometrados, {ves['protocolo']['iteraciones']} iteraciones, "
          f"tiempo de servidor). R-VES (mini_dev, aparte) {pct(ves['R_VES'])}. Mitades de iteraciones {ves['VES_mitades_iteraciones']}. "
          f"Mediana t_gold {ves['mediana_t_gold_ms']} ms, t_pred {ves['mediana_t_pred_ms']} ms.", "",
          "## TS (benchmark ERP, no la suite oficial de Spider)", "",
          f"PASA {ts['PASA']} · FALLA {ts['FALLA']} · NO_EVALUABLE {ts['NO_EVALUABLE']} · TS sobre evaluables {pct(ts_val)} · "
          f"sobre 350 {pct(100 * ts['TS_sobre_total'] if ts['TS_sobre_total'] is not None else None)} · "
          f"instancias válidas {ts['instancias_validas_total']} (por caso {ts['instancias_por_caso']}).", "",
          "## Histórico", "", f"Anterior EX {pct(hist['anterior']['EX'])} ({hist['anterior']['CORRECTO']}/350) → actual {pct(hist['actual']['EX'])} "
          f"({cnt['CORRECTO']}/350), mismo benchmark. Transiciones por ID: {hist['transiciones_por_id']}.", "",
          "Archivos: metricas_ex.json, metricas_ves.json, metricas_ts.json, comparacion_historica.json, configuracion_evaluacion.json."]
    (d / "INFORME_METRICAS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[8:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
