"""Operaciones de las consultas compuestas con ``Decimal`` (lista cerrada; el LLM nunca calcula).

Reglas:
- Importes en PEN redondeados a 2 decimales con ``ROUND_HALF_UP`` (``finance.money.round2``).
- Sumas, diferencias y promedios exigen la **misma unidad** (no se suman soles con unidades).
- Porcentajes, variaciones y márgenes exigen la misma unidad en numerador y denominador y dan ``%``.
- La razón entre magnitudes de la misma unidad es un número sin unidad (``N``, 2 decimales); un importe entre una
  cantidad (PEN / N: "importe medio por comprobante") es un importe en PEN. Otras combinaciones no se calculan.
- División por cero o un operando ausente → ``None`` con el motivo ("no calculable"), nunca un valor inventado.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from ai_service.finance.money import round2

OPERATIONS = ("suma", "diferencia", "promedio", "razon", "porcentaje", "variacion", "margen")
# Aridad: (mínimo, máximo) de entradas.
ARITY = {"suma": (2, 4), "diferencia": (2, 2), "promedio": (2, 4), "razon": (2, 2), "porcentaje": (2, 2),
         "variacion": (2, 2), "margen": (2, 2)}
FORMULAS = {
    "suma": "a + b (+ …)",
    "diferencia": "a − b",
    "promedio": "(a + b + …) / n",
    "razon": "a / b",
    "porcentaje": "a / b × 100",
    "variacion": "(b − a) / |a| × 100",
    "margen": "(a − b) / a × 100",
}


@dataclass(frozen=True)
class Value:
    valor: Decimal | None
    unidad: str  # PEN, N o %
    motivo: str | None = None  # por qué no hay valor


def _same_unit(values: list[Value]) -> str | None:
    units = {v.unidad for v in values}
    return units.pop() if len(units) == 1 else None


def apply(operation: str, values: list[Value]) -> Value:
    if operation not in OPERATIONS:
        raise ValueError("Operación fuera de la lista cerrada.")
    low, high = ARITY[operation]
    if not low <= len(values) <= high:
        raise ValueError("Número de entradas no válido.")
    missing = next((v for v in values if v.valor is None), None)
    if missing is not None:
        return Value(None, values[0].unidad, missing.motivo or "falta un dato")
    nums = [v.valor for v in values]  # type: ignore[misc]
    if operation == "razon" and [v.unidad for v in values] == ["PEN", "N"]:
        return Value(None, "PEN", "división entre cero") if nums[1] == 0 else Value(round2(nums[0] / nums[1]), "PEN")
    unit = _same_unit(values)
    if unit is None:
        return Value(None, values[0].unidad, "unidades incompatibles")
    if operation == "suma":
        return Value(round2(sum(nums, Decimal("0"))), unit)
    if operation == "diferencia":
        return Value(round2(nums[0] - nums[1]), unit)
    if operation == "promedio":
        return Value(round2(sum(nums, Decimal("0")) / len(nums)), unit)
    a, b = nums
    if operation == "razon":
        return Value(None, "N", "división entre cero") if b == 0 else Value(round2(a / b), "N")
    if operation == "porcentaje":
        return Value(None, "%", "división entre cero") if b == 0 else Value(round2(a / b * 100), "%")
    if operation == "variacion":
        return Value(None, "%", "el valor base es cero") if a == 0 else Value(round2((b - a) / abs(a) * 100), "%")
    # margen
    return Value(None, "%", "división entre cero") if a == 0 else Value(round2((a - b) / a * 100), "%")
