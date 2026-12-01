"""Respaldo definitivo de Modelo R (consolidada + AI_ROBUST), 2026-11-30. Solo LEE el repositorio y ESCRIBE en esta carpeta.

    ai-service\\.venv\\Scripts\\python.exe eval\\sql\\results\\modelo_r_final_20261130\\crear_respaldo.py huella-previos <salida.json>
    ai-service\\.venv\\Scripts\\python.exe eval\\sql\\results\\modelo_r_final_20261130\\crear_respaldo.py crear
    ai-service\\.venv\\Scripts\\python.exe eval\\sql\\results\\modelo_r_final_20261130\\crear_respaldo.py verificar

- No copia .env*, entornos virtuales, __pycache__ ni copias *.v184* (temporales).
- El adaptador se copia del respaldo consolidado anterior (idéntico) y se verifica contra el origen en WSL.
- Los respaldos anteriores no se tocan: ``huella-previos`` permite comprobarlo antes y después.
"""

from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SVC = ROOT / "ai-service"
RESULTS = HERE.parent
PREV = RESULTS / "modelo_r_optimizacion_semantica" / "respaldo_consolidado_20261126"
ADAPTER_WSL = "/home/ronaldo/proyectos/modeloQLoRA/outputs/adapters/xiyansql_v17_json_v10_balanced_full"
ADAPTER_SHA = "5c0c8ad5af1a6d2e61a721889b6604f4c23828f99dfc623b0d297f8dc03478aa"

CODE_DIRS = ["src", "tests", "scripts", "knowledge", "inference_server", "docs", "deploy", "requirements"]
CODE_FILES = ["pyproject.toml", ".gitignore", ".env.example"]
FRONTEND = ["lib/ai-assistant/contract.ts", "lib/ai-assistant/contract-final.test.ts", "components/ai-assistant/AssistantWidget.tsx"]
EXCLUDE = [".env", ".env.*", "*.pyc", "*.v184_backup", "*.v184_compact_backup", "*.safetensors"]
EXCLUDE_DIRS = {"__pycache__", ".venv", ".venv-mcp", ".pytest_cache", "node_modules", ".mypy_cache", ".ruff_cache"}
PREVIOUS_BACKUPS = [
    "modelo_r_optimizacion_semantica/respaldo_consolidado_20261126",
    "modelo_r_optimizacion_semantica/instantanea_final",
    "modelo_r_compuestas/instantanea_final",
    "modelo_r_compuestas_v2/instantanea_final",
    "modelo_r_optimizacion_sin_entrenamiento/respaldo_inicial",
    "modelo_r_optimizacion_sin_entrenamiento/respaldo_fase2",
    "respaldo_pre_mejora_20261125",
]
FLAGS = {
    "AI_METRICS_CATALOG": "1", "AI_PERIOD_YEAR": "1", "AI_SEMANTIC_REPAIR": "1", "AI_EXPLAIN_CONTEXT": "1",
    "AI_RAG_INTERPRETER": "v21_familias", "AI_INTEGRAL": "proyeccion,cuentas", "AI_COMPOSITE": "2",
    "AI_PERIOD_RANGES": "1",
    "AI_ROBUST": "claves,estados,sin_movimientos,metricas,empates,pedidos,inventario,jerarquia,periodos,pronosticos",
}
DISABLED = {
    "AI_RAG_CORPUS": "v1 (por defecto): la inyección de v2/v21 en XiYanSQL no mejoró el reservado (16 → 15)",
    "AI_RAG_SQL_K": "por defecto (4): solo relevante con AI_RAG_CORPUS experimental",
    "XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS": "sin definir: perfil estable de 1 024 tokens",
    "AI_EVAL_LLM_REPLAY / _WRITE / _STRICT": "solo evaluación",
    "AI_TRACE_FILE": "solo evaluación (trazas completas a archivo)",
}
EVIDENCE = [
    "modelo_r_comparacion_robust/INFORME_CIERRE_MODELO_R.md",
    "modelo_r_comparacion_robust/transiciones_AB.json",
    "modelo_r_comparacion_robust/atribucion_reglas_AB.json",
    "modelo_r_comparacion_robust/categorias_error_AB.json",
    "modelo_r_comparacion_robust/auditoria_filtros_implicitos.json",
    "modelo_r_comparacion_robust/metricas_no_comparables_B.json",
    "modelo_r_comparacion_robust/configuracion_efectiva.json",
    "modelo_r_comparacion_robust/A/metricas_ts.json", "modelo_r_comparacion_robust/A/metricas_ves.json",
    "modelo_r_comparacion_robust/A/estructura.json",
    "modelo_r_comparacion_robust/B/metricas_ts.json", "modelo_r_comparacion_robust/B/metricas_ves.json",
    "modelo_r_comparacion_robust/B/estructura.json",
    "modelo_r_optimizacion_semantica/INFORME_OPTIMIZACION_SEMANTICA.md",
    "modelo_r_350_consolidado/INFORME_FINAL_MODELO_R.md",
    "modelo_r_350_consolidado/INFORME_EVALUACION_350_POST.md",
    "modelo_r_350_consolidado/metricas_ts.json", "modelo_r_350_consolidado/metricas_ves.json",
    "modelo_r_compuestas/INFORME_CONSULTAS_COMPUESTAS.md",
    "modelo_r_compuestas_v2/INFORME_CONSOLIDACION_COMPUESTAS.md",
    "modelo_r_optimizacion_sin_entrenamiento/INFORME_OPTIMIZACION_INTEGRAL_FASE2.md",
    "rag_actualizacion/INFORME_RAG_ACTUALIZADO.md",
    "rag_actualizacion/INFORME_CONSOLIDADO_350_ESTRATEGIA_D.md",
    "rag_actualizacion/PROCEDIMIENTO_MILVUS_ZILLIZ.md",
    "optimizacion_rag_v2/INFORME_OPTIMIZACION_RAG_V2.md",
    "optimizacion_rag_v2/zilliz_estado.json",
    "rag_actualizacion/zilliz_estado_20261130.json",
    "rag_actualizacion/PLAN_ACTUALIZACION_ZILLIZ_FINAL.md",
    "rag_actualizacion/verificacion_pares_rag_20261130.txt",
    "rag_actualizacion/erp_schema_metadata_develop_ddcd06b.json",
]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def excluded(p: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in p.parts) or any(fnmatch.fnmatch(p.name, pat) for pat in EXCLUDE)


