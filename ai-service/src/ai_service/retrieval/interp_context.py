"""Conocimiento RAG para el intérprete OpenAI (``AI_RAG_INTERPRETER``), en la MISMA llamada de interpretación.

Modos (comparados en eval/sql/results/rag_actualizacion):
- ``v21``: los ``k`` documentos más relevantes del corpus v2.1 permitidos para el intérprete (``destinos``).
- ``v21_familias``: además, documentos generados del catálogo de consultas entrenadas con la FORMA de salida de cada
  familia (qué agrupa, qué métricas devuelve, que no filtra): ayuda a no elegir una familia cuya salida no es la pedida.
- ``v21_selectivo``: igual que ``v21_familias``, pero solo recupera cuando la pregunta lo justifica (agregaciones,
  agrupaciones, rankings, comparaciones, estados, conceptos que se confunden); en preguntas simples no añade nada.

Se envía el ``texto`` (español) de cada documento, recortado. El conocimiento informa la interpretación; no son datos.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

from ai_service.orchestrator.ports import Fragment
from ai_service.retrieval.sql_context import KnowledgeDoc

MODES = ("v21", "v21_familias", "v21_selectivo")
MAX_DOC_CHARS = 400
# Señales de una pregunta que se beneficia de conocimiento (agregación, agrupación, ranking, comparación, estados,
# conceptos que se confunden). Sin ellas, la pregunta es simple y el intérprete no recibe documentos.
_COMPLEX_RE = re.compile(
    r"\b(por cada|por (?:tipo|medio|proveedor|producto|plato|mes|dia|cuenta|mesa|caja|libro|unidad|categoria)|cada|promedio|"
    r"porcentaje|%|participacion|ranking|mas vendid|mayor|menor|top|primer|ultim|compar|diferencia|variacion|frente|vs|"
    r"pendiente|sin (?:ventas|movimientos|comprobante)|cancelad|anulad|cerrad|abiert|stock|valor|costo|precio|ingreso|"
    r"factur|cobr|saldo|debe|haber|total|solo|unicamente|desglos|agrupad)", re.I)


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def family_docs(catalog) -> list[KnowledgeDoc]:
    """Una ficha por consulta entrenada: forma de salida y límites (generada del catálogo; sin datos)."""
    shapes = {"escalar": "un único total", "agrupada": "una fila por grupo", "ranking": "los primeros de un ranking",
              "serie": "una fila por día", "lista": "una fila por registro", "comparacion": "dos totales comparados"}
    out = []
    for family in catalog:
        groups = ", ".join(family.labels) or "sin agrupación"
        metrics = ", ".join(f"{label[1].lower()} ({m})" for m, label in family.metrics.items())
        text = (f"Consulta entrenada {family.id} («{family.titulo}»): devuelve {shapes.get(family.shape, family.shape)}"
                f"{'' if family.shape in ('escalar', 'comparacion') else f' (agrupa por {groups})'} con {metrics}. "
                f"No admite filtros propios salvo elegir un valor de su agrupación. Úsala solo si la pregunta pide esa forma.")
        out.append(KnowledgeDoc(id=f"familia:{family.id}", tipo="familia", modulos=(), tablas=family.real_tables,
                                operaciones=(), conceptos=(family.titulo, family.descripcion), fuente="query_families_v1.json",
                                version="familias", texto=text[:MAX_DOC_CHARS], evidencia=text[:MAX_DOC_CHARS],
                                destinos=("interprete",)))
    return out


def needs_knowledge(message: str) -> bool:
    return bool(_COMPLEX_RE.search(_fold(message)))


class InterpreterKnowledge:
    def __init__(self, docs: Sequence[KnowledgeDoc], retriever: object, *, mode: str = "v21", k: int = 4) -> None:
        if mode not in MODES:
            raise ValueError(f"Modo desconocido: {mode}")
        self._docs = {f"v2:{d.id}": d for d in docs if "interprete" in d.destinos}
        self._retriever = retriever
        self.mode = mode
        self.k = k

    @staticmethod
    def fragments(docs: Sequence[KnowledgeDoc]) -> list[Fragment]:
        return [d.fragment() for d in docs if "interprete" in d.destinos]

    def select(self, message: str, history: Sequence[str] = ()) -> list[KnowledgeDoc]:
        if self.mode == "v21_selectivo" and not needs_knowledge(" ".join([*history, message])):
            return []
        query = " ".join([*history[-1:], message])
        hits = self._retriever.retrieve(query, self.k * 3)  # type: ignore[attr-defined]
        chosen: list[KnowledgeDoc] = []
        families = 0
        for fragment in hits:
            doc = self._docs.get(fragment.fuente)
            if doc is None or doc in chosen:
                continue
            if doc.tipo == "familia":
                if self.mode == "v21" or families >= 2:
                    continue
                families += 1
            chosen.append(doc)
            if len(chosen) >= self.k:
                break
        return chosen

    @staticmethod
    def texts(docs: Sequence[KnowledgeDoc]) -> list[str]:
        return [d.texto[:MAX_DOC_CHARS] for d in docs]
