"""Genera la documentación de ``ai-service/tests/``: README general, README de cada grupo numerado y de ``complementarias/``.

Lee la estructura real de carpetas, las funciones de prueba con ``ast`` y los resultados de ``resultados/metadatos.json``
(no ejecuta pruebas). Los enlaces son relativos: funcionan en local y en GitHub en cualquier commit.

    python ai-service\\scripts\\pruebas\\generar_indices.py
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]
TESTS = SERVICE / "tests"
spec = importlib.util.spec_from_file_location("gen", Path(__file__).with_name("generar_reportes.py"))
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
GROUPS = {g["n"]: g for g in gen.GROUPS}
PENDIENTES = {
    "09": {"slug": "e2e_real", "titulo": "End-to-End real", "tipo": "End-to-End (servicios reales, sin mocks)",
           "estado": "Diseñado; **pendiente de ejecución**. No hay resultados todavía.",
           "texto": ["El código es un script de evaluación, no una prueba de pytest: "
                     "[`scripts/eval/e2e_modelo_r.py`](../../scripts/eval/e2e_modelo_r.py). Recorre el contrato del proxy del ERP "
                     "→ AI Service :8002 → OpenAI → RAG/Zilliz → XiYanSQL + QLoRA v1.7 :8011 → validador → PostgreSQL (solo lectura).",
                     "Se mantiene fuera de `tests/` para que pytest nunca lance servicios reales con costo.",
                     "Ampliación planificada: 10 preguntas representativas sobre la réplica congelada (127.0.0.1:5455) con "
                     "referencias Gold verificables, sin modificar el pipeline. Requiere XiYanSQL, FastAPI y la réplica encendidos "
                     "y consume la API de OpenAI (≈ US$ 0,01).",
                     "Cuando se ejecute, sus evidencias se guardarán en `resultados/` con `origen: script externo con servicios reales`."]},
    "12": {"slug": "evaluacion_agentica_langsmith", "titulo": "Evaluación agéntica con LangSmith",
           "tipo": "Evaluación agéntica (SDK LangSmith, evaluadores deterministas, sin LLM-as-a-judge)",
           "estado": "Implementada; **pendiente de ejecución real**. No hay resultados todavía.",
           "texto": ["Evaluador: [`ejecutar_langsmith.py`](ejecutar_langsmith.py) (opcional, desactivado por defecto). Reutiliza el "
                     "evaluador del [grupo 09](../09_e2e_real/README.md) con 5 de sus 10 escenarios (E2E-01, 06, 07, 08 y 10; `--escenarios=` permite cambiarlos) sobre la réplica congelada 5455.",
                     "Dataset subido a LangSmith: [`dataset_langsmith.json`](dataset_langsmith.json) (preguntas y expectativas de "
                     "comportamiento; sin Gold, SQL ni cifras). La Gold y los resultados detallados permanecen en el equipo.",
                     "Métricas: exactitud, interpretación, enrutamiento, validación SQL, seguridad, fidelidad, aserciones E2E y "
                     "latencia. Tokens y costo real: el servicio no los expone (se registran como «no disponible»; costo estimado aparte).",
                     "Trazas: capturadas (escenario, llamada HTTP, verificación Gold local) y etapas reconstruidas del diagnóstico "
                     "del servicio, marcadas con su origen.",
                     "Entorno aislado: `ai-service/.venv-langsmith` (langsmith, httpx, psycopg 3.3.6). `LANGSMITH_API_KEY` solo en "
                     "el entorno local; nunca en el repositorio.",
                     "Ejecutar (servicios del grupo 09 en marcha): `$env:PYTHONPATH='ai-service/src'; "
                     "ai-service\\.venv-langsmith\\Scripts\\python.exe ai-service\\tests\\12_evaluacion_agentica_langsmith\\ejecutar_langsmith.py --ejecutar`",
                     "El reporte HTML se genera únicamente después de una ejecución real."]},
}


def functions(path: Path) -> list[dict]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for top in tree.body:
        scopes = [(None, top)] if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)) else \
            [(top.name, f) for f in top.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))] if isinstance(top, ast.ClassDef) else []
        for cls, fn in scopes:
            if fn.name.startswith("test_"):
                a = min([d.lineno for d in fn.decorator_list] + [fn.lineno])
                rel = path.relative_to(SERVICE).as_posix()
                out.append({"name": fn.name, "short": fn.name.removeprefix("test_"), "a": a, "b": fn.end_lineno,
                            "node": f"{rel}::{cls + '::' if cls else ''}{fn.name}"})
    return out


def link(from_dir: Path, target: Path, a: int | None = None, b: int | None = None) -> str:
    import os
    rel = Path(os.path.relpath(target, from_dir)).as_posix()
    return rel + (f"#L{a}-L{b}" if a else "")


def meta(n: str, slug: str) -> dict | None:
    p = TESTS / f"{n}_{slug}" / "resultados" / "metadatos.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main() -> int:
    files = {p.name: p for p in TESTS.rglob("test_*.py") if "resultados" not in p.parts and p.parent != TESTS}
    funcs = {name: functions(p) for name, p in files.items()}
    selected = {(Path(rel).name, f): n for n, g in GROUPS.items() for rel, fs in g["funcs"].items() for f in fs}
    overview = []

    for n in sorted({*GROUPS, *PENDIENTES}):
        g = GROUPS.get(n)
        slug = g["slug"] if g else PENDIENTES[n]["slug"]
        d = TESTS / f"{n}_{slug}"
        d.mkdir(exist_ok=True)
        if not g and n == "09" and meta(n, slug):
            m = meta(n, slug)
            res = json.loads((d / "resultados" / "e2e_resultados.json").read_text(encoding="utf-8"))
            lines = [f"# {n} · End-to-End real", "", "- **Tipo:** End-to-End con servicios reales (sin mocks); fuera de pytest.",
                     "- **Objetivo:** comprobar de extremo a extremo, con los servicios reales, que Modelo R responde preguntas "
                     "representativas y comparar sus resultados con referencias Gold sobre la réplica congelada.",
                     f"- **Base de datos:** {m['base_de_datos']} (aislamiento verificado antes de los casos).",
                     f"- **Evaluador:** [`ejecutar_e2e_real.py`](ejecutar_e2e_real.py) · casos: [`casos_e2e.json`](casos_e2e.json) · "
                     "reutiliza [`scripts/eval/e2e_modelo_r.py`](../../scripts/eval/e2e_modelo_r.py) (contrato del proxy) y "
                     "`comparar_modelo_r_60.compare` (EX).", "",
                     "## Resultado de la última ejecución", "",
                     f"[`resultados/{m['html']}`](resultados/{m['html']}) · {m['fecha']} · {m['version']}", "",
                     "| Escenarios | Aprobados | Fallidos | Duración | Costo estimado |", "|---|---|---|---|---|",
                     f"| {m['casos']} | {m['aprobados']} | {m['fallidos']} | {m['duracion_s']} s | US$ {m['costo_estimado_usd']} |", "",
                     "| E2E | Escenario | Ruta | Resultado |", "|---|---|---|---|"]
            lines += [f"| {c['e2e']} | {c['categoria']} | `{c.get('ruta')}` | {c['resultado']} |" for c in res.get("casos", [])]
            lines += ["", "Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · "
                      "[`e2e_resultados.json`](resultados/e2e_resultados.json) · [`metadatos.json`](resultados/metadatos.json)", "",
                      "## Ejecutar (PowerShell, desde la raíz del repositorio)", "",
                      "Consume la API de OpenAI (≈ US$ 0,01 por corrida). Requiere, en este orden:",
                      "1. Réplica congelada: `wsl -e bash -c \"cd '/mnt/<ruta>/eval/sql/results/modelo_r_comparacion_robust' && "
                      "~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py iniciar\"`",
                      "2. XiYanSQL: `cd ai-service; .\\scripts\\perf\\iniciar_xiyan.ps1 -Warmup -QueueWait 10`",
                      "3. FastAPI apuntando SOLO a la réplica (en otra ventana): `cd ai-service; "
                      "$env:DATABASE_URL_READONLY='postgresql://xiyansql_readonly@127.0.0.1:5455/erp_congelada'; "
                      ".\\scripts\\perf\\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador '1,90001,90002' -ExplainEffort low "
                      "-Adaptador v17 -Perfil final`",
                      "4. Evaluador:", "```powershell",
                      "$env:PYTHONPATH='ai-service/src'; ai-service\\.venv\\Scripts\\python.exe ai-service\\tests\\09_e2e_real\\ejecutar_e2e_real.py",
                      "```", "El evaluador aborta si la consulta de control no confirma la réplica (13 mesas; Neon tiene 14).",
                      "No se ejecuta con pytest: su nombre no empieza por `test_`."]
            (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
            overview.append((n, "End-to-End real", f"{n}_{slug}/README.md", f"{n}_{slug}/resultados/{m['html']}",
                             f"{m['aprobados']}/{m['casos']} aprobados · {m['fecha'][:10]}"))
            continue
        if not g and n == "12" and meta(n, slug):
            m = meta(n, slug)
            link_exp = f"[{m['experimento']}]({m['url_experimento']})" if m.get("url_experimento") else f"`{m['experimento']}`"
            lines = [f"# {n} · {PENDIENTES[n]['titulo']}", "", f"- **Tipo:** {m['tipo']}", f"- **Experimento LangSmith:** {link_exp}",
                     "- **Evaluador:** [`ejecutar_langsmith.py`](ejecutar_langsmith.py) · dataset: [`dataset_langsmith.json`](dataset_langsmith.json)",
                     "", "## Resultado de la última ejecución", "",
                     f"[`resultados/{m['html']}`](resultados/{m['html']}) · {m['fecha']} · {m['version']}", "",
                     "| Escenarios | Aprobados | Fallidos | Duración | Costo estimado |", "|---|---|---|---|---|",
                     f"| {m['casos']} | {m['aprobados']} | {m['fallidos']} | {m['duracion_s']} s | US$ {m['costo_estimado_usd']} |", "",
                     "| Métrica | Valor |", "|---|---|"] + [f"| {k} | {v} |" for k, v in (m.get("metricas") or {}).items()] + [
                     "", "Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · "
                     "[`langsmith_resultados.json`](resultados/langsmith_resultados.json) · [`metadatos.json`](resultados/metadatos.json)",
                     "", "## Análisis", "",
                     "Resultado, fallo de E2E-07 (error real de interpretación) y fidelidad 60 % (falsos positivos del evaluador por "
                     "fechas y constantes documentadas): [`ANALISIS.md`](ANALISIS.md).", "",
                     "## Trazas", "",
                     "- **Capturadas en vivo** (`origen: capturada`): escenario, `consulta_modelo_r_http` y `verificacion_gold_local`, con tiempos reales.",
                     "- **Reconstruidas del diagnóstico** (`origen: diagnostico_del_servicio`): etapas del pipeline con estado, código y ms, sin marcas de tiempo inventadas.",
                     "- Tokens y costo real: no expuestos por el servicio; costo estimado aparte.", "",
                     "## Reproducir", "",
                     "Dependencias del entorno aislado `ai-service/.venv-langsmith`: [`requirements-langsmith.txt`](requirements-langsmith.txt) "
                     "(langsmith 0.16.10, httpx 0.29.0, psycopg 3.3.6, sqlglot 30.22.0). `LANGSMITH_API_KEY` solo en la sesión local. "
                     "Servicios: los del [grupo 09](../09_e2e_real/README.md) con FastAPI apuntando a la réplica 5455.", "",
                     "Ejecutar: " + PENDIENTES[n]["texto"][5]]
            (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
            overview.append((n, PENDIENTES[n]["titulo"], f"{n}_{slug}/README.md", f"{n}_{slug}/resultados/{m['html']}",
                             f"{m['aprobados']}/{m['casos']} aprobados · {m['fecha'][:10]}"))
            continue
        if not g:
            p = PENDIENTES[n]
            lines = [f"# {n} · {p['titulo']}", "", f"- **Tipo:** {p['tipo']}", f"- **Estado:** {p['estado']}", ""] + [f"- {t}" for t in p["texto"]]
            (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
            overview.append((n, p["titulo"], f"{n}_{slug}/README.md", None, p["estado"].split(".")[0].replace("*", "")))
            continue
        m = meta(n, slug)
        here = sorted(p for p in d.glob("test_*.py"))
        lines = [f"# {n} · {g['titulo']}", "", f"- **Tipo:** {g['tipo']}", f"- **Objetivo:** {g['objetivo']}",
                 f"- **Entorno:** {gen.MOCKS}", ""]
        if m:
            lines += ["## Resultado de la última ejecución", "",
                      f"[`resultados/{m['html']}`](resultados/{m['html']}) · {m['fecha']} · {m['version']}", "",
                      "| Funciones | Casos | Aprobados | Fallidos | Omitidos | Duración |", "|---|---|---|---|---|---|",
                      f"| {m['funciones']} | {m['casos']} | {m['aprobados']} | {m['fallidos'] + m['errores']} | {m['omitidos']} | {m['duracion_s']} s |",
                      "", "Evidencias: [`salida_terminal.txt`](resultados/salida_terminal.txt) · [`junit.xml`](resultados/junit.xml) · "
                      "[`metadatos.json`](resultados/metadatos.json)", ""]
        lines += ["## Funciones seleccionadas", "", "| Función | Archivo | Líneas | Qué verifica |", "|---|---|---|---|"]
        for rel, fs in g["funcs"].items():
            name = Path(rel).name
            by = {x["short"]: x for x in funcs[name]}
            for f, expl in fs.items():
                x = by[f]
                lines.append(f"| `{x['name']}` | `{x['node'].split('::')[0].removeprefix('tests/')}` | "
                             f"[L{x['a']}–L{x['b']}]({link(d, files[name], x['a'], x['b'])}) | {expl} |")
        lines += ["", "## Ejecutar (PowerShell, desde la raíz del repositorio)", "", "Ejecutar el grupo, ver la salida y regenerar el reporte:",
                  "```powershell", f"python ai-service\\scripts\\pruebas\\generar_reportes.py {n} --mostrar", "```",
                  "Solo pytest, con los node IDs exactos:", "```powershell", m["comando_pytest"] if m else "(ver generar_reportes.py)", "```", ""]
        others = [(p.name, x) for p in here for x in funcs[p.name] if (p.name, x["short"]) not in selected]
        foreign = sorted({Path(rel).name for rel in g["funcs"]} - {p.name for p in here})
        lines += ["## Archivos de esta carpeta", "",
                  "Los archivos se conservan completos. Además de las funciones seleccionadas contienen pruebas complementarias "
                  "de la misma funcionalidad, que se ejecutan con toda la suite.", ""]
        for p in here:
            k = [x for x in funcs[p.name] if (p.name, x["short"]) in selected]
            lines.append(f"- [`{p.name}`]({p.name}): {len(funcs[p.name])} funciones de prueba ({len(k)} seleccionadas)")
        for name in foreign:
            lines.append(f"- [`{name}`]({link(d, files[name])}): ubicado en `{files[name].parent.name}/`; este grupo referencia "
                         "algunas de sus funciones (sin duplicar el archivo)")
        if others:
            lines += ["", f"<details><summary>Otras {len(others)} pruebas de estos archivos</summary>", "",
                      "| Función | Archivo | Líneas |", "|---|---|---|"]
            lines += [f"| `{x['name']}` | `{name}` | [L{x['a']}–L{x['b']}]({link(d, files[name], x['a'], x['b'])}) |" for name, x in others]
            lines += ["", "</details>"]
        (d / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        overview.append((n, g["titulo"], f"{n}_{slug}/README.md", f"{n}_{slug}/resultados/{m['html']}" if m else None,
                         f"{m['aprobados']}/{m['casos']} aprobados · {m['fecha'][:10]}" if m else "sin resultados"))

    # complementarias
    comp = TESTS / "complementarias"
    areas = sorted(p for p in comp.iterdir() if p.is_dir())
    idx = ["# Pruebas complementarias", "", "Pruebas que no forman parte de los 12 grupos seleccionados, organizadas por funcionalidad. "
           "Se ejecutan con toda la suite (`pytest tests`).", "", "| Funcionalidad | Archivos | Funciones de prueba |", "|---|---|---|"]
    total_comp = 0
    for a in areas:
        fs = sorted(a.glob("test_*.py"))
        nf = sum(len(funcs[p.name]) for p in fs)
        total_comp += nf
        idx.append(f"| [{a.name.replace('_', ' ')}]({a.name}/README.md) | {len(fs)} | {nf} |")
        lines = [f"# Complementarias · {a.name.replace('_', ' ')}", "", "| Archivo | Funciones de prueba |", "|---|---|"]
        lines += [f"| [`{p.name}`]({p.name}) | {len(funcs[p.name])} |" for p in fs]
        lines += ["", "Ejecutar esta carpeta (PowerShell, desde la raíz del repositorio):", "```powershell",
                  f"cd ai-service; $env:PYTHONPATH='src;.'; .\\.venv\\Scripts\\python.exe -m pytest tests/complementarias/{a.name} -v", "```"]
        if a.name == "mcp":
            lines.append("Las pruebas MCP necesitan el paquete `mcp`: ejecútalas con `.venv-mcp` (con `.venv` se omiten), salvo "
                         "`test_mcp_channel.py`, que se ejecuta con `.venv`.")
        (a / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (comp / "README.md").write_text("\n".join(idx + [f"| **Total** | **{sum(len(list(a.glob('test_*.py'))) for a in areas)}** | **{total_comp}** |"]) + "\n", encoding="utf-8")

    # README general
    total = sum(len(v) for v in funcs.values())
    table = "\n".join(f"| {n} | {t} | [README]({r}) | " + (f"[{Path(h).name}]({h})" if h else "—") + f" | {s} |" for n, t, r, h, s in overview)
    (TESTS / "README.md").write_text(f"""# Pruebas de Modelo R

