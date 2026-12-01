"""Comprueba, SIN RED, que una configuración Milvus (colección + huella aprobada) es coherente con los metadatos de
esquema y el corpus v1 locales, es decir, que el servicio ARRANCARÍA con ese par. Sirve para preparar la transición de
Zilliz tras integrar ``develop`` y para comprobar que la reversión vuelve a un par válido.

    cd ai-service
    .venv\\Scripts\\python.exe scripts\\rag\\verificar_par_rag.py                       # metadatos actuales
    .venv\\Scripts\\python.exe scripts\\rag\\verificar_par_rag.py --metadatos <json>    # p. ej. los regenerados de develop
    .venv\\Scripts\\python.exe scripts\\rag\\verificar_par_rag.py --coleccion erp_ai_rag_v2 --huella 0a52719a...

No contacta con Zilliz (el cliente es un sustituto que falla si se usa): solo valida la configuración y la huella con el
mismo código del servicio (``_load_rag_settings`` y ``build_retriever``). No imprime credenciales.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVICE / "src"))

from ai_service.config.settings import ServiceConfigError, _load_rag_settings  # noqa: E402
from ai_service.knowledge.corpus import build_corpus, corpus_fingerprint, load_json  # noqa: E402
from ai_service.retrieval.factory import CorpusNotApproved, build_retriever  # noqa: E402


class _NoEmbedder:
    dimension = 384

    def embed(self, texts):  # pragma: no cover - nunca se llama: no hay red ni búsqueda
        raise AssertionError("sin embeddings en la verificación")


def _no_client():  # pragma: no cover
    raise AssertionError("la verificación no contacta con Zilliz")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadatos", type=Path, default=SERVICE / "knowledge" / "erp_schema_metadata.json")
    ap.add_argument("--coleccion", default=None, help="por defecto, la de ai-service/.env")
    ap.add_argument("--huella", default=None, help="por defecto, AI_RAG_REMOTE_CORPUS_SHA256 de ai-service/.env")
    a = ap.parse_args()
    k = SERVICE / "knowledge"
    corpus = build_corpus(load_json(a.metadatos), *(load_json(k / f) for f in (
        "glossary_v1.json", "rules_v1.json", "metrics_v1.json", "sql_examples_v1.json")))
    fingerprint = corpus_fingerprint(corpus)
    from ai_service.config.settings import read_dotenv_keys

    env = dict(read_dotenv_keys(SERVICE / ".env"))
    env["AI_RAG_MODE"] = "milvus"
    if a.coleccion:
        env["AI_RAG_MILVUS_COLLECTION"] = a.coleccion
    if a.huella:
        env["AI_RAG_REMOTE_CORPUS_SHA256"] = a.huella
    schema_version = load_json(a.metadatos)["schema_sha256"][:12]
    print(f"metadatos: {a.metadatos.name} (versión de esquema {schema_version}) | corpus: {len(corpus)} fragmentos | "
          f"huella local: {fingerprint[:12]}…")
    try:
        rag = _load_rag_settings(env, {})
    except ServiceConfigError as exc:
        print(f"CONFIGURACIÓN INVÁLIDA: {exc}")
        return 2
    print(f"configuración: colección {rag.collection} | huella aprobada {rag.approved_corpus_sha256[:12]}…")
    try:
        build_retriever(rag, corpus, embedder=_NoEmbedder(), milvus_client_factory=_no_client)
    except CorpusNotApproved as exc:
        print(f"NO ARRANCARÍA: {exc} (hay que cambiar colección, huella y metadatos JUNTOS)")
        return 1
    print("OK: el servicio arrancaría con este par (colección + huella + metadatos).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
