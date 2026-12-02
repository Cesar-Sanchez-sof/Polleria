"""Resolución determinista de períodos (BR-10, FR-026).

Las fechas relativas se resuelven **en el backend** a partir de ``fecha_referencia_lima`` (la fecha
civil de ``America/Lima`` que envía el proxy), nunca con la fecha UTC del servidor ni por un
modelo. Se reconocen, en este orden: rangos ``del dd/mm/aaaa al dd/mm/aaaa`` y fechas sueltas,
"ayer", "hoy", "esta semana" / "la semana pasada", "últimos N días", "este mes" / "el mes pasado" /
"el último mes", "este año" / "el año pasado" y nombres de mes. Lo que no se reconoce devuelve
``None`` (el pipeline pide aclaración o aplica el período por defecto de la familia). No se asume
ninguna conversión de los límites UTC de los períodos contables (pendiente de verificación según
BR-10).
"""

from __future__ import annotations

import calendar
import re
from collections.abc import Iterable
from datetime import date, timedelta

from ai_service.http.schemas import Period

MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
MAX_LAST_DAYS = 366
_MONTH_RE = re.compile(r"\b(" + "|".join(MONTHS) + r")\b(?:\s+(?:de|del)\s+((?:19|20)\d{2}))?", re.IGNORECASE)
_THIS_MONTH_RE = re.compile(r"\beste\s+mes\b", re.IGNORECASE)
_LAST_MONTH_RE = re.compile(r"\b(?:el\s+)?(?:mes\s+(?:pasado|anterior)|[uú]ltimo\s+mes)\b", re.IGNORECASE)
_DATE = r"(\d{1,2})/(\d{1,2})/((?:19|20)\d{2})"
_RANGE_RE = re.compile(rf"\b(?:del?|desde)\s+(?:el\s+)?{_DATE}\s+(?:al|hasta(?:\s+el)?)\s+{_DATE}", re.IGNORECASE)
_SINGLE_DATE_RE = re.compile(rf"\b{_DATE}\b")
_YESTERDAY_RE = re.compile(r"\bayer\b", re.IGNORECASE)
_TODAY_RE = re.compile(r"\bhoy\b", re.IGNORECASE)
_THIS_WEEK_RE = re.compile(r"\besta\s+semana\b", re.IGNORECASE)
_LAST_WEEK_RE = re.compile(r"\b(?:la\s+)?semana\s+(?:pasada|anterior)\b|\b[uú]ltima\s+semana\b", re.IGNORECASE)
_LAST_DAYS_RE = re.compile(r"\b[uú]ltimos\s+(\d{1,3})\s+d[ií]as\b", re.IGNORECASE)
_THIS_YEAR_RE = re.compile(r"\beste\s+año\b|\ben\s+lo\s+que\s+va\s+del\s+año\b", re.IGNORECASE)
_LAST_YEAR_RE = re.compile(r"\b(?:el\s+)?año\s+(?:pasado|anterior)\b", re.IGNORECASE)
# ``AI_PERIOD_YEAR`` (mejora 2026-11; lo activa el ensamblado): sin la bandera, el comportamiento es el anterior.
YEAR_PERIODS = {"enabled": False}
# Año explícito sin mes ("ejercicio 2026", "el año 2026", "en 2026", "durante 2026"): año calendario completo.
_YEAR_RE = re.compile(
    r"\b(?:(?:el\s+)?(?:año|ejercicio|periodo|período)(?:\s+(?:fiscal|contable))?\s+(?:de\s+|del\s+)?|(?:en|durante|para|de|del)\s+(?:el\s+)?)"
    r"((?:19|20)\d{2})\b",
    re.IGNORECASE,
)


def month_period(year: int, month: int) -> Period:
    last_day = calendar.monthrange(year, month)[1]
    return Period(desde=date(year, month, 1), hasta=date(year, month, last_day))


def _date(day: str, month: str, year: str) -> date | None:
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def _month_from_match(match: re.Match[str], reference: date) -> Period:
    month = MONTHS[match.group(1).lower()]
    if match.group(2):
        year = int(match.group(2))
    else:
        # Un mes posterior al de referencia se entiende como el del año anterior.
        year = reference.year if month <= reference.month else reference.year - 1
    return month_period(year, month)


# ``AI_PERIOD_RANGES`` (consolidación de consultas compuestas; lo activa el ensamblado): intervalos continuos. Sin la
# bandera, "de agosto a noviembre" se resolvía como agosto (el primer mes nombrado).
RANGE_PERIODS = {"enabled": False}
_MONTHS_ALT = "|".join(MONTHS)
_YEAR_OPT = r"(?:\s+(?:de|del)\s+((?:19|20)\d{2}))?"
_MONTH_RANGE_RE = re.compile(
    rf"\b(?:de|desde|entre)\s+(?:el\s+mes\s+de\s+)?({_MONTHS_ALT}){_YEAR_OPT}\s+(?:a|al|hasta|y)\s+(?:el\s+mes\s+de\s+)?"
    rf"({_MONTHS_ALT}){_YEAR_OPT}",
    re.IGNORECASE,
)
_NUMBER_WORDS = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
                 "once": 11, "doce": 12}
