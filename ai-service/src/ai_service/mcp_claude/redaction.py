"""Redacción de resultados (sin dependencias de MCP): patrones existentes de ``audit.masking`` (conexión, secretos,
correo, RUC) + DNI rotulado. Se excluyen el DNI de 8 dígitos sueltos (taparía números de comprobante) y los importes
(son el dato pedido)."""

from __future__ import annotations

import re

from ai_service.audit.masking import _SENSITIVE_PATTERNS

_RESULT_PATTERNS = tuple((r, p) for r, p in _SENSITIVE_PATTERNS if r not in ("[DNI]", "[IMPORTE]")) + (
    ("[DNI]", re.compile(r"\bDNI\W{0,3}\d{8}\b", re.I)),
)


def redact_text(text: str) -> str:
    for replacement, pattern in _RESULT_PATTERNS:
        text = pattern.sub(replacement, text)
    return text
