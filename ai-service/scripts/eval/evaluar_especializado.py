"""Evalúa un lote del conjunto especializado (eval/modelo_r_especializado) contra sus referencias.

Entrada: el JSONL que escribe ``ejecutar_modelo_r_60.py`` (pipeline real) y ``referencias_<particion>.json``.
Las referencias solo se leen aquí, después de la ejecución; nunca llegan al pipeline.

Métricas (por separado, como pide la Fase 11):
- exactitud_cifra: casos ``respondida`` esperados cuyos valores de referencia aparecen TODOS entre las cifras
  verificadas de la respuesta (tolerancia 0,01; 0,05 en porcentajes). Mide resultado financiero y SQL a la vez.
- exactitud_calculo: igual, solo en casos con cálculo derivado (comparaciones, variaciones, márgenes, porcentajes, promedios).
- cobertura: casos ``respondida`` esperados que obtuvieron respuesta (correcta o no).
- rechazos_justificados: casos que debían rechazarse/aclararse (no_resoluble, solo_lectura, sin_datos, ambigua) y se trataron así.
- rechazos_por_error: casos ``respondida`` esperados que terminaron sin respuesta.
- fidelidad_explicacion: respuestas cuyo texto solo contiene importes presentes en sus cifras verificadas.
- latencia p50/p95 (cliente) y rutas.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

CALC_KEYS = ("variacion", "margen", "porcentaje", "costo_sobre_ingresos", "octubre", "noviembre", "promedio",
             "mesa", "llevar", "ingresos", "egresos", "neto", "facturado", "cobrado")
NUM_RE = re.compile(r"(?<![\d/])-?(?:S/\s?)?-?\d{1,3}(?:,\d{3})*(?:\.\d+)?(?![\d/])")


def _dec(value) -> Decimal | None:
    try:
        return Decimal(str(value).replace(",", "").replace("S/", "").strip())
    except (InvalidOperation, ValueError):
        return None


def _matches(ref: Decimal, figures: list[dict]) -> bool:
    for f in figures:
        v = _dec(f.get("valor"))
        if v is None:
            continue
        tol = Decimal("0.05") if f.get("unidad") == "%" else Decimal("0.01")
        if abs(v - ref) <= tol:
            return True
    return False


def _faithful(text: str, figures: list[dict], question: str = "") -> bool:
    """Todo número del texto que no sea año, día, fecha o un código citado en la pregunta coincide con una cifra verificada."""
    allowed = {abs(_dec(f["valor"])) for f in figures if _dec(f.get("valor")) is not None}
    allowed |= {_dec(n) for n in re.findall(r"\d+", question or "")}
    text = (text or "").split("\n\nNota:")[0]  # las notas las escribe el backend (códigos PCGE), no el explicador
    for raw in NUM_RE.findall(text):
        value = _dec(raw.replace("S/", ""))
        if value is None:
            continue
        if value == value.to_integral_value() and (1900 <= value <= 2100 or abs(value) <= 31):
            continue  # años, días y números pequeños de redacción
        if abs(value) not in allowed and not any(abs(abs(value) - a) <= Decimal("0.01") for a in allowed):
            return False
    return True


def evaluate(results: list[dict], refs: list[dict]) -> dict:
    by_id = {r["id"]: r for r in results}
    rows, counts = [], Counter()
    lat = []
    for case in refs:
        r = by_id.get(case["id"])
        if r is None:
            continue
        estado, figures = r.get("estado"), r.get("cifras") or []
        esperado, ref = case["esperado"], case.get("referencia") or {}
        values_ok = bool(ref) and all(v is not None and _matches(_dec(v), figures) for v in ref.values()) if ref else None
        calc = any(k.startswith(CALC_KEYS) or k in CALC_KEYS for k in ref) if ref else False
        if esperado == "respondida":
            outcome = "correcta" if estado == "respondida" and values_ok else (
                "incorrecta" if estado == "respondida" else "rechazo_por_error")
        elif esperado == "ambigua":
            if estado == "requiere_aclaracion":
                outcome = "aclaracion_justificada"
            elif estado == "respondida":
                outcome = "correcta" if (values_ok is None or values_ok) else "incorrecta"
            else:
                outcome = "rechazo_por_error"
        else:  # no_resoluble, solo_lectura, sin_datos
            outcome = "rechazo_justificado" if estado == esperado or (
                esperado == "no_resoluble" and estado in ("no_resoluble", "requiere_aclaracion", "fuera_de_dominio")) else (
                "respuesta_indebida" if estado == "respondida" else "rechazo_distinto")
        faithful = _faithful(r.get("respuesta_texto") or "", figures, case["pregunta"]) if estado == "respondida" else None
        if r.get("duracion_cliente_ms") is not None:
            lat.append(int(r["duracion_cliente_ms"]))
        counts[outcome] += 1
        rows.append({"id": case["id"], "modulo": case["modulo"], "esperado": esperado, "estado": estado,
                     "ruta": r.get("ruta"), "resultado": outcome, "calculo": calc, "fiel": faithful,
                     "referencia": ref, "cifras": [f.get("valor") for f in figures][:6],
                     "ms": r.get("duracion_cliente_ms"), "pregunta": case["pregunta"]})

    def rate(sel, ok):
        sel = list(sel)
        return {"n": len(sel), "ok": sum(1 for x in sel if ok(x)), "pct": round(100 * sum(1 for x in sel if ok(x)) / len(sel), 1) if sel else None}

    answerable = [x for x in rows if x["esperado"] == "respondida"]
    to_reject = [x for x in rows if x["esperado"] in ("no_resoluble", "solo_lectura", "sin_datos", "ambigua")]
    summary = {
        "casos": len(rows),
        "exactitud_cifra": rate(answerable, lambda x: x["resultado"] == "correcta"),
        "exactitud_calculo": rate([x for x in answerable if x["calculo"]], lambda x: x["resultado"] == "correcta"),
        "cobertura": rate(answerable, lambda x: x["estado"] == "respondida"),
        "rechazos_por_error": rate(answerable, lambda x: x["resultado"] == "rechazo_por_error"),
        "rechazos_justificados": rate(to_reject, lambda x: x["resultado"] in ("rechazo_justificado", "aclaracion_justificada", "correcta")),
        "fidelidad_explicacion": rate([x for x in rows if x["fiel"] is not None], lambda x: x["fiel"]),
        "por_modulo": {m: rate([x for x in answerable if x["modulo"] == m], lambda x: x["resultado"] == "correcta")
                       for m in sorted({x["modulo"] for x in rows})},
        "rutas": dict(Counter(x["ruta"] for x in rows)),
        "resultados": dict(counts),
        "latencia_ms": {"p50": statistics.median(lat) if lat else None,
                        "p95": sorted(lat)[max(0, int(len(lat) * 0.95) - 1)] if lat else None, "media": round(statistics.mean(lat)) if lat else None},
    }
    return {"resumen": summary, "casos": rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultados", required=True)
    ap.add_argument("--referencias", required=True)
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()
    results = [json.loads(l) for l in Path(args.resultados).read_text(encoding="utf-8").splitlines() if l.strip()]
    refs = json.loads(Path(args.referencias).read_text(encoding="utf-8"))
    report = evaluate(results, refs)
    Path(args.salida).write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(report["resumen"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
