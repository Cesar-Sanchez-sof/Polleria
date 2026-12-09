"""Genera los índices de ``tests/seleccionadas/`` y ``tests/complementarias/`` (solo README; no mueve ni copia pruebas).

Las pruebas permanecen en ``ai-service/tests/``: sus importaciones (``guards``, ``sqlgen_support``, otras pruebas) y
sus rutas (``Path(__file__).parents[1]``, ``fixtures/``) dependen de esa ubicación. Los índices enlazan cada función por
node ID exacto y con enlaces permanentes (commit fijo) al código y a los reportes HTML.

    python ai-service\\tests\\reportes\\generar_indices.py [commit]     # por defecto, el commit indicado en COMMIT
"""
from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

REPORTES = Path(__file__).resolve().parent
TESTS = REPORTES.parent
REPO = "https://github.com/Cesar-Sanchez-sof/Polleria"
COMMIT = sys.argv[1] if len(sys.argv) > 1 else "1bd988faa86926c2a990105a43d12ccaf366bad4"

spec = importlib.util.spec_from_file_location("gen", REPORTES / "generar_reportes.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
GROUPS = {g["n"]: g for g in gen.GROUPS}

EXTRA = {
    "09": {"slug": "e2e_real", "titulo": "End-to-End real", "tipo": "End-to-End (servicios reales)",
           "estado": "Diseñado, **pendiente de ejecución** (sin reporte HTML).",
           "detalle": "Script existente `ai-service/scripts/eval/e2e_modelo_r.py` (5 escenarios contra los servicios reales). "
                      "Ampliación propuesta: 10 preguntas sobre la réplica congelada (5455) con referencias Gold verificables, "
                      "sin modificar el pipeline.", "codigo": "ai-service/scripts/eval/e2e_modelo_r.py"},
    "12": {"slug": "evaluacion_agentica_langsmith", "titulo": "Evaluación agéntica con LangSmith", "tipo": "Evaluación agéntica",
           "estado": "**No implementada** (sin código ni reporte).",
           "detalle": "No existe integración con LangSmith en el repositorio. Este grupo queda reservado.", "codigo": None},
}

FUNCIONALIDAD = {
    "validacion_sql": ["test_validator", "test_registered_entries", "test_allowlist", "test_readonly_role", "test_schema_metadata"],
    "generacion_sql": ["test_query_families", "test_sqlgen_pipeline", "test_sqlgen_prompt", "test_sqlgen_output", "test_sqlgen_client",
                       "test_sqlgen_settings", "test_model_evidence", "test_free_route", "test_inference_server"],
    "rag_conocimiento": ["test_rag_v2", "test_semantic_rag", "test_retrieval", "test_knowledge_sync"],
    "interpretacion": ["test_rag_interpreter", "test_prefilter", "test_openai_provider"],
    "consultas_compuestas": ["test_composite_v2", "test_composite"],
    "reglas_semanticas": ["test_robust", "test_definiciones_negocio", "test_integral_projection", "test_semantic_repair"],
    "metricas_finanzas": ["test_metric_route", "test_metrics_accounting", "test_balances", "test_indicators", "test_money", "test_markers"],
    "pipeline_api": ["test_full_flow", "test_http_api", "test_postgres_executor", "test_contracts", "test_pipeline_budget", "test_budget",
                     "test_eval_mode", "test_replay_controlled", "test_gold_set", "test_diagnostics", "test_settings", "test_trace_file",
                     "test_perfiles_modelo_r"],
    "e2e": ["test_pipeline_e2e"],
    "seguridad_auditoria": ["test_pipeline_security", "test_safety", "test_isolation_guards", "test_audit", "test_identity"],
    "mcp": ["test_mcp_server", "test_mcp_auth", "test_mcp_public", "test_mcp_claves_demo", "test_mcp_http", "test_mcp_identidad_neon",
            "test_mcp_channel", "test_mcp_claude"],
    "rendimiento": ["test_perf_optimizations", "test_perf_security"],
}


def blob(path: str, a: int | None = None, b: int | None = None) -> str:
    return f"{REPO}/blob/{COMMIT}/{path}" + (f"#L{a}-L{b}" if a else "")


def functions(path: Path) -> list[dict]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for top in tree.body:
        scopes = [(None, top)] if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)) else \
            [(top.name, f) for f in top.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))] if isinstance(top, ast.ClassDef) else []
        for cls, fn in scopes:
            if fn.name.startswith("test_"):
                start = min([d.lineno for d in fn.decorator_list] + [fn.lineno])
                out.append({"name": fn.name, "short": fn.name.removeprefix("test_"), "a": start, "b": fn.end_lineno,
                            "node": f"tests/{path.name}::{cls + '::' if cls else ''}{fn.name}"})
    return out