_LAST_MONTHS_RE = re.compile(r"\b[uú]ltimos\s+(\d{1,2}|" + "|".join(_NUMBER_WORDS) + r")\s+meses\b", re.IGNORECASE)
_PREV_QUARTER_RE = re.compile(r"\b(?:el\s+)?trimestre\s+(?:anterior|pasado)\b|\b[uú]ltimo\s+trimestre\b", re.IGNORECASE)
_THIS_QUARTER_RE = re.compile(r"\beste\s+trimestre\b|\btrimestre\s+(?:actual|en\s+curso)\b", re.IGNORECASE)
_ORDINAL = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4}
_NTH_QUARTER_RE = re.compile(r"\b(primer|primero|segundo|tercer|tercero|cuarto)\s+trimestre" + _YEAR_OPT, re.IGNORECASE)
_NTH_SEMESTER_RE = re.compile(r"\b(primer|primero|segundo)\s+semestre" + _YEAR_OPT, re.IGNORECASE)
_YTD_RE = re.compile(
    r"\bdesde\s+(?:(?:el\s+)?(?:principios?|inicios?|comienzos?)\s+(?:de|del)\s+(?:este\s+)?año|el\s+inicio\s+del\s+año)\b"
    r"|\ben\s+lo\s+que\s+va\s+del\s+año\b|\bacumulado\s+del\s+año\b",
    re.IGNORECASE,
)


# "Compara … entre octubre y noviembre" o "¿cuánto aumentó de octubre a noviembre?" comparan dos meses; sin palabras
# de comparación ("entre enero y junio", "de agosto a noviembre") es un intervalo.
COMPARE_CUE_RE = re.compile(r"\bcompar|\bvaria(?:ci[oó]n|ron|ó)|\bdiferencia|\bcambi[oóa]|\bfrente\b|\brespecto\b|\bcreci|\baument|\bdisminu",
                            re.IGNORECASE)


def _between_compared(match: re.Match[str], text: str) -> bool:
    return bool(COMPARE_CUE_RE.search(text))


def _quarter(year: int, q: int) -> Period:
    return Period(desde=date(year, 3 * q - 2, 1), hasta=month_period(year, 3 * q).hasta)


