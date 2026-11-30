"""Genera el informe Markdown resumido desde comparacion_60.json (solo lectura del JSON)."""

import json
import sys
from pathlib import Path


def fmt_rows(rows, cols=None, limit=4, width=110):
    if rows is None:
        return "—"
    if not rows:
        return "0 filas"
    if isinstance(rows[0], dict):
        cols, rows = list(rows[0].keys()), [list(r.values()) for r in rows]
    body = "; ".join("(" + ", ".join("NULL" if v is None else str(v) for v in r) + ")" for r in rows[:limit])
    if len(rows) > limit:
        body += f"; … (+{len(rows) - limit})"
    s = f"{len(rows)}×{len(cols or [])} [{', '.join(cols or [])}] {body}"
    s = s if len(s) <= width else s[: width - 1] + "…"
    return s.replace("|", "\\|")


def main(src: str, dst: str) -> None:
    d = json.loads(Path(src).read_text(encoding="utf-8"))
    r = d["resumen"]
    out = [
        "# Comparación Modelo R v1.7 vs PostgreSQL directo — TEST-001..060",
        "",
        f"- Referencia: `{d['referencia']['reporte']}` @ `{d['referencia']['commit'][:8]}` (solo `gold_rows`: SQL Gold ejecutada en PostgreSQL; "
        "corridas de origen " + ", ".join(Path(p).name for p in d["referencia"]["corridas_origen"]) + ").",
        f"- Modelo R: `{d['modelo_r']['archivo']}` — {d['modelo_r']['ejecucion']}.",
        "- Criterio EX: multiconjunto de filas, alias de columnas ignorados, duplicados conservados, números por valor; "
        "orden exigido solo si el Gold tiene ORDER BY sin empates; NULL ≠ 0; columnas extra = INCORRECTO.",
        "",
        "## Resultado",
        "",
        f"**EX = {r['CORRECTO']}/{r['total']} = {r['EX_sobre_60']:.1%}** · INCORRECTO {r['INCORRECTO']} · ERROR {r['ERROR']} · "
        f"NO_COMPARABLE {r['NO_COMPARABLE']}",
        "",
        f"Diagnóstico secundario (no cuenta para EX): en {r['diagnostico_secundario_gold_contenido_con_columnas_extra']} incorrectos "
        "las filas Gold aparecen íntegras dentro del resultado, que añade columnas extra.",
        "",
        "| Grupo | n | Correctos | Incorrectos | Error | EX |",
        "|---|---|---|---|---|---|",
    ]
    for g in ("por_modulo", "por_dificultad"):
        for k, v in r[g].items():
            out.append(f"| {k} | {v['n']} | {v['CORRECTO']} | {v['INCORRECTO']} | {v['ERROR']} | {v['EX']:.1%} |")
    out += [
        "",
        "## Cambios en la base de datos",
        "",
        "No hubo instantánea única (Gold: 2026-11-09 -05; Modelo R: 2026-11-10 19:16-19:30 -05). Los 60 casos usan los "
        "mismos filtros de fecha (ene–feb 2026) y en los 26 incorrectos la SQL del Modelo R difiere lógicamente del Gold, "
        "por lo que ninguna discrepancia se atribuye a cambios de datos. No se puede descartar del todo sin re-ejecutar el Gold.",
        "",
        "## Casos",
        "",
        "| ID | Mód. | Dif. | Pregunta | PostgreSQL directo | Modelo R | Estado | Explicación |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in d["casos"]:
        ref = (c.get("referencia") or {}).get("filas")
        mr = c.get("modelo_r")
        mr_s = fmt_rows(mr["filas"], mr["columnas"]) if mr else "no ejecutado"
        why = c.get("causa") or c.get("explicacion") or ""
        out.append(f"| {c['id']} | {c['modulo']} | {c['dificultad']} | {c['pregunta']} | {fmt_rows(ref)} | {mr_s} | "
                   f"{c['estado_comparacion']} | {why} |")
    Path(dst).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