def tree_hashes(base: Path) -> dict[str, str]:
    return {str(f.relative_to(base)).replace("\\", "/"): sha(f) for f in sorted(base.rglob("*")) if f.is_file()}


def huella_previos(out: str) -> None:
    doc = {d: tree_hashes(RESULTS / d) for d in PREVIOUS_BACKUPS if (RESULTS / d).exists()}
    Path(out).write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print({d: len(v) for d, v in doc.items()})


def copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def crear() -> None:
    code = HERE / "codigo"
    if code.exists():
        raise SystemExit("codigo/ ya existe: no se sobrescribe un respaldo")
    n = 0
    for d in CODE_DIRS:
        for f in (SVC / d).rglob("*"):
            if f.is_file() and not excluded(f.relative_to(SVC)):
                copy(f, code / "ai-service" / f.relative_to(SVC)); n += 1
    for name in CODE_FILES:
        if (SVC / name).exists():
            copy(SVC / name, code / "ai-service" / name); n += 1
    for rel in FRONTEND:
        # Las pruebas se guardan como «.respaldo»: vitest recoge cualquier **/*.test.ts (también dentro de eval/).
        copy(ROOT / rel, code / (rel + ".respaldo" if rel.endswith(".test.ts") else rel)); n += 1
    # Adaptador: copia del respaldo anterior + verificación contra el origen (WSL, solo lectura).
    ad = HERE / "adaptador_qlora_v17"
    for f in (PREV / "adaptador_qlora_v17").iterdir():
        copy(f, ad / f.name)
    origin = subprocess.run(["wsl.exe", "-e", "sha256sum", f"{ADAPTER_WSL}/adapter_model.safetensors"],
                            capture_output=True, text=True).stdout.split()[:1]
    local = sha(ad / "adapter_model.safetensors")
    assert local == ADAPTER_SHA and origin == [ADAPTER_SHA], (local, origin)
    # Conocimiento (corpus v2.1.1, manifiestos, reglas, corpus v1 de Milvus).
    kn = HERE / "conocimiento"
    for f in (SVC / "knowledge").rglob("*"):
        if f.is_file() and not f.name.startswith("allowlist."):
            copy(f, kn / f.relative_to(SVC / "knowledge"))
    # Configuración.
    cfg = HERE / "configuracion"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "banderas_produccion.env").write_text(
        "# Modelo R: configuración final recomendada (2026-11-30). NO está activada en producción.\n"
        + "".join(f"{k}={v}\n" for k, v in FLAGS.items())
        + "# Desactivados a propósito (no definir):\n" + "".join(f"#   {k}: {v}\n" for k, v in DISABLED.items()),
        encoding="utf-8")
    status = git("status", "--porcelain=v1", "-uall", "--", "ai-service", "lib", "components")
    eff = {
        "fecha": dt.datetime.now().isoformat(timespec="seconds"), "git_head": git("rev-parse", "HEAD").strip(),
        "rama": git("rev-parse", "--abbrev-ref", "HEAD").strip(), "banderas": FLAGS, "desactivados": DISABLED,
        "modelo_sql": "XiYanSQL-QwenCoder-7B-2504 + QLoRA v1.7 (xiyansql_v17_json_v10_balanced_full)",
        "adaptador_sha256": ADAPTER_SHA, "perfil_inferencia": "iniciar_xiyan.ps1 -Warmup -QueueWait 10 (1 024 / 768 tokens)",
        "interprete_explicador": "OpenAI gpt-6-luna, esfuerzo low",
        "embeddings": "intfloat/multilingual-e5-small (ONNX, CPU, 384 dimensiones)",
        "corpus_interprete": "v2.1.2 local (knowledge/rag_v21_knowledge.json, manifiestos/v21.json)",
        "corpus_milvus": "v1 (18 fragmentos, huella 0a52719a) en erp_ai_rag_v2 (AI_RAG_MILVUS_COLLECTION explícita)",
        "cambios_locales": len(status.splitlines()),
    }
    (cfg / "configuracion_efectiva.json").write_text(json.dumps(eff, ensure_ascii=False, indent=1), encoding="utf-8")
    # Evidencias (solo informes y métricas resumidas; las corridas completas siguen en su carpeta).
    for rel in EVIDENCE:
        if (RESULTS / rel).exists():
            copy(RESULTS / rel, HERE / "evidencias" / rel)
    manifest()
    print(f"[RESPALDO] código {n} archivos | adaptador verificado (local y WSL = {ADAPTER_SHA[:8]}…)")


def manifest() -> None:
    files = {k: v for k, v in tree_hashes(HERE).items() if k != "MANIFEST.json"}
    doc = {"fecha": dt.datetime.now().isoformat(timespec="seconds"), "git_head": git("rev-parse", "HEAD").strip(),
           "descripcion": "Modelo R final: consolidada + AI_ROBUST + definiciones de negocio (2026-11-30). Benchmark de 350 (sin las definiciones): TS 66,86 %, EX_r 84,29 %",
           "banderas": FLAGS, "archivos": len(files), "sha256": files}
    (HERE / "MANIFEST.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[MANIFIESTO] {len(files)} archivos")


def verificar() -> None:
    m = json.loads((HERE / "MANIFEST.json").read_text(encoding="utf-8"))["sha256"]
    bad = [k for k, v in m.items() if not (HERE / k).exists() or sha(HERE / k) != v]
    print("OK" if not bad else bad, len(m))


if __name__ == "__main__":
    {"huella-previos": lambda: huella_previos(sys.argv[2]), "crear": crear, "manifiesto": manifest,
     "verificar": verificar}[sys.argv[1]]()