def range_period(text: str, reference: date) -> Period | None:
    """Intervalo continuo ("de agosto a noviembre", "últimos seis meses", "trimestre anterior", "primer semestre",
    "desde principios de año"); ``None`` si no hay. Los meses completos no se recortan (como los meses sueltos)."""
    if (match := _MONTH_RANGE_RE.search(text)) and not _between_compared(match, text):
        m1, y1, m2, y2 = MONTHS[match.group(1).lower()], match.group(2), MONTHS[match.group(3).lower()], match.group(4)
        end_year = int(y2) if y2 else (int(y1) if y1 and m2 >= m1 else None)
        if end_year is None:
            end_year = reference.year if m2 <= reference.month else reference.year - 1
        start_year = int(y1) if y1 else (end_year if m1 <= m2 else end_year - 1)
        start, end = month_period(start_year, m1).desde, month_period(end_year, m2).hasta
        return Period(desde=start, hasta=end) if start <= end else None
    if match := _LAST_MONTHS_RE.search(text):
        raw = match.group(1).lower()
        n = int(raw) if raw.isdigit() else _NUMBER_WORDS[raw]
        if not 1 <= n <= 24:
            return None
        index = reference.year * 12 + reference.month - 1 - (n - 1)
        return Period(desde=date(index // 12, index % 12 + 1, 1), hasta=reference)
    q_now = (reference.month - 1) // 3 + 1
    if _PREV_QUARTER_RE.search(text):
        return _quarter(reference.year, q_now - 1) if q_now > 1 else _quarter(reference.year - 1, 4)
    if _THIS_QUARTER_RE.search(text):
        return Period(desde=_quarter(reference.year, q_now).desde, hasta=reference)
    if match := _NTH_QUARTER_RE.search(text):
        q = _ORDINAL[match.group(1).lower()]
        year = int(match.group(2)) if match.group(2) else (reference.year if q <= q_now else reference.year - 1)
        return _quarter(year, q)
    if match := _NTH_SEMESTER_RE.search(text):
        s = _ORDINAL[match.group(1).lower()]
        year = int(match.group(2)) if match.group(2) else (reference.year if 6 * s - 5 <= reference.month else reference.year - 1)
        return Period(desde=date(year, 6 * s - 5, 1), hasta=month_period(year, 6 * s).hasta)
    if _YTD_RE.search(text):
        return Period(desde=date(reference.year, 1, 1), hasta=reference)
    return None


def resolve_period(text: str, reference: date) -> Period | None:
    """Período mencionado en ``text`` respecto de la fecha civil de Lima ``reference``."""
    if match := _RANGE_RE.search(text):
        start, end = _date(*match.groups()[:3]), _date(*match.groups()[3:])
        if start and end and start <= end:
            return Period(desde=start, hasta=end)
        return None
    if RANGE_PERIODS["enabled"] and (interval := range_period(text, reference)) is not None:
        return interval
    if match := _SINGLE_DATE_RE.search(text):
        day = _date(*match.groups())
        return Period(desde=day, hasta=day) if day else None
    if _YESTERDAY_RE.search(text):
        day = reference - timedelta(days=1)
        return Period(desde=day, hasta=day)
    if _TODAY_RE.search(text):
        return Period(desde=reference, hasta=reference)
    if _THIS_WEEK_RE.search(text):
        return Period(desde=reference - timedelta(days=reference.weekday()), hasta=reference)
    if _LAST_WEEK_RE.search(text):
        monday = reference - timedelta(days=reference.weekday() + 7)
        return Period(desde=monday, hasta=monday + timedelta(days=6))
    if match := _LAST_DAYS_RE.search(text):
        days = int(match.group(1))
        if 1 <= days <= MAX_LAST_DAYS:
            return Period(desde=reference - timedelta(days=days - 1), hasta=reference)
        return None
    if _THIS_MONTH_RE.search(text):
        return month_period(reference.year, reference.month)
    if _LAST_MONTH_RE.search(text):
        year, month = (reference.year, reference.month - 1) if reference.month > 1 else (reference.year - 1, 12)
        return month_period(year, month)
    if _THIS_YEAR_RE.search(text):
        return Period(desde=date(reference.year, 1, 1), hasta=reference)
    if _LAST_YEAR_RE.search(text):
        return Period(desde=date(reference.year - 1, 1, 1), hasta=date(reference.year - 1, 12, 31))
    match = _MONTH_RE.search(text)
    if match:
        return _month_from_match(match, reference)
    if YEAR_PERIODS["enabled"] and (match := _YEAR_RE.search(text)):
        year = int(match.group(1))
        return Period(desde=date(year, 1, 1), hasta=date(year, 12, 31))
    return None


def resolve_months(text: str, reference: date, limit: int = 2) -> list[Period]:
    """Meses distintos mencionados en orden (para comparar períodos, p. ej. "agosto y septiembre")."""
    periods: list[Period] = []
    for match in _MONTH_RE.finditer(text):
        period = _month_from_match(match, reference)
        if period not in periods:
            periods.append(period)
        if len(periods) == limit:
            break
    return periods


def compared_months(text: str, reference: date, limit: int = 2) -> list[Period]:
    """Meses que se COMPARAN; con ``AI_PERIOD_RANGES`` un intervalo ("de agosto a noviembre") no es una comparación."""
    if RANGE_PERIODS["enabled"] and range_period(text, reference) is not None:
        return []
    return resolve_months(text, reference, limit)


MONTH_NAMES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def period_text(period: Period) -> str:
    """"septiembre de 2026" (mes completo), "el 14/09/2026" (un día) o "del 01/09/2026 al 15/09/2026"."""
    desde, hasta = period.desde, period.hasta
    if desde == hasta:
        return f"el {desde:%d/%m/%Y}"
    if desde.day == 1 and hasta == month_period(desde.year, desde.month).hasta:
        return f"{MONTH_NAMES[desde.month - 1]} de {desde.year}"
    return f"del {desde:%d/%m/%Y} al {hasta:%d/%m/%Y}"


def month_to_date(reference: date) -> Period:
    """Período por defecto de las familias sin período explícito: del 1 del mes a la fecha de referencia."""
    return Period(desde=reference.replace(day=1), hasta=reference)


HISTORY_START = date(2000, 1, 1)


def full_history(reference: date) -> Period:
    """Período por defecto cuando la pregunta abarca todo el historial ("en total", rankings generales)."""
    return Period(desde=HISTORY_START, hasta=reference)


def default_period_text(period: Period) -> str:
    return "todo el historial registrado" if period.desde == HISTORY_START else period_text(period)


def resolve_period_from(texts: Iterable[str], reference: date) -> Period | None:
    """Primer período reconocible en ``texts`` (en el orden dado)."""
    for text in texts:
        period = resolve_period(text, reference)
        if period is not None:
            return period
    return None
