"""Diagnóstico de TS (solo réplica aislada): control Gold-como-predicción y causa de los casos EX-correctos que
fallan en TS (primera instancia fallida: Gold vs predicción). No modifica la suite ni las métricas.

    ts_diagnostico.py --dir <dir>
"""
import argparse
import json
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ts_erp import Work, load_schema, replica_data, same  # noqa: E402


def causa(g, p):
    (gc, gr), (pc, pr) = g, p
    if len(gc) != len(pc):
        return "columnas distintas"
    if len(gr) == 1 and len(pr) == 1:
        gv, pv = gr[0], pr[0]
        if any(a is not None and b is None for a, b in zip(gv, pv)) and all(
                (a == b) or (b is None and str(a) in ("0", "0.00")) for a, b in zip(gv, pv)):
            return "NULL en lugar de 0 (falta COALESCE)"
    if len(pr) > len(gr):
        return "más filas que el Gold (filtro ausente o JOIN)"
    if len(pr) < len(gr):
        return "menos filas que el Gold (filtro extra o JOIN interno)"
    if sorted(map(repr, gr)) == sorted(map(repr, pr)):
        return "mismo contenido, distinto orden"
    return "valores distintos con igual número de filas (agregación/filtro)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=pathlib.Path, required=True)
    d = ap.parse_args().dir
    suite = json.loads((d / "ts_suite.json").read_text(encoding="utf-8"))
    bench = {c["id"]: c for c in json.loads((d / "benchmark_congelado.json").read_text(encoding="utf-8"))["casos"]}
    comp = {c["id"]: c for c in json.loads((d / "comparacion_350.json").read_text(encoding="utf-8"))["casos"]}
    ts = {c["id"]: c for c in json.loads((d / "metricas_ts.json").read_text(encoding="utf-8"))["casos"]}
    replica = json.loads((d / "replica_neon.json").read_text(encoding="utf-8"))
    tables, _ = load_schema(replica)
    original = replica_data(replica)
    w = Work(replica, tables)
    control_ok, causas, ejemplos = 0, Counter(), {}
    for cid, insts in suite["suites"].items():
        gold = bench[cid]["sql_gold"]
        good = True
        for inst in insts:
            if inst["invalida"]:
                continue
            w.load(original if inst["origen"] == "replica_benchmark" else inst["datos"])
            g, _ = w.query(gold)
            g2, _ = w.query(gold)
            good &= g is not None and same(g, g2, gold)
        control_ok += good
        if comp[cid]["estado_comparacion"] == "CORRECTO" and ts[cid]["estado"] == "FALLA":
            pred = comp[cid]["modelo_r"]["sql_ejecutado"]
            for inst, det in zip([i for i in insts if not i["invalida"]], ts[cid]["detalle"]):
                if det["ok"]:
                    continue
                w.load(original if inst["origen"] == "replica_benchmark" else inst["datos"])
                g, _ = w.query(gold)
                p, ep = w.query(pred)
                c = "error SQL en instancia sintética" if ep else causa(g, p)
                causas[c] += 1
                ejemplos.setdefault(c, cid)
                break
    out = {"control_gold_como_prediccion": f"{control_ok}/{len(suite['suites'])}",
           "ex_correcto_ts_falla": sum(causas.values()), "causas": dict(causas.most_common()), "ejemplo_por_causa": ejemplos}
    (d / "ts_diagnostico.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
