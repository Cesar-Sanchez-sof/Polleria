"""Interfaz ``LlmProvider`` y contratos del Modelo 1 (T014, D-12 APROBADA).

El orquestador depende solo de :class:`LlmProvider`; cambiar de proveedor equivale a escribir un
adaptador nuevo. **En B2 no existe ningún adaptador real** ni llamadas a APIs comerciales; el
proveedor y el presupuesto siguen pendientes (P-22).

Protecciones de diseño:

- La entrada de la tarea ``explicar`` **no tiene ningún campo para cifras**: solo identificadores
  de marcador (BR-2, BR-13). Las cifras las inserta después el orquestador con los valores del
  SQL Executor o del motor financiero; la validación de marcadores contra resultados autorizados
  corresponde a T023 (B3).
- Las salidas son estructuradas y se validan con Pydantic (``extra="forbid"``, tipos estrictos).
"""

from __future__ import annotations

import re
from typing import Annotated, Literal, Protocol

from pydantic import Field, field_validator

from ai_service.http.schemas import (
    MAX_HISTORY_TURNS,
    AccountCode,
    MarkerId,
    Money,
    NonBlankMessage,
    Period,
    ScreenContext,
    StrictModel,
    TraceId,
    Turn,
)

Intent = Literal["consulta_financiera", "seguimiento", "escritura", "fuera_de_dominio"]
MARKER_IN_TEXT = re.compile(r"\{\{([^{}]*)\}\}")
MARKER_ID = re.compile(r"^[ce][0-9]{1,3}$")  # cN: cifra verificada; eN: texto de fila insertado por el backend
TextMarkerId = Annotated[str, Field(pattern=r"^[ce][0-9]{1,3}$")]
FamilyId = Annotated[str, Field(pattern=r"^[a-z][a-z_]{2,59}$")]
# Textos del backend para el Modelo 1: sin dígitos, llaves ni datos de filas.
PlainLabel = Annotated[str, Field(min_length=1, max_length=90, pattern=r"^[^\d{}]+$")]


class Meaning(StrictModel):
    """Significado genérico de un marcador (p. ej. "importe del plato con más ingresos"), nunca su valor."""

    marcador: TextMarkerId
    significado: PlainLabel


# --------------------------------------------------------------------------- entradas


class InterpretInput(StrictModel):
    tarea: Literal["interpretar"]
    mensaje: NonBlankMessage
    historial: Annotated[list[Turn], Field(max_length=MAX_HISTORY_TURNS)] = Field(default_factory=list)
    contexto: ScreenContext | None = None
    # ``AI_RAG_INTERPRETER``: conocimiento verificado del ERP recuperado para esta pregunta (reglas, relaciones,
    # distinciones y formas de las consultas entrenadas). Sin cifras ni datos del usuario. Ausente = cuerpo anterior.
    conocimiento: Annotated[list[Annotated[str, Field(min_length=1, max_length=420)]], Field(max_length=8)] | None = None


class ExplainInput(StrictModel):
    """Entrada de la explicación: **sin cifras**, solo identificadores de marcador."""

    tarea: Literal["explicar"]
    intencion: Intent
    periodo: Period | None = None
    marcadores: Annotated[list[MarkerId], Field(max_length=20)] = Field(default_factory=list)
    # Nombre visible de la cuenta tomado de un catálogo del servidor (metadato, nunca una cifra).
    cuenta_nombre: Annotated[str, Field(min_length=1, max_length=60, pattern=r"^[^\d{}]+$")] | None = None
    # P1 (familias): título de la consulta y significado de cada marcador, escritos por el backend.
    consulta: PlainLabel | None = None
    significados: Annotated[list[Meaning], Field(max_length=20)] = Field(default_factory=list)
    # ``AI_EXPLAIN_CONTEXT``: pregunta original ya prefiltrada (sin datos sensibles ni llaves), para que la
    # respuesta conteste lo que se preguntó. Las cifras siguen saliendo solo de los marcadores verificados.
    pregunta: Annotated[str, Field(min_length=1, max_length=300, pattern=r"^[^{}]+$")] | None = None


class LlmRequest(StrictModel):
    id_traza: TraceId
    instrucciones_version: Annotated[str, Field(pattern=r"^[a-z0-9_.-]{1,40}$")]
    entrada: Annotated[InterpretInput | ExplainInput, Field(discriminator="tarea")]
    esquema_salida: Annotated[str, Field(pattern=r"^[a-z0-9_.-]{1,40}$")]
    max_tokens_entrada: Annotated[int, Field(gt=0)]
    max_tokens_salida: Annotated[int, Field(gt=0)]
    timeout_ms: Annotated[int, Field(gt=0, le=60_000)]


# --------------------------------------------------------------------------- salidas


Ident = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,59}$")]
FREE_INTENTS = ("aggregate", "list", "ranking", "comparison", "timeseries", "detail")
FREE_OPERATORS = ("eq", "neq", "gt", "gte", "lt", "lte", "contains")


class FreeFilter(StrictModel):
    field: Ident
    operator: Literal["eq", "neq", "gt", "gte", "lt", "lte", "contains"]
    value: Annotated[str, Field(min_length=1, max_length=80)]

    @field_validator("value")
    @classmethod
    def _no_sensitive(cls, value: str) -> str:
        from ai_service.audit.masking import contains_sensitive

        if contains_sensitive(value) or "{" in value or "}" in value:
            raise ValueError("Valor de filtro no admitido.")
        return value


