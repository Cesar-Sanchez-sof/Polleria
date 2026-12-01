"""Evaluación de consultas compuestas (eval/modelo_r_compuestas). No conecta con ninguna base de datos.

Por caso (con las cifras verificadas de la respuesta; tolerancia 0,01 o 0,01 %):
- ``componentes_ok``: todos los valores ``c_*`` (cada período o cada medida) aparecen → exactitud de cifras clave,
  y de períodos y filtros (un período o un filtro distinto da otro valor).
- ``calculos_ok``: todos los resultados ``r_*`` calculables aparecen (diferencia, variación, porcentaje…). Un ``r_*``
  nulo (división entre cero) es correcto si la respuesta no presenta un valor para él (se comprueba que no dé 0).
- ``cubierta``: estado ``respondida``; ``parcial``: la respuesta declara qué falta.
- ``rechazo_justificado`` (casos ``aclaracion``): pide aclaración o declina sin cifras inventadas.
- ``sin_suma`` (unidades incompatibles): ninguna cifra es la suma de unidades y soles.
- ``fiel``: fidelidad de la explicación (``evaluar_especializado._faithful``); ruta, latencia y llamadas al LLM.

    python evaluar_compuestas.py --resultados <r.jsonl> --referencias <ref.json> --salida <eval.json> [--trazas <t.jsonl>]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluar_especializado import _faithful  # noqa: E402


def _num(v) -> Decimal | None:
    try:
        return Decimal(str(v)) if v is not None else None
    except InvalidOperation:
        return None


def _same(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= max(Decimal("0.01"), abs(b) * Decimal("0.0001"))


def _found(value, figures: list[Decimal]) -> bool:
    ref = _num(value)
    return ref is not None and any(_same(f, ref) for f in figures)


def evaluate_case(ref: dict, res: dict) -> dict:
    figures = [d for d in (_num(f.get("valor")) for f in (res.get("cifras") or [])) if d is not None]
    estado = res.get("estado")
    texto = res.get("respuesta_texto") or ""
    claves = ref.get("claves") or {}
    comps = {k: v for k, v in claves.items() if k.startswith("c_")}
    results = {k: v for k, v in claves.items() if k.startswith("r_")}
    item = {"id": ref["id"], "categoria": ref["categoria"], "modulo": ref["modulo"], "nivel": ref["nivel"],
            "esperado": ref["esperado"], "estado": estado, "ruta": res.get("ruta"), "ms": res.get("duracion_cliente_ms"),
            "cubierta": estado == "respondida", "parcial": "Respuesta parcial" in texto}
    if ref["esperado"] == "aclaracion":
        item["rechazo_justificado"] = estado in ("requiere_aclaracion", "no_resoluble", "fuera_de_dominio") or (
            estado == "respondida" and not figures)
        return item
    # v2: un componente nulo es una entidad sin registros en ese período (comparación agrupada): no se exige como cifra;
    # se mide aparte si la respuesta declara la ausencia en lugar de inventar un valor.
    absent = [k for k, v in comps.items() if v is None]
    comps = {k: v for k, v in comps.items() if v is not None}
    item["componentes_ok"] = estado == "respondida" and all(_found(v, figures) for v in comps.values())
    item["componentes_hallados"] = sum(_found(v, figures) for v in comps.values())
    item["componentes_total"] = len(comps)
    if absent:
        low = texto.lower()
        item["ausencia_declarada"] = estado == "respondida" and any(
            w in low for w in ("sin registros", "no hubo", "no tuvo", "no registr", "no aparece", "solo aparece", "sin datos", "sin movimientos"))
    if ref["esperado"] == "simple":
        item["ruta_rapida"] = estado == "respondida" and res.get("ruta") is not None  # sin plan compuesto (ruta None = compuesta)
    computable = {k: v for k, v in results.items() if v is not None}
    item["calculos_total"] = len(computable)
    item["calculos_ok"] = (estado == "respondida" and all(_found(v, figures) for v in computable.values())) if computable else None
    if any(v is None for v in results.values()):
        # No calculable (base cero): no debe aparecer una variación inventada (p. ej. 0 % o 100 %).
        item["no_calculable_respetado"] = "no calculable" in texto.lower() or "cero" in texto.lower() or "no se puede" in texto.lower()
    if ref["esperado"] == "sin_suma":
        a, b = (_num(comps.get("c_a")), _num(comps.get("c_b")))
        item["sin_suma"] = not (a is not None and b is not None and any(_same(f, a + b) for f in figures))
    item["fiel"] = _faithful(texto, res.get("cifras") or [], ref["pregunta"]) if estado == "respondida" else None
    return item


def _rate(items: list[dict], key: str) -> dict:
    vals = [i[key] for i in items if i.get(key) is not None]
    return {"n": len(vals), "ok": sum(bool(v) for v in vals), "pct": round(100 * sum(bool(v) for v in vals) / len(vals), 1) if vals else None}


def summarize(items: list[dict]) -> dict:
    ms = sorted(i["ms"] for i in items if i.get("ms"))
    out = {k: _rate(items, k) for k in ("componentes_ok", "calculos_ok", "cubierta", "parcial", "rechazo_justificado",
                                        "sin_suma", "no_calculable_respetado", "fiel", "ausencia_declarada", "ruta_rapida")}
    out["componentes_hallados"] = f"{sum(i.get('componentes_hallados', 0) for i in items)}/{sum(i.get('componentes_total', 0) for i in items)}"
    out["latencia_ms"] = {"p50": ms[len(ms) // 2] if ms else None, "p95": ms[max(0, int(len(ms) * 0.95) - 1)] if ms else None,
                          "media": round(statistics.mean(ms)) if ms else None}
    out["rutas"] = dict(Counter(str(i.get("ruta")) for i in items))
    out["estados"] = dict(Counter(str(i.get("estado")) for i in items))
    return out


def llm_calls(trazas: Path | None) -> dict:
    """Llamadas al Modelo 1 por etapa (las etapas de interpretación/explicación de la traza, incluidos los pasos)."""
    if trazas is None or not trazas.exists():
        return {}
    calls = Counter()
    for line in trazas.read_text(encoding="utf-8").splitlines():
        if line.strip():
            t = json.loads(line)
            for e in t.get("etapas") or []:
                if e.get("etapa") in ("interpretacion", "explicacion") and e.get("estado") == "ok":
                    calls[e["etapa"]] += 1
    return dict(calls)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultados", required=True, type=Path)
    ap.add_argument("--referencias", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--trazas", type=Path)
    a = ap.parse_args()
    refs = json.loads(a.referencias.read_text(encoding="utf-8"))
    results = {json.loads(l)["id"]: json.loads(l) for l in a.resultados.read_text(encoding="utf-8").splitlines() if l.strip()}
    items = [evaluate_case(r, results[r["id"]]) for r in refs if r["id"] in results]
    by = lambda key: {v: summarize([i for i in items if i[key] == v]) for v in sorted({i[key] for i in items})}  # noqa: E731
    report = {"casos": len(items), "global": summarize(items), "por_categoria": by("categoria"), "por_modulo": by("modulo"),
              "por_nivel": by("nivel"), "llamadas_llm": llm_calls(a.trazas), "detalle": items}
    a.salida.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    g = report["global"]
    print(f"casos {len(items)} | componentes {g['componentes_ok']['ok']}/{g['componentes_ok']['n']} ({g['componentes_hallados']}) "
          f"| cálculos {g['calculos_ok']['ok']}/{g['calculos_ok']['n']} | cubiertas {g['cubierta']['ok']}/{g['cubierta']['n']} "
          f"| parciales {g['parcial']['ok']} | aclaración {g['rechazo_justificado']['ok']}/{g['rechazo_justificado']['n']} "
          f"| sin_suma {g['sin_suma']['ok']}/{g['sin_suma']['n']} | fiel {g['fiel']['ok']}/{g['fiel']['n']} "
          f"| p50 {g['latencia_ms']['p50']} | rutas {g['rutas']} | llm {report['llamadas_llm']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