def main() -> int:
    import subprocess
    tracked = set(subprocess.run(["git", "ls-files", "--", "*.py"], cwd=TESTS, capture_output=True, text=True).stdout.split())
    files = sorted(p for p in TESTS.glob("test_*.py") if p.name in tracked)  # solo lo publicado (enlaces permanentes válidos)
    for area in FUNCIONALIDAD:
        FUNCIONALIDAD[area] = [s for s in FUNCIONALIDAD[area] if f"{s}.py" in tracked]
    mapped = {f for fs in FUNCIONALIDAD.values() for f in fs}
    missing = sorted({p.stem for p in files} - mapped)
    if missing:
        raise SystemExit(f"Archivos de prueba sin funcionalidad asignada: {missing}")
    funcs = {p.stem: functions(p) for p in files}
    selected = {}  # (archivo, función corta) -> grupo
    for n, g in GROUPS.items():
        for rel, fs in g["funcs"].items():
            for f in fs:
                selected[(Path(rel).stem, f)] = n

    # ---------------- seleccionadas
    sel_root = TESTS / "seleccionadas"
    rows = []
    for n in sorted({*GROUPS, *EXTRA}):
        g = GROUPS.get(n)
        slug = g["slug"] if g else EXTRA[n]["slug"]
        d = sel_root / f"{n}_{slug}"
        d.mkdir(parents=True, exist_ok=True)
        html = f"ai-service/tests/reportes/{n}_{slug}.html"
        if g:
            lines = [f"# {n} · {g['titulo']}", "", f"- **Tipo:** {g['tipo']}", f"- **Objetivo:** {g['objetivo']}",
                     f"- **Reporte HTML:** [{n}_{slug}.html]({blob(html)})", "", "| Función | Node ID | Código (líneas) | Qué verifica |", "|---|---|---|---|"]
            nodes = []
            for rel, fs in g["funcs"].items():
                by = {x["short"]: x for x in funcs[Path(rel).stem]}
                for f, expl in fs.items():
                    x = by[f]
                    nodes.append(x["node"])
                    lines.append(f"| `{x['name']}` | `{x['node']}` | [L{x['a']}–L{x['b']}]({blob('ai-service/' + x['node'].split('::')[0], x['a'], x['b'])}) | {expl} |")
            py = gen.PY[g.get("venv", "venv")]
            lines += ["", "## Ejecutar (PowerShell, desde la raíz del repositorio)", "```powershell",
                      f"cd ai-service; $env:PYTHONPATH='src;.'; .\\{py} -m pytest " + " ".join(nodes) + " -v --durations=0", "```",
                      "", "Los archivos se conservan completos en `ai-service/tests/` (sin mover ni duplicar): contienen también pruebas "
                      "complementarias, indexadas en [`../../complementarias/`](../../complementarias/README.md)."]
            first = nodes[0].split("::")[0]
            rows.append((f"{n} · {g['titulo']}", blob("ai-service/" + first) if len(g["funcs"]) == 1 else f"seleccionadas/{n}_{slug}/README.md", blob(html)))
        else:
            e = EXTRA[n]
            lines = [f"# {n} · {e['titulo']}", "", f"- **Tipo:** {e['tipo']}", f"- **Estado:** {e['estado']}", f"- {e['detalle']}"]
            if e["codigo"]:
                lines.append(f"- **Código:** [{e['codigo']}]({blob(e['codigo'])})")
            rows.append((f"{n} · {e['titulo']}", blob(e["codigo"]) if e["codigo"] else "— (no implementada)", "— (sin reporte)"))
        (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---------------- complementarias
    comp_root = TESTS / "complementarias"
    total_all, total_sel = 0, 0
    index = ["# Pruebas complementarias por funcionalidad", "",
             "Todas las pruebas de `ai-service/tests/` agrupadas por funcionalidad (índices; los archivos no se mueven). "
             "Las funciones que forman parte de los 12 grupos seleccionados se marcan con su grupo.", "",
             "| Funcionalidad | Archivos | Funciones de prueba | De ellas, seleccionadas |", "|---|---|---|---|"]
    for area, stems in FUNCIONALIDAD.items():
        d = comp_root / area
        d.mkdir(parents=True, exist_ok=True)
        lines = [f"# Complementarias · {area.replace('_', ' ')}", "", "| Archivo | Funciones | Seleccionadas | Código |", "|---|---|---|---|"]
        detail = []
        a_all = a_sel = 0
        for s in stems:
            fs = funcs[s]
            sel = [x for x in fs if (s, x["short"]) in selected]
            a_all += len(fs)
            a_sel += len(sel)
            lines.append(f"| `tests/{s}.py` | {len(fs)} | {len(sel)} | [ver archivo]({blob(f'ai-service/tests/{s}.py')}) |")
            detail += [f"\n## `tests/{s}.py`\n", "| Función | Node ID | Líneas |", "|---|---|---|"]
            for x in fs:
                mark = f" — seleccionada (grupo [{selected[(s, x['short'])]}](../../seleccionadas/))" if (s, x["short"]) in selected else ""
                detail.append(f"| `{x['name']}`{mark} | `{x['node']}` | [L{x['a']}–L{x['b']}]({blob('ai-service/tests/' + s + '.py', x['a'], x['b'])}) |")
        (d / "README.md").write_text("\n".join(lines + detail) + "\n", encoding="utf-8")
        index.append(f"| [{area.replace('_', ' ')}]({area}/README.md) | {len(stems)} | {a_all} | {a_sel} |")
        total_all += a_all
        total_sel += a_sel
    index += [f"| **Total** | **{len(files)}** | **{total_all}** | **{total_sel}** |", "",
              "Funciones de prueba (definiciones). Al ejecutarse, las parametrizadas generan más casos (ver `pytest --collect-only`)."]
    (comp_root / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")

    # ---------------- índice general
    table = "\n".join(f"| {p} | {c if c.startswith('—') else f'[código]({c})'} | {h if h.startswith('—') else f'[HTML]({h})'} |" for p, c, h in rows)
    (TESTS / "README.md").write_text(f"""# Pruebas de Modelo R

```
tests/
├── test_*.py, guards.py, *_support.py, fixtures/   ← pruebas y auxiliares (ubicación original, sin cambios)
├── seleccionadas/NN_<grupo>/README.md             ← los 12 grupos elegidos: node IDs exactos y enlaces al código
├── complementarias/<funcionalidad>/README.md       ← todas las pruebas indexadas por funcionalidad
└── reportes/                                       ← HTML numerados, salidas originales (resultados/) y generadores
```

Las pruebas no se mueven: sus importaciones (`guards`, `sqlgen_support`, `pipeline_support` y otras pruebas) y sus rutas
(`Path(__file__).parents[1]`, `fixtures/`) dependen de `tests/`. Los índices evitan duplicar código.

| Prueba | Código fuente | Resultado HTML |
|---|---|---|
{table}

Ejecutar toda la suite: `cd ai-service; $env:PYTHONPATH='src;.'; .\\.venv\\Scripts\\python.exe -m pytest tests -q`
(las pruebas MCP se ejecutan con `.venv-mcp`). Regenerar índices: `python ai-service\\tests\\reportes\\generar_indices.py`.
""", encoding="utf-8")
    print(f"archivos={len(files)} funciones={total_all} seleccionadas={total_sel} (esperadas {len(selected)})")
    return 0 if total_sel == len(selected) else 1


if __name__ == "__main__":
    sys.exit(main())
