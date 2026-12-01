"""Valid Efficiency Score (VES clásico de BIRD) y R-VES (mini_dev) sobre la réplica aislada del benchmark ERP.

Fórmula (BIRD, Li et al. 2023; bird-bench/mini_dev evaluation/evaluation_ves.py):
    VES = 100 · (1/N) · Σₙ 1(Vₙ = V̂ₙ) · √(time_ratioₙ),   N = todos los casos (los incorrectos aportan 0)
    time_ratioₙ = media, tras limpiar atípicos (media ± 3σ, clean_abnormal), de t_gold/t_pred por iteración.
R-VES (mini_dev): recompensa por tramos de time_ratio (≥2→1.25, [1,2)→1, [0.5,1)→0.75, [0.25,0.5)→0.5, resto→0.25;
    incorrecto→0) y, como en su código, total += √(recompensa)·100; R-VES = total / N. Se informa aparte, no como VES.

Adaptación documentada (no es el script oficial; el oficial usa SQLite/psycopg2 con tiempo de reloj del cliente):
  - Motor: PostgreSQL 16 embebido y aislado con la réplica exacta del benchmark (Gold idéntico a Neon en 350/350).
  - Tiempo = Planning Time + Execution Time del servidor (EXPLAIN (ANALYZE, TIMING OFF, SUMMARY ON)): sin red,
    cliente, OpenAI ni GPU.
  - Equivalencia 1(V=V̂): clasificación EX estricta del caso (comparacion_350.json), más que la igualdad de conjuntos
    de BIRD; se re-verifica en la réplica.
  - 3 calentamientos; ITER=100 iteraciones con orden Gold/predicción alternado; timeout por consulta.

    ves_erp.py --dir <dir> --comparacion comparacion_350.json
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import statistics
import sys
from collections import Counter

import psycopg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comparar_modelo_r_60 import compare, gold_dicts  # noqa: E402
from replica_pg import db_uri, run_ro  # noqa: E402

ITER, WARMUP, TIMEOUT_MS = 100, 3, 10_000


def server_ms(conn, sql: str) -> float:
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute(f"SET LOCAL statement_timeout = {TIMEOUT_MS}")
        plan = conn.execute("EXPLAIN (ANALYZE, TIMING OFF, SUMMARY ON, FORMAT JSON) " + sql).fetchone()[0][0]
    return float(plan["Planning Time"]) + float(plan["Execution Time"])


def clean_abnormal(xs: list[float]) -> list[float]:
    mean, std = statistics.fmean(xs), statistics.pstdev(xs)
    return [x for x in xs if mean - 3 * std < x < mean + 3 * std] or xs


def rves_reward(r: float) -> float:
    if r == 0:
        return 0.0
    return 1.25 if r >= 2 else 1.0 if r >= 1 else 0.75 if r >= 0.5 else 0.5 if r >= 0.25 else 0.25


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=pathlib.Path, required=True)
    ap.add_argument("--comparacion", default="comparacion_350.json")
    ap.add_argument("--salida", default="metricas_ves.json")
    a = ap.parse_args()
    d = a.dir
    comp = json.loads((d / a.comparacion).read_text(encoding="utf-8"))
    bench = {c["id"]: c for c in json.loads((d / "benchmark_congelado.json").read_text(encoding="utf-8"))["casos"]}
    N = len(comp["casos"])
    casos, total_ves, total_rves = [], 0.0, 0.0
    with psycopg.connect(db_uri("erp_replica"), autocommit=True) as conn:
        for c in comp["casos"]:
            cid, gold = c["id"], bench[c["id"]]["sql_gold"]
            item = {"id": cid, "modulo": c["modulo"], "dificultad": c["dificultad"], "ex": c["estado_comparacion"]}
            pred = (c.get("modelo_r") or {}).get("sql_ejecutado")
            if c["estado_comparacion"] != "CORRECTO" or not pred:
                item.update(medido=False, motivo="no equivalente según EX (aporta 0)", time_ratio=0.0, aporte_ves=0.0, aporte_rves=0.0)
                casos.append(item)
                continue
            conn.autocommit = False
            gcols, grows = run_ro(conn, gold)
            pcols, prows = run_ro(conn, pred)
            conn.autocommit = True
            if compare(gold_dicts(gcols, grows), pcols, prows, gold)[0] != "CORRECTO":
                item.update(medido=False, motivo="no equivalente en la réplica (aporta 0)", time_ratio=0.0, aporte_ves=0.0, aporte_rves=0.0)
                casos.append(item)
                continue
            for _ in range(WARMUP):
                server_ms(conn, gold)
                server_ms(conn, pred)
            tg, tp, ratios = [], [], []
            for i in range(ITER):
                if i % 2 == 0:
                    g, p = server_ms(conn, gold), server_ms(conn, pred)
                else:
                    p, g = server_ms(conn, pred), server_ms(conn, gold)
                tg.append(g)
                tp.append(p)
                ratios.append(g / p if p > 0 else 0.0)
            clean = clean_abnormal(ratios)
            tr = statistics.fmean(clean)
            half = [statistics.fmean(clean_abnormal(ratios[0::2])), statistics.fmean(clean_abnormal(ratios[1::2]))]
            reward = rves_reward(tr)
            item.update(medido=True, iteraciones=ITER, atipicos_descartados=len(ratios) - len(clean),
                        t_gold_ms={"mediana": round(statistics.median(tg), 4), "p25": round(statistics.quantiles(tg, n=4)[0], 4),
                                   "p75": round(statistics.quantiles(tg, n=4)[2], 4)},
                        t_pred_ms={"mediana": round(statistics.median(tp), 4), "p25": round(statistics.quantiles(tp, n=4)[0], 4),
                                   "p75": round(statistics.quantiles(tp, n=4)[2], 4)},
                        ratio_std=round(statistics.pstdev(clean), 4), time_ratio=round(tr, 4),
                        time_ratio_mitades=[round(x, 4) for x in half], aporte_ves=math.sqrt(tr), aporte_rves=math.sqrt(reward),
                        recompensa_rves=reward, tiempos_brutos={"gold": [round(x, 4) for x in tg], "pred": [round(x, 4) for x in tp]})
            total_ves += math.sqrt(tr)
            total_rves += math.sqrt(reward)
            casos.append(item)
            print(cid, "ratio", item["time_ratio"], "gold_ms", item["t_gold_ms"]["mediana"], "pred_ms", item["t_pred_ms"]["mediana"], flush=True)
    medidos = [c for c in casos if c.get("medido")]
    ves = 100 * total_ves / N

    def split(k):
        return 100 * sum(math.sqrt(c["time_ratio_mitades"][k]) for c in medidos) / N
    out = {"metrica": "VES clásico (BIRD) adaptado a PostgreSQL; R-VES (mini_dev) informado aparte",
           "formula": "VES = 100·(1/N)·Σ 1(V=V̂)·√(time_ratio); time_ratio = media limpia (±3σ) de t_gold/t_pred",
           "N": N, "medidos": len(medidos), "no_equivalentes": N - len(medidos),
           "VES": round(ves, 2), "R_VES": round(100 * total_rves / N, 2),
           "VES_mitades_iteraciones": [round(split(0), 2), round(split(1), 2)],
           "VES_solo_equivalentes": round(100 * total_ves / len(medidos), 2) if medidos else None,
           "time_ratio_mediana": round(statistics.median(c["time_ratio"] for c in medidos), 4) if medidos else None,
           "mediana_t_gold_ms": round(statistics.median(c["t_gold_ms"]["mediana"] for c in medidos), 4) if medidos else None,
           "mediana_t_pred_ms": round(statistics.median(c["t_pred_ms"]["mediana"] for c in medidos), 4) if medidos else None,
           "pred_mas_rapida": sum(1 for c in medidos if c["time_ratio"] > 1), "pred_mas_lenta": sum(1 for c in medidos if c["time_ratio"] < 1),
           "protocolo": {"motor": "PostgreSQL 16 embebido (réplica aislada)", "tiempo": "Planning + Execution Time del servidor",
                         "iteraciones": ITER, "calentamiento": WARMUP, "orden": "alternado", "atipicos": "media ± 3σ",
                         "timeout_ms": TIMEOUT_MS},
           "excluidos_motivos": dict(Counter(c.get("motivo") for c in casos if not c.get("medido"))),
           "casos": casos}
    (d / a.salida).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[VES] VES {out['VES']} · R-VES {out['R_VES']} · medidos {len(medidos)}/{N} · mitades {out['VES_mitades_iteraciones']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
