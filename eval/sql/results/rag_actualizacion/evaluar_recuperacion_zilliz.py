"""Recuperación de la colección de saldo en Zilliz: anterior (erp_ai_rag_v2) frente a nueva (erp_ai_rag_saldo_b90c3966).

Mismas 16 preguntas del Gold v1 (``ai-service/eval/gold/gold_v1.json``), que se redactó para ESTE corpus (diccionario,
relaciones y reglas de las 4 tablas contables), y mismas métricas (``retrieval.metrics``: Recall@k y MRR). No se mezcla con
las métricas del corpus local del intérprete (v2.x, otra evaluación).

Recuperadores evaluados por colección:
- ``milvus``: solo la búsqueda vectorial en Zilliz (E5-small, prefijo ``query:``, COSINE);
- ``servicio``: el recuperador del servicio (``factory.build_retriever``: híbrido RRF léxico + Milvus, con *fallback*);
- ``exacto-local``: búsqueda exacta en memoria sobre el MISMO corpus (control: el índice ANN no debe perder resultados).

Cada colección se evalúa con el corpus que contiene: la anterior con los metadatos de 250a258 (versión 5e471d76) y la nueva
con los regenerados (ac7d9967). Solo lectura: ``search`` y ``query`` (sin escrituras).

    cd ai-service
    .venv\\Scripts\\python.exe ..\\eval\\sql\\results\\rag_actualizacion\\evaluar_recuperacion_zilliz.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[4] / "ai-service"
sys.path.insert(0, str(SERVICE / "src"))

from ai_service.config.settings import RagSettings, read_dotenv_keys  # noqa: E402
from ai_service.knowledge.corpus import build_corpus, corpus_fingerprint, load_json  # noqa: E402
from ai_service.retrieval.e5_embedder import E5OnnxEmbedder  # noqa: E402
from ai_service.retrieval.factory import build_retriever  # noqa: E402
from ai_service.retrieval.memory_index import VectorRetriever  # noqa: E402
from ai_service.retrieval.metrics import evaluate  # noqa: E402
from ai_service.retrieval.milvus_index import MilvusVectorIndex, milvus_client_factory  # noqa: E402

K = SERVICE / "knowledge"
OUT = Path(__file__).resolve().parent / "recuperacion_zilliz_20261130.json"


def corpus(metadata: dict) -> list:
    return build_corpus(metadata, *(load_json(K / f) for f in ("glossary_v1.json", "rules_v1.json", "metrics_v1.json",
                                                                "sql_examples_v1.json")))


def main() -> int:
    env = read_dotenv_keys(SERVICE / ".env")
    old_meta = json.loads(subprocess.run(["git", "show", "250a258:ai-service/knowledge/erp_schema_metadata.json"], cwd=SERVICE,
                                         capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    cases = {
        "erp_ai_rag_v2 (anterior)": ("erp_ai_rag_v2", corpus(old_meta)),
        "erp_ai_rag_saldo_b90c3966 (nueva)": ("erp_ai_rag_saldo_b90c3966", corpus(load_json(K / "erp_schema_metadata.json"))),
    }
    items = json.loads((SERVICE / "eval" / "gold" / "gold_v1.json").read_text(encoding="utf-8"))["items"]
    embedder = E5OnnxEmbedder()
    factory = milvus_client_factory(env["ZILLIZ_CLOUD_URI"], env["ZILLIZ_CLOUD_TOKEN"])
    rows, per_question, sources = [], {}, {}
    for label, (collection, frags) in cases.items():
        fingerprint = corpus_fingerprint(frags)
        rag = RagSettings(mode="milvus", milvus_uri=env["ZILLIZ_CLOUD_URI"], milvus_token=env["ZILLIZ_CLOUD_TOKEN"],
                          collection=collection, approved_corpus_sha256=fingerprint)
        service, _version = build_retriever(rag, frags, embedder=embedder, milvus_client_factory=factory)
        retrievers = {
            "milvus": VectorRetriever(embedder, MilvusVectorIndex(factory, frags, collection=collection, dimension=embedder.dimension)),
            "servicio": service,
            "exacto-local": VectorRetriever.from_fragments(frags, embedder),
        }
        for name, retriever in retrievers.items():
            row = {"coleccion": label, "huella": fingerprint[:12], "recuperador": name}
            used = []

            def ids(q, k, r=retriever, used=used):
                hits = r.search(q, k) if hasattr(r, "search") else r.retrieve(q, k)
                used.append(getattr(r, "last_source", None))
                return [getattr(h, "id", None) or getattr(h, "fuente", None) or h.fragment.fuente for h in hits]

            for k in (1, 3, 5):
                res = evaluate(items, ids, k)
                row[f"recall@{k}"] = round(res.recall_at_k, 3)
                if k == 5:
                    row["mrr@5"] = round(res.mrr, 3)
                    row["preguntas"] = res.evaluated
                    per_question[(label, name)] = {q: (round(r, 3), round(rr, 3)) for q, r, rr in res.per_question}
            if name == "servicio":
                sources[label] = sorted({s for s in used if s})
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    labels = list(cases)
    regressions = {name: [q for q, (r, _) in per_question[(labels[1], name)].items() if r < per_question[(labels[0], name)][q][0]]
                   for name in ("milvus", "servicio")}
    doc = {"gold": "ai-service/eval/gold/gold_v1.json (16 preguntas, corpus v1 de la colección de saldo)",
           "criterio": "no inferioridad frente a la colección anterior con las mismas preguntas: Recall@5 y MRR@5 nuevos >= "
                       "anteriores y ninguna pregunta con menor recall; control de ANN: milvus == exacto-local",
           "resultados": rows, "fuente_del_servicio": sources, "preguntas_que_empeoran": regressions,
           "por_pregunta": {f"{c} | {n}": v for (c, n), v in per_question.items()}}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("preguntas que empeoran:", regressions, "| fuente del servicio:", sources)
    return 0


if __name__ == "__main__":
    sys.exit(main())