class FreeOrder(StrictModel):
    field: Ident
    direction: Literal["asc", "desc"]


class FreeQuery(StrictModel):
    """Ruta ampliada: lo que el Modelo 1 entendió de una pregunta sin familia entrenada, con la forma
    del contrato 1.0 (``intent``, ``metrics``, ``filters``…). El backend la revalida, elige las tablas
    con el RAG local y fija el período; nunca es SQL."""

    modulo: Ident
    tablas: Annotated[list[Ident], Field(max_length=6)] = Field(default_factory=list)
    intent: Literal["aggregate", "list", "ranking", "comparison", "timeseries", "detail"]
    subject: Ident
    metrics: Annotated[list[Ident], Field(max_length=6)] = Field(default_factory=list)
    dimensions: Annotated[list[Ident], Field(max_length=6)] = Field(default_factory=list)
    group_by: Annotated[list[Ident], Field(max_length=6)] = Field(default_factory=list)
    filters: Annotated[list[FreeFilter], Field(max_length=6)] = Field(default_factory=list)
    conditions: Annotated[list[Ident], Field(max_length=6)] = Field(default_factory=list)
    order_by: Annotated[list[FreeOrder], Field(max_length=4)] = Field(default_factory=list)
    limit: Annotated[int, Field(ge=1, le=50)] | None = None
    usa_periodo: bool = False
    concepto_tiempo: Ident | None = None
    busqueda: Annotated[str, Field(max_length=200)] = ""
    # Qué calcular, en inglés y sin ambigüedad (tabla principal, filtros con valores exactos, lo que NO
    # se filtra). Se entrega a XiYanSQL como evidencia: sus ejemplos de entrenamiento traían evidencia
    # en inglés y la ruta ampliada no tiene una solicitud entrenada que la sustituya.
    pregunta_en: Annotated[str, Field(max_length=300)] = ""

    @field_validator("pregunta_en", "busqueda")
    @classmethod
    def _plain_text(cls, value: str) -> str:
        from ai_service.audit.masking import contains_sensitive

        if contains_sensitive(value) or any(m in value for m in ("{", "}", "〖", "<|")):
            return ""  # nunca datos sensibles ni marcadores especiales hacia el Modelo 2
        return value


from ai_service.composite.plan import CompositeSpec  # noqa: E402  (solo modelos y constantes; sin ciclo)


class Entities(StrictModel):
    cuenta: AccountCode | None = None
    periodo: Period | None = None
    indicador: Annotated[str, Field(min_length=1, max_length=50)] | None = None
    consulta: FamilyId | None = None  # familia de consulta entrenada (lista cerrada; P1)
    concepto: FamilyId | None = None  # magnitud contable (ventas facturadas, cobros, compras…; lista cerrada)
    consulta_libre: FreeQuery | None = None  # ruta ampliada (sin familia entrenada)
    restringido: bool = False  # pide datos restringidos (usuarios, contraseñas, datos personales, sueldos…)
    historico: bool = False  # sin fechas en la pregunta y abarca todo el historial ("en total", rankings generales)
    # ``AI_COMPOSITE``: pasos y operaciones de una consulta compuesta (lista cerrada; el backend valida y ejecuta).
    compuesta: "CompositeSpec | None" = None


class InterpretOutput(StrictModel):
    tarea: Literal["interpretar"]
    intencion: Intent
    entidades: Entities = Field(default_factory=Entities)
    necesita_aclaracion: bool


class ExplainOutput(StrictModel):
    tarea: Literal["explicar"]
    texto: Annotated[str, Field(min_length=1, max_length=2000)]

    @field_validator("texto")
    @classmethod
    def _well_formed_markers(cls, value: str) -> str:
        for marker in MARKER_IN_TEXT.findall(value):
            if not MARKER_ID.match(marker):
                raise ValueError("Marcador con formato inválido en la explicación.")
        if value.count("{{") != value.count("}}"):
            raise ValueError("Marcadores desbalanceados en la explicación.")
        return value


class LlmResponse(StrictModel):
    id_traza: TraceId
    salida: Annotated[InterpretOutput | ExplainOutput, Field(discriminator="tarea")]
    tokens_entrada: Annotated[int, Field(ge=0)]
    tokens_salida: Annotated[int, Field(ge=0)]
    modelo: Annotated[str, Field(min_length=1, max_length=80)]
    version: Annotated[str, Field(min_length=1, max_length=80)]
    latencia_ms: Annotated[int, Field(ge=0)]
    costo_estimado: Money

    @field_validator("costo_estimado")
    @classmethod
    def _non_negative_cost(cls, value):  # type: ignore[no-untyped-def]
        if value < 0:
            raise ValueError("El coste estimado no puede ser negativo.")
        return value


class TaskMismatchError(ValueError):
    """La respuesta no corresponde a la tarea o a la traza solicitadas."""


def ensure_matches(request: LlmRequest, response: LlmResponse) -> None:
    """Verifica que la respuesta corresponda a la misma traza y tarea que la solicitud."""
    if request.id_traza != response.id_traza or request.entrada.tarea != response.salida.tarea:
        raise TaskMismatchError("La respuesta del Modelo 1 no corresponde a la solicitud.")


class LlmProvider(Protocol):
    """Interfaz desacoplada del proveedor del Modelo 1 (sin adaptadores reales en B2)."""

    def complete(self, request: LlmRequest) -> LlmResponse:  # pragma: no cover - interfaz
        ...
