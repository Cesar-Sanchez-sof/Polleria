"""Compara resultados JSONL de Modelo R con el Gold sellado de N100."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai-service" / "scripts" / "eval"))
from comparar_modelo_r_60 import compare, gold_dicts  # noqa: E402

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resultados", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    refs = json.loads((HERE / "referencias.json").read_text(encoding="utf-8"))["casos"]
    results = [json.loads(line) for line in args.resultados.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {item["id"]: item for item in results}
    if len(by_id) != len(results):
        raise SystemExit("Hay IDs duplicados en el JSONL de ejecución")

    cases = []
    for ref in refs:
        result = by_id.get(ref["id"])
        item = {"id": ref["id"], "modulo": ref["modulo"], "pregunta": ref["pregunta"]}
        executions = result.get("ejecuciones_pg") or [] if result else []
        if result is None:
            item.update(estado="NO_EVALUADO", detalle="no aparece en el JSONL")
        elif len(executions) != 1:
            item.update(estado="ERROR", detalle=f"ejecuciones SQL: {len(executions)}")
        else:
            execution = executions[0]
            gold = gold_dicts(ref["columnas"], ref["filas"])
            status, notes, checks = compare(gold, execution["columnas"], execution["filas"], ref["sql_referencia"])
            item.update(estado=status, detalle="; ".join(notes), comprobaciones=checks,
                        sql_ejecutado=execution["sql"], duracion_cliente_ms=result.get("duracion_cliente_ms"))
        cases.append(item)

    counts = Counter(case["estado"] for case in cases)
    summary = {"total": len(cases), **{name: counts[name] for name in ("CORRECTO", "INCORRECTO", "ERROR", "NO_EVALUADO")},
               "EX_sobre_100": round(counts["CORRECTO"] / len(cases), 4),
               "por_modulo": {module: dict(Counter(c["estado"] for c in cases if c["modulo"] == module))
                              for module in sorted({c["modulo"] for c in cases})}}
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps({"resumen": summary, "casos": cases}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
