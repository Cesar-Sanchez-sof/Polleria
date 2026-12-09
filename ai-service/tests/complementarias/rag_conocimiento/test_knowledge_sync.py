"""Sincronización del conocimiento RAG con el ERP (``knowledge/sync.py``) y corpus v2.1."""

from __future__ import annotations
from rutas import SERVICE_ROOT  # noqa: E402  (raíz de tests/; ver conftest.py)

import json
from pathlib import Path

from guards import GuardedTestCase

from ai_service.knowledge.sync import Doc, build_manifest, compare, dependencies, prisma_models, validate
from ai_service.retrieval.factory import build_local_retriever
from ai_service.retrieval.sql_context import SqlContextSelector, load_sql_knowledge

ROOT = SERVICE_ROOT
GRANTS = {"product": ["id", "name", "current_stock"], "order_item": ["id", "product_id", "quantity"]}
PRISMA = '''model Product {
  id   Int @id
  name String
  @@map("product")
}
model Secret {
  id Int @id
  @@map("app_user")
}'''


def manifest(prisma_text=PRISMA, enums=None, files=None, docs=None):
    pg = {"columnas": {"product": {"id": {"tipo": "integer"}}}, "no_autorizadas_hash": {}, "fks": [],
          "enums": enums or {"product.type": ["RawMaterial"]}}
    docs = docs or [Doc("stock", "Stock is product.current_stock.", ("product",), "lib/stock.ts L1"),
                    Doc("ventas", "Units are order_item.quantity.", ("order_item",))]
    return build_manifest(prisma=prisma_models(prisma_text, GRANTS), pg=pg, allowlist="a", modules="m", rules="r",
                          files=files or {"lib/stock.ts": "h1"}, docs=docs, known_tables=GRANTS, corpus="t")


class SyncTests(GuardedTestCase):
    def test_prisma_hash_only_for_authorized_tables(self) -> None:
        self.assertEqual(set(prisma_models(PRISMA, GRANTS)), {"product"})

    def test_no_change_no_affected_documents(self) -> None:
        diff = compare(manifest(), manifest())
        self.assertEqual(diff["documentos_afectados"], {})

    def test_schema_enum_and_file_changes_mark_only_dependent_documents(self) -> None:
        base = manifest()
        changed = manifest(prisma_text=PRISMA.replace("name String", "name String\n  price Decimal"))
        diff = compare(base, changed)
        self.assertEqual(diff["tablas_cambiadas"], ["product"])
        self.assertEqual(set(diff["documentos_afectados"]), {"stock"})
        diff = compare(base, manifest(files={"lib/stock.ts": "h2"}))
        self.assertEqual(set(diff["documentos_afectados"]), {"stock"})
        diff = compare(base, manifest(enums={"product.type": ["RawMaterial", "Service"]}))
        self.assertIn("product", diff["tablas_cambiadas"])

    def test_dependencies_and_validation(self) -> None:
        doc = Doc("x", "Use product.current_stock and product.secret_col; see lib/a/b.tsx.", ("product",), "")
        deps = dependencies(doc, GRANTS)
        self.assertEqual(deps["archivos"], ["lib/a/b.tsx"])
        problems = validate([doc, Doc("v1", "Tabla product: algo. Columnas: id, name (nombre), password.")], GRANTS)
        refs = {p["ref"] for p in problems}
        self.assertIn("product.secret_col", refs)
        self.assertIn("product.password", refs)
        self.assertNotIn("product.name", refs)


class CorpusV21Tests(GuardedTestCase):
    def test_v21_keeps_all_v2_documents_and_is_valid(self) -> None:
        v2 = {d.id for d in load_sql_knowledge(ROOT / "knowledge" / "rag_v2_sql_knowledge.json")}
        v21 = load_sql_knowledge(ROOT / "knowledge" / "rag_v21_knowledge.json")
        self.assertTrue(v2 <= {d.id for d in v21})
        allow = json.loads((ROOT / "knowledge" / "allowlist.readonly_erp.json").read_text(encoding="utf-8"))
        docs = [Doc(d.id, f"{d.texto} {d.evidencia}", d.tablas, d.fuente) for d in v21]
        self.assertEqual(validate(docs, allow["roles"]["contador_demo"], None, allow["tables"]), [])

    def test_examples_never_reach_xiyansql(self) -> None:
        docs = load_sql_knowledge(ROOT / "knowledge" / "rag_v21_knowledge.json")
        retriever, _ = build_local_retriever([d.fragment() for d in docs], "lexico")
        xiyan = SqlContextSelector(docs, retriever, mode="naive", k=60, destination="xiyan")
        self.assertFalse([d for d in xiyan.select("ejemplo promedio por pedido unidades", [], {}) if d.tipo == "ejemplo"])
        interp = SqlContextSelector(docs, retriever, mode="naive", k=60, destination="interprete")
        self.assertTrue([d for d in interp.select("ejemplo promedio por pedido unidades", [], {}) if d.tipo == "ejemplo"])

    def test_v1_audit_finds_unauthorized_columns(self) -> None:
        from ai_service.knowledge.corpus import build_corpus, load_json

        k = ROOT / "knowledge"
        frags = build_corpus(*(load_json(k / f) for f in ("erp_schema_metadata.json", "glossary_v1.json", "rules_v1.json",
                                                          "metrics_v1.json", "sql_examples_v1.json")))
        allow = json.loads((k / "allowlist.readonly_erp.json").read_text(encoding="utf-8"))
        problems = validate([Doc(f.fuente, f.contenido) for f in frags], allow["roles"]["contador_demo"])
        self.assertIn("journal_entry.responsible", {p["ref"] for p in problems})
