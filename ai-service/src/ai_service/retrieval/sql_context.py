"""Contexto de conocimiento para el prompt de la ruta libre de XiYanSQL (``AI_RAG_CORPUS=v2``).

Corpus: ``knowledge/rag_v2_sql_knowledge.json``. Cada documento tiene tipo (restricción, patrón SQL, regla,
indicador, fórmula, relación, estado, sinónimo, jerarquía, ejemplo), módulos, tablas, operaciones, conceptos,
fuente y versión. El ``texto`` (español, con conceptos y la evidencia) se indexa para recuperar; la ``evidencia``
(inglés, breve) es lo único que llega al prompt.

Dos estrategias de selección (comparadas en ``eval/sql/results/optimizacion_rag_v2``):

- ``naive``: los ``k`` primeros de la recuperación híbrida (léxico + E5, RRF) sobre todo el corpus.
- ``plan``: recuperación híbrida **subordinada al plan**. Solo se admiten documentos cuyas tablas están todas
  en el prompt (los generales de SQL, sin tablas, solo si su operación coincide con la del plan), en el orden de la
  recuperación. Sin duplicados.
- ``plan_prio``: el mismo filtro, ordenado por tipo (restricciones → conocimiento de las tablas → patrones →
  ejemplos) y, dentro de cada tipo, por el puesto de la recuperación (variante evaluada; ver el informe).

El RAG informa: nunca añade tablas al prompt, no amplía permisos y el validador SQL sigue mandando.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from ai_service.orchestrator.ports import ContextDoc, Fragment

KNOWLEDGE_FILE = "rag_v2_sql_knowledge.json"
MODES = ("naive", "plan", "plan_prio")
# Prioridad por tipo (menor = antes). Las restricciones van primero porque condicionan la forma del SQL.
_PRIORITY = {"restriccion": 0, "regla": 1, "indicador": 1, "formula": 1, "relacion": 1, "estado": 1,
             "jerarquia": 1, "distincion": 1, "sinonimo": 2, "patron_sql": 3, "ejemplo": 4}
_AGGREGATE_HINTS = ("count", "total", "sum", "avg", "average", "amount", "quantity", "number")


@dataclass(frozen=True)
class KnowledgeDoc:
    id: str
    tipo: str
    modulos: tuple[str, ...]
    tablas: tuple[str, ...]
    operaciones: tuple[str, ...]
    conceptos: tuple[str, ...]
    fuente: str
    version: str
    texto: str
    evidencia: str
    destinos: tuple[str, ...] = ("interprete", "xiyan")

    def fragment(self) -> Fragment:
        """Documento de recuperación (no es lo que va al prompt)."""
        contenido = f"{self.texto} Conceptos: {', '.join(self.conceptos)}. {self.evidencia}"
        return Fragment(tipo="regla", fuente=f"v2:{self.id}", version=self.version, contenido=contenido,
                        evidencia_modelo=self.evidencia)

    def context(self) -> ContextDoc:
        return ContextDoc(id=self.id, tablas=self.tablas, evidencia=self.evidencia)


def load_sql_knowledge(path: Path) -> list[KnowledgeDoc]:
    data = json.loads(path.read_text(encoding="utf-8"))
    version = data["version"]
    docs = [KnowledgeDoc(id=d["id"], tipo=d["tipo"], modulos=tuple(d["modulos"]), tablas=tuple(d["tablas"]),
                         operaciones=tuple(d["operaciones"]), conceptos=tuple(d["conceptos"]), fuente=d["fuente"],
                         version=version, texto=d["texto"], evidencia=d["evidencia"],
                         destinos=tuple(d.get("destinos", ("interprete", "xiyan")))) for d in data["documentos"]]
    ids = [d.id for d in docs]
    if len(ids) != len(set(ids)):
        raise ValueError("Ids de documentos duplicados en el corpus v2.")
    if any(d.tipo not in _PRIORITY for d in docs):
        raise ValueError("Tipo de documento desconocido en el corpus v2.")
    return docs


def operations(request: Mapping[str, object] | None) -> set[str]:
    """Operaciones del plan (contrato 1.0): ``intent`` y, si hay métricas de total o conteo, ``aggregate``."""
    if not request:
        return set()
    ops = {str(request.get("intent") or "")}
    metrics = " ".join(str(m) for m in request.get("metrics") or [])  # type: ignore[union-attr]
    if any(word in metrics.lower() for word in _AGGREGATE_HINTS):
        ops.add("aggregate")
    if request.get("order_by") or request.get("limit"):
        ops.add("ranking")
    time = request.get("time")
    if isinstance(time, Mapping) and time.get("grain"):
        ops.add("timeseries")
    return ops - {""}


class SqlContextSelector:
    def __init__(self, docs: Sequence[KnowledgeDoc], retriever: object, *, mode: str = "plan", k: int = 4,
                 destination: str = "xiyan") -> None:
        if mode not in MODES:
            raise ValueError(f"Modo de selección desconocido: {mode}")
        # Solo documentos permitidos para este componente (``destinos``; p. ej. los ejemplos SQL no van a XiYanSQL).
        self._docs = {d.id: d for d in docs if destination in d.destinos}
        self._retriever = retriever
        self.mode = mode
        self.k = k

    def _ranked(self, query: str, depth: int) -> list[KnowledgeDoc]:
        hits = self._retriever.retrieve(query, depth)  # type: ignore[attr-defined]
        out = []
        for fragment in hits:
            doc = self._docs.get(fragment.fuente.removeprefix("v2:"))
            if doc is not None and doc not in out:
                out.append(doc)
        return out

    def select(self, query: str, tables: Sequence[str], request: Mapping[str, object] | None) -> list[KnowledgeDoc]:
        if not query.strip():
            return []
        if self.mode == "naive":
            return self._ranked(query, self.k)
        chosen = set(tables)
        ops = operations(request)
        ranked = self._ranked(query, len(self._docs))
        position = {d.id: i for i, d in enumerate(ranked)}
        eligible = []
        for doc in self._docs.values():
            if doc.tablas:
                if not set(doc.tablas) <= chosen or (doc.operaciones and not ops & set(doc.operaciones)):
                    continue
            elif not ops & set(doc.operaciones):
                continue
            eligible.append(doc)
        if self.mode == "plan_prio":
            eligible.sort(key=lambda d: (_PRIORITY[d.tipo], position.get(d.id, len(position))))
        else:
            eligible.sort(key=lambda d: position.get(d.id, len(position)))
        return eligible[: self.k]
