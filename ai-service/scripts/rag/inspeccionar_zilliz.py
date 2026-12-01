"""Inspección de SOLO LECTURA de Milvus / Zilliz Cloud (no crea, no sobrescribe, no elimina).

    cd ai-service
    .venv\Scripts\python.exe scripts\rag\inspeccionar_zilliz.py --salida <archivo.json>

Garantía de solo lectura: el cliente de pymilvus se envuelve en :class:`ReadOnlyClient`, que solo deja pasar los
métodos de ``ALLOWED`` (listar, describir, estadísticas, estado de carga, índices y ``query``) y lanza
``PermissionError`` ante cualquier otro (``upsert``, ``insert``, ``delete``, ``create_*``, ``drop_*``, ``load_*``,
``release_*``…). Los métodos invocados se guardan en el informe.

Para cada colección compara, fragmento a fragmento, con el corpus aprobado local (el mismo que usa ``milvus_sync``):
- id, tipo, fuente y versión;
- el texto remoto frente al texto local actual (hash);
- **correspondencia real de vectores**: coseno entre el vector remoto y el embedding E5 calculado EN LOCAL (CPU, sin
  red) del texto remoto y del texto local actual. ≈1,0 indica que el vector corresponde a ese texto.

No imprime ni guarda la URI ni el token. La cuota y el plan contratado no se pueden consultar con la API de datos:
se informa solo el número de colecciones frente al límite documentado del plan Free.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SERVICE_ROOT / "src"))

from ai_service.config.settings import read_dotenv_keys  # noqa: E402
from ai_service.knowledge.corpus import corpus_fingerprint  # noqa: E402
from ai_service.retrieval.milvus_sync import corpus  # noqa: E402

ALLOWED = frozenset({"list_collections", "describe_collection", "get_collection_stats", "get_load_state", "list_indexes",
                     "describe_index", "query", "get_server_version", "has_collection"})


class ReadOnlyClient:
    """Proxy que solo permite métodos de lectura y registra cada llamada."""

    def __init__(self, client) -> None:
        self._client, self.calls = client, []

    def __getattr__(self, name: str):
        if name not in ALLOWED:
            raise PermissionError(f"Operación no permitida en la inspección de solo lectura: {name}")
        self.calls.append(name)
        return getattr(self._client, name)


def h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def cos(a, b) -> float:
    return float(sum(x * y for x, y in zip(a, b)) / ((sum(x * x for x in a) ** 0.5) * (sum(y * y for y in b) ** 0.5)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", required=True)
    args = parser.parse_args()
    env = {**read_dotenv_keys(SERVICE_ROOT / ".env"), **os.environ}
    uri, token = env.get("ZILLIZ_CLOUD_URI", ""), env.get("ZILLIZ_CLOUD_TOKEN", "")
    if not uri.startswith("https://") or not token:
        print("Faltan ZILLIZ_CLOUD_URI / ZILLIZ_CLOUD_TOKEN (no se muestran).")
        return 2
    from pymilvus import MilvusClient

    from ai_service.retrieval.e5_embedder import E5OnnxEmbedder

    client = ReadOnlyClient(MilvusClient(uri=uri, token=token, timeout=20))
    local = {f.fuente: f for f in corpus()}
    embedder = E5OnnxEmbedder()
    local_vec = dict(zip(local, embedder.embed([f.contenido for f in local.values()])))
    report = {"fecha": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "modo": "solo lectura",
              "servidor": str(client.get_server_version()), "corpus_local": {
                  "fragmentos": len(local), "huella": corpus_fingerprint(list(local.values())),
                  "por_version": {}, "modelo_embeddings": "intfloat/multilingual-e5-small (ONNX, CPU)",
                  "dimension": embedder.dimension}, "colecciones": {}}
    for f in local.values():
        report["corpus_local"]["por_version"].setdefault(f.version, []).append(f.fuente)
    names = sorted(client.list_collections())
    for name in names:
        desc = client.describe_collection(name)
        fields = [{"nombre": f.get("name"), "tipo": str(f.get("type")), "params": f.get("params")} for f in desc.get("fields", [])]
        rows = client.query(collection_name=name, filter='id != ""', output_fields=["id", "tipo", "fuente", "version",
                                                                                   "contenido", "vector"], limit=1000)
        remote_text_vec = embedder.embed([r["contenido"] for r in rows]) if rows else []
        frags = []
        for r, ev in zip(rows, remote_text_vec):
            loc = local.get(r["id"])
            frags.append({
                "id": r["id"], "tipo": r["tipo"], "version_remota": r["version"],
                "version_local": loc.version if loc else None, "en_corpus_local": loc is not None,
                "texto_igual_al_local": bool(loc and loc.contenido[: len(r["contenido"])] == r["contenido"]),
                "hash_texto_remoto": h(r["contenido"]), "hash_texto_local": h(loc.contenido) if loc else None,
                "coseno_vector_vs_texto_remoto": round(cos(r["vector"], ev), 5),
                "coseno_vector_vs_texto_local": round(cos(r["vector"], local_vec[r["id"]]), 5) if loc else None,
            })
        idx = []
        for iname in client.list_indexes(collection_name=name):
            d = client.describe_index(collection_name=name, index_name=iname)
            idx.append({k: d.get(k) for k in ("index_type", "metric_type", "field_name")})
        report["colecciones"][name] = {
            "campos": fields, "filas": client.get_collection_stats(name).get("row_count"),
            "estado_carga": str(client.get_load_state(name).get("state")), "indices": idx, "fragmentos": frags,
            "faltan_del_corpus_local": sorted(set(local) - {r["id"] for r in rows}),
            "resumen": {
                "versiones_remotas": sorted({r["version"] for r in rows}),
                "texto_desfasado": sum(1 for f in frags if f["en_corpus_local"] and not f["texto_igual_al_local"]),
                "vector_corresponde_a_su_texto": sum(1 for f in frags if f["coseno_vector_vs_texto_remoto"] >= 0.999),
                "vector_corresponde_al_texto_local_actual": sum(
                    1 for f in frags if (f["coseno_vector_vs_texto_local"] or 0) >= 0.999),
            },
        }
    report["cuota"] = {"colecciones_existentes": len(names), "limite_plan_free_documentado": 5,
                       "plan_contratado": "no consultable con la API de datos: confirmar en la consola de Zilliz"}
    report["metodos_invocados"] = sorted(set(client.calls))
    assert set(client.calls) <= ALLOWED
    Path(args.salida).write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for name, c in report["colecciones"].items():
        print(name, c["filas"], c["estado_carga"], c["resumen"])
    print("métodos invocados:", report["metodos_invocados"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