Pruebas automatizadas del asistente financiero Modelo R (XiYanSQL + QLoRA v1.7). Están organizadas en 12 grupos
numerados (las pruebas más representativas, cada uno con su documentación y resultados) y en `complementarias/`.
En total: **{len(files)} archivos y {total} funciones de prueba** (al ejecutarse, las parametrizadas generan más casos).

```
tests/
├── conftest.py · rutas.py         configuración común (sys.path) y rutas SERVICE_ROOT / TESTS_DIR / FIXTURES
├── guards.py · *_support.py       auxiliares compartidos (barreras de aislamiento y dobles de prueba)
├── fixtures/                      datos de prueba compartidos
├── NN_<grupo>/                    test_*.py + README.md + resultados/ (HTML, salida_terminal.txt, junit.xml, metadatos.json)
└── complementarias/<area>/        demás pruebas, por funcionalidad
```

| N.º | Grupo | Documentación | Resultado | Estado |
|---|---|---|---|---|
{table}
| — | Pruebas complementarias | [README](complementarias/README.md) | — | {total_comp} funciones |

## Ejecutar (PowerShell, desde la raíz del repositorio)
```powershell
python ai-service\\scripts\\pruebas\\generar_reportes.py                # los 10 grupos con mocks + sus HTML
python ai-service\\scripts\\pruebas\\generar_reportes.py 05 --mostrar    # un grupo, mostrando la salida de pytest
python ai-service\\scripts\\pruebas\\generar_indices.py                 # regenerar esta documentación
cd ai-service; $env:PYTHONPATH='src;.'; .\\.venv\\Scripts\\python.exe -m pytest tests -q   # suite completa (mocks)
```
Las pruebas MCP necesitan el paquete `mcp` y se ejecutan con `.venv-mcp` (con `.venv` se omiten). Todas las pruebas de esta
carpeta usan mocks: `guards.py` bloquea red, base de datos y variables sensibles. Las evaluaciones con servicios reales
(EX, VES, R-VES, TS, estabilidad, E2E) están en `scripts/eval/` y `eval/sql/results/`, fuera de `tests/`.
""", encoding="utf-8")
    sel_total = len(selected)
    print(f"archivos={len(files)} funciones={total} seleccionadas={sel_total} complementarias_en_carpeta={total_comp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
