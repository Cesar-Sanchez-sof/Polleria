"""Inventario de los cambios locales desde 250a258, clasificados para el commit (solo lee git y el disco).

    ai-service\.venv\Scripts\python.exe eval\sql\results\modelo_r_final_20261130\inventariar_cambios.py
"""
from __future__ import annotations

import fnmatch
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEV_OVERLAP = {"ai-service/src/ai_service/config/settings.py", "ai-service/src/ai_service/http/routes.py",
               "components/ai-assistant/AssistantWidget.tsx"}
FLAG = [  # (patrón, bandera o componente que lo activa)
    ("ai-service/src/ai_service/composite/*", "AI_COMPOSITE=2 (compuestas v2)"),
    ("ai-service/src/ai_service/orchestrator/periods.py", "AI_PERIOD_YEAR / AI_PERIOD_RANGES"),
    ("ai-service/src/ai_service/metrics/*", "AI_METRICS_CATALOG (+ AI_ROBUST=metricas)"),
    ("ai-service/src/ai_service/sqlgen/robust.py", "AI_ROBUST"),
    ("ai-service/src/ai_service/sqlgen/projection.py", "AI_INTEGRAL=proyeccion"),
    ("ai-service/src/ai_service/sqlgen/totals.py", "AI_INTEGRAL=cuentas"),
    ("ai-service/src/ai_service/retrieval/interp_context.py", "AI_RAG_INTERPRETER=v21_familias"),
    ("ai-service/src/ai_service/retrieval/sql_context.py", "AI_RAG_CORPUS (experimental, desactivado)"),
    ("ai-service/src/ai_service/knowledge/sync.py", "sincronización de conocimiento (manual)"),
    ("ai-service/src/ai_service/mcp_server/*", "servidor MCP (.venv-mcp)"),
    ("ai-service/src/ai_service/perf/replay.py", "solo evaluación (AI_EVAL_LLM_REPLAY*)"),
    ("ai-service/src/ai_service/audit/trace_file.py", "solo evaluación (AI_TRACE_FILE)"),
    ("ai-service/src/ai_service/validation/fanout.py", "validador (siempre activo)"),
    ("ai-service/src/ai_service/*", "núcleo (comportamiento por defecto sin banderas)"),
    ("ai-service/inference_server/*", "servidor XiYanSQL (WSL)"),
    ("lib/ai-assistant/*", "frontend: contrato"), ("components/ai-assistant/*", "frontend: widget"),
]


def kind(p: str) -> str:
    if any(x in p for x in (".v184_", "__pycache__", ".pyc")):
        return "temporal (excluir)"
    if p.startswith("eval/"):
        return "evidencia/resultados"
    if p.endswith(".test.ts") or p.startswith("ai-service/tests/"):
        return "prueba"
    if p.startswith(("ai-service/src/", "ai-service/inference_server/", "lib/", "components/")) or p == "ai-service/pyproject.toml":
        return "funcional"
    if p.startswith("ai-service/scripts/"):
        return "script"
    if p.startswith("ai-service/knowledge/"):
        return "conocimiento"
    if p.startswith(("ai-service/docs/", "ai-service/deploy/", "ai-service/requirements/")) or p.endswith(".gitignore"):
        return "documentación/despliegue/dependencias"
    return "otro"


def main() -> None:
    st = subprocess.run(["git", "status", "--porcelain=v1", "-uall"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    rows = []
    for line in st.splitlines():
        code, path = line[:2].strip(), line[3:].strip('"')
        f = ROOT / path
        rows.append({"ruta": path, "git": "modificado" if code == "M" else "nuevo" if code == "??" else code, "tipo": kind(path),
                     "kb": round(f.stat().st_size / 1024, 1) if f.exists() else 0,
                     "activado_por": next((v for pat, v in FLAG if fnmatch.fnmatch(path, pat)), ""),
                     "conflicto_develop": path in DEV_OVERLAP})
    (HERE / "inventario_cambios.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    by = defaultdict(list)
    for r in rows:
        by[r["tipo"]].append(r)
    md = ["# Inventario de cambios locales (desde `250a258`, rama `feature/mcp-modelo-r`)", "",
          "Generado por `inventariar_cambios.py` (solo lectura). `eval/` se resume por carpeta.", "",
          "| Tipo | Archivos | Tamaño |", "|---|---|---|"]
    for t, rs in sorted(by.items()):
        md.append(f"| {t} | {len(rs)} | {sum(r['kb'] for r in rs) / 1024:.1f} MB |")
    for t in ("funcional", "prueba", "script", "conocimiento", "documentación/despliegue/dependencias", "temporal (excluir)", "otro"):
        if t not in by:
            continue
        md += ["", f"## {t.capitalize()}", "", "| Archivo | Estado | Activado por | Conflicto con develop |", "|---|---|---|---|"]
        for r in sorted(by[t], key=lambda r: r["ruta"]):
            md.append(f"| `{r['ruta']}` | {r['git']} | {r['activado_por'] or '—'} | {'**sí**' if r['conflicto_develop'] else ''} |")
    ev = Counter("/".join(r["ruta"].split("/")[:4]) for r in by.get("evidencia/resultados", []))
    md += ["", "## Evidencias y resultados (`eval/`, por carpeta)", "", "| Carpeta | Archivos |", "|---|---|"]
    md += [f"| `{k}` | {v} |" for k, v in sorted(ev.items())]
    (HERE / "INVENTARIO_CAMBIOS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print({t: len(rs) for t, rs in by.items()})


if __name__ == "__main__":
    main()
