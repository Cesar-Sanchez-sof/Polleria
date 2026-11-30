"""Detecta si un corpus RAG quedó desactualizado respecto al ERP y lista los documentos a revisar (actualización
incremental). Solo lectura: Prisma, archivos del ERP y, con --pg, el catálogo de PostgreSQL (nunca filas).

    set PYTHONPATH=src
    .venv\\Scripts\\python.exe scripts\\rag\\sincronizar_conocimiento.py --corpus v2 --pg --generar      (línea base)
    .venv\\Scripts\\python.exe scripts\\rag\\sincronizar_conocimiento.py --corpus v2 --pg --informe out.json  (diferencias)

Corpus: ``v1`` (erp_ai_rag_v1, 18 fragmentos) o ``v2`` (knowledge/rag_v2_sql_knowledge.json). Manifiestos en
``knowledge/manifiestos/<corpus>.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from ai_service.knowledge.corpus import build_corpus, load_json
from ai_service.knowledge.sync import Doc, build_manifest, compare, dependencies, prisma_models, sha, validate

SERVICE = Path(__file__).resolve().parents[2]
ROOT = SERVICE.parent
KNOWLEDGE = SERVICE / "knowledge"


def corpus_docs(name: str) -> tuple[list[Doc], str]:
    if name == "v1":
        frags = build_corpus(*(load_json(KNOWLEDGE / f) for f in ("erp_schema_metadata.json", "glossary_v1.json",
                                                                  "rules_v1.json", "metrics_v1.json", "sql_examples_v1.json")))
        return [Doc(id=f.fuente, texto=f.contenido) for f in frags], "erp_ai_rag_v1"
    path = KNOWLEDGE / ("rag_v2_sql_knowledge.json" if name == "v2" else f"rag_{name}_knowledge.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Doc(id=d["id"], texto=f"{d['texto']} {d['evidencia']}", tablas=tuple(d["tablas"]), fuente=d["fuente"])
            for d in data["documentos"]], data["version"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="v2")
    ap.add_argument("--pg", action="store_true", help="incluir el esquema real (PostgreSQL de solo lectura)")
    ap.add_argument("--generar", action="store_true", help="guardar el manifiesto actual como línea base")
    ap.add_argument("--informe", type=Path, default=None)
    a = ap.parse_args()
    allow = json.loads((KNOWLEDGE / "allowlist.readonly_erp.json").read_text(encoding="utf-8"))
    grants = allow["roles"]["contador_demo"]
    docs, corpus = corpus_docs(a.corpus)
    pg = None
    if a.pg:
        import psycopg
        from dotenv import dotenv_values

        from ai_service.knowledge.sync import pg_snapshot

        with psycopg.connect(dotenv_values(SERVICE / ".env")["DATABASE_URL_READONLY"], connect_timeout=15) as conn:
            conn.read_only = True
            pg = pg_snapshot(conn, grants)
    known = list(allow["tables"])
    files = sorted({f for d in docs for f in dependencies(d, known)["archivos"]})
    file_hashes = {f: (sha((ROOT / f.split("#")[0]).read_bytes()) if (ROOT / f).exists() else "NO_EXISTE") for f in files}
    manifest = build_manifest(
        prisma=prisma_models((ROOT / "prisma" / "schema.prisma").read_text(encoding="utf-8"), known), pg=pg,
        allowlist=sha((KNOWLEDGE / "allowlist.readonly_erp.json").read_bytes()),
        modules=sha((KNOWLEDGE / "erp_modules_v1.json").read_bytes()),
        rules=sha((KNOWLEDGE / "business_rules_v2.json").read_bytes()),
        files=file_hashes, docs=docs, known_tables=known, corpus=corpus,
    )
    manifest["generado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    problems = validate(docs, grants, pg, known)
    missing_files = [f for f, h in file_hashes.items() if h == "NO_EXISTE"]
    target = KNOWLEDGE / "manifiestos" / f"{a.corpus}.json"
    report: dict = {"corpus": corpus, "documentos": len(docs), "validacion": problems, "archivos_citados_inexistentes": missing_files,
                    "cobertura_tablas": sorted({t for d in manifest["documentos"].values() for t in d["tablas"]}),
                    "tablas_sin_cobertura": sorted(set(known) - {t for d in manifest["documentos"].values() for t in d["tablas"]})}
    if target.exists() and not a.generar:
        report["diferencias"] = compare(json.loads(target.read_text(encoding="utf-8")), manifest)
    if a.generar:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        report["manifiesto"] = str(target.relative_to(SERVICE))
    if a.informe:
        a.informe.parent.mkdir(parents=True, exist_ok=True)
        a.informe.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k != "validacion" else v[:40]) for k, v in report.items()}, ensure_ascii=False, indent=1)[:6000])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
