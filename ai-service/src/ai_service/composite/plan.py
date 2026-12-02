"""Plan tipado de una consulta compuesta: pasos (preguntas simples) y operaciones de una lista cerrada.

El intérprete lo describe en la MISMA llamada de interpretación (campo ``compuesta``); el backend lo valida como
grafo acíclico: cada operación solo usa pasos u operaciones anteriores, con la aridad de su tipo. No hay código,
expresiones ni SQL: solo identificadores y nombres de operación.

- ``comparacion_periodos``: UN paso (la pregunta para un período); el backend resuelve los períodos comparados
  desde la pregunta original y calcula valores, diferencias y variaciones.
- ``combinacion``: 2-4 pasos con indicadores distintos y 0-4 operaciones entre ellos (diferencia, porcentaje…).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator

from ai_service.composite.compute import ARITY, OPERATIONS
from ai_service.http.schemas import StrictModel

STEP_IDS = ("p1", "p2", "p3", "p4")
OP_IDS = ("o1", "o2", "o3", "o4")
MAX_QUESTION_CHARS = 200


class CompositeStep(StrictModel):
    id: Literal["p1", "p2", "p3", "p4"]
    pregunta: Annotated[str, Field(min_length=3, max_length=MAX_QUESTION_CHARS)]

    @field_validator("pregunta")
    @classmethod
    def _plain(cls, value: str) -> str:
        from ai_service.audit.masking import contains_sensitive

        if contains_sensitive(value) or any(m in value for m in ("{", "}", "〖", "<|", ";")):
            raise ValueError("Pregunta de paso no permitida.")
        return " ".join(value.split())


class CompositeOp(StrictModel):
    id: Literal["o1", "o2", "o3", "o4"]
    tipo: Literal["suma", "diferencia", "promedio", "razon", "porcentaje", "variacion", "margen"]
    entradas: Annotated[list[Literal["p1", "p2", "p3", "p4", "o1", "o2", "o3", "o4"]], Field(min_length=1, max_length=4)]
    etiqueta: Annotated[str, Field(max_length=80)] = ""


class CompositeSpec(StrictModel):
    tipo: Literal["comparacion_periodos", "combinacion"]
    pasos: Annotated[list[CompositeStep], Field(min_length=1, max_length=4)]
    operaciones: Annotated[list[CompositeOp], Field(max_length=4)] = Field(default_factory=list)


@dataclass(frozen=True)
class PlanError(Exception):
    code: str


def validate(spec: CompositeSpec) -> CompositeSpec:
    """Comprueba el grafo: ids únicos, referencias solo hacia atrás (acíclico), aridad y forma por tipo."""
    step_ids = [s.id for s in spec.pasos]
    if len(set(step_ids)) != len(step_ids):
        raise PlanError("COMPOSITE_DUPLICATE_ID")
    if spec.tipo == "comparacion_periodos":
        if len(spec.pasos) != 1:
            raise PlanError("COMPOSITE_PERIOD_SHAPE")
        return spec.model_copy(update={"operaciones": []})  # las operaciones de la comparación las fija el backend
    if len(spec.pasos) < 2:
        raise PlanError("COMPOSITE_TOO_FEW_STEPS")
    known = set(step_ids)
    for op in spec.operaciones:
        if op.id in known:
            raise PlanError("COMPOSITE_DUPLICATE_ID")
        if any(ref not in known for ref in op.entradas):
            raise PlanError("COMPOSITE_BAD_REFERENCE")  # referencia a un paso inexistente o a una operación posterior
        low, high = ARITY[op.tipo]
        if not low <= len(op.entradas) <= high:
            raise PlanError("COMPOSITE_BAD_ARITY")
        known.add(op.id)
    return spec


def schema() -> dict[str, Any]:
    """Esquema estricto (OpenAI ``json_schema``) del campo ``compuesta``: objeto o null."""
    step = {"type": "object", "additionalProperties": False,
            "properties": {"id": {"type": "string", "enum": list(STEP_IDS)}, "pregunta": {"type": "string"}},
            "required": ["id", "pregunta"]}
    op = {"type": "object", "additionalProperties": False,
          "properties": {"id": {"type": "string", "enum": list(OP_IDS)},
                         "tipo": {"type": "string", "enum": list(OPERATIONS)},
                         "entradas": {"type": "array", "items": {"type": "string", "enum": [*STEP_IDS, *OP_IDS]}},
                         "etiqueta": {"type": "string"}},
          "required": ["id", "tipo", "entradas", "etiqueta"]}
    spec = {"type": "object", "additionalProperties": False,
            "properties": {"tipo": {"type": "string", "enum": ["comparacion_periodos", "combinacion"]},
                           "pasos": {"type": "array", "items": step},
                           "operaciones": {"type": "array", "items": op}},
            "required": ["tipo", "pasos", "operaciones"]}
    return {"anyOf": [spec, {"type": "null"}]}


INSTRUCTIONS = """
Consultas compuestas (campo "compuesta"; null si la pregunta se responde con UNA consulta):
- Úsalo solo si la respuesta necesita combinar dos o más cifras que salen de consultas distintas o de períodos distintos.
- Un porcentaje, proporción, razón, promedio por unidad o margen entre dos medidas distintas (lo pagado frente a lo comprado, una parte frente a su total, lo facturado entre la cantidad de comprobantes) es una "combinacion" con un paso por medida.
- Si pide comparar, crecimiento, aumento, disminución o variación y NO dice los períodos, usa igualmente "comparacion_periodos" con un paso sin período: el sistema pedirá los períodos.
- "comparacion_periodos": la MISMA medida en dos o más períodos ("¿cuánto más se cobró en noviembre que en octubre?", "compara las compras de 2025 y 2026", "este mes frente al anterior"). Escribe UN solo paso p1: la pregunta para el primer período mencionado, completa y con una sola cifra (por ejemplo "¿Cuánto se cobró en octubre de 2026?"). No escribas operaciones: el sistema calcula la diferencia y la variación.
- "combinacion": medidas distintas (2 a 4 pasos). Cada paso es una pregunta completa en español, con su período y filtros, que pide UNA sola cifra total sin desglose (por ejemplo p1 "¿Cuánto se compró con comprobante en 2026?", p2 "¿Cuánto se compró sin comprobante en 2026?"). Las operaciones usan solo pasos u operaciones anteriores: suma, diferencia (a − b), promedio, razon (a / b), porcentaje (a / b × 100, participación de a en b), variacion ((b − a) / |a| × 100) y margen ((a − b) / a × 100). Sin operación si solo se piden las cifras.
- No mezcles conceptos distintos como si fueran el mismo: facturación (comprobantes), cobros, ingresos contables, compras, costos y movimientos de inventario son medidas diferentes.
- Aunque uses "compuesta", completa también los demás campos como para la pregunta original.
"""

# ``AI_COMPOSITE=2``: reglas añadidas tras la evaluación de v1 (el texto de v1 no cambia: su huella de caché se conserva).
INSTRUCTIONS_V2 = """- Indicadores contables con definición propia (margen bruto o neto, utilidad bruta, operativa o neta, ingresos operativos, costo de ventas, estado de resultados): si la pregunta pide solo uno de ellos (también comparado entre dos meses), deja "compuesta" en null: el sistema lo calcula con el Estado de Resultados. Si los combina con otra medida, escribe sus pasos con el nombre contable exacto («¿Cuáles fueron los ingresos operativos de noviembre de 2026?»): ingresos operativos no son lo facturado (comprobantes) ni lo cobrado (pagos de clientes).
- Cada paso conserva literalmente los filtros pedidos (medio de pago, proveedor, producto, categoría, estado, tipo de comprobante, cuenta contable), por ejemplo «¿Cuánto se cobró en Efectivo en noviembre de 2026?».
- Para comparar por categoría o entidad entre períodos (por medio de pago, por proveedor, por estado, por mesa…) usa "comparacion_periodos" con un paso que pida ese desglose («¿Cuánto se cobró por cada medio de pago en octubre de 2026?»).
- Un intervalo continuo («de agosto a noviembre», «entre enero y junio», «los últimos seis meses», «el trimestre anterior», «desde principios de año») es UN período: no es una comparación salvo que pida el detalle mes a mes o compararlo con otro período.
"""


def instructions(level: int = 1) -> str:
    return INSTRUCTIONS + (INSTRUCTIONS_V2 if level >= 2 else "")
