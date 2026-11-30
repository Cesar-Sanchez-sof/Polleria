"""Períodos de una comparación, resueltos en el backend desde la fecha civil de Lima (nunca por el LLM).

Admite: dos o más meses ("octubre y noviembre"), un mes y el anterior ("noviembre frente al mes anterior"), este
mes / esta semana / este año frente al anterior, dos o más años explícitos ("2025 frente a 2026") y dos o más rangos
de fechas. Los períodos se devuelven en orden cronológico (el primero es la base de la variación). Un período que
termina después de la fecha de referencia está **en curso**: se recorta a esa fecha y se informa.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

from ai_service.http.schemas import Period
from ai_service.orchestrator.periods import (
    _MONTH_RE,
    _RANGE_RE,
    _date,
    _month_from_match,
    month_period,
    period_text,
)

MAX_PERIODS = 4
_PREVIOUS_RE = r"(?:anterior|pasad[oa]|previ[oa])"
_PREV_MONTH_RE = re.compile(rf"\bmes\s+{_PREVIOUS_RE}\b|\b[uú]ltimo\s+mes\b", re.IGNORECASE)
_THIS_MONTH_RE = re.compile(r"\b(?:este|el\s+presente)\s+mes\b|\bmes\s+actual\b|\bmes\s+en\s+curso\b", re.IGNORECASE)
_PREV_WEEK_RE = re.compile(rf"\bsemana\s+{_PREVIOUS_RE}\b|\b[uú]ltima\s+semana\b", re.IGNORECASE)
_THIS_WEEK_RE = re.compile(r"\besta\s+semana\b|\bsemana\s+actual\b|\bsemana\s+en\s+curso\b", re.IGNORECASE)
_PREV_YEAR_RE = re.compile(rf"\baño\s+{_PREVIOUS_RE}\b", re.IGNORECASE)
_THIS_YEAR_RE = re.compile(r"\beste\s+año\b|\baño\s+actual\b|\baño\s+en\s+curso\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")


@dataclass(frozen=True)
class ComparisonPeriods:
    periods: tuple[Period, ...]
    in_progress: tuple[bool, ...]  # el período termina después de la referencia (recortado a esa fecha)

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(period_text(p) + (" (en curso)" if partial else "") for p, partial in zip(self.periods, self.in_progress))

    @property
    def mixed_completeness(self) -> bool:
        """Se compara un período incompleto con uno completo: la variación no es homogénea."""
        return any(self.in_progress) and not all(self.in_progress)


def _previous_month(period: Period) -> Period:
    year, month = (period.desde.year, period.desde.month - 1) if period.desde.month > 1 else (period.desde.year - 1, 12)
    return month_period(year, month)


def _week(reference: date, weeks_back: int) -> Period:
    monday = reference - timedelta(days=reference.weekday() + 7 * weeks_back)
    return Period(desde=monday, hasta=monday + timedelta(days=6))


def _year(year: int) -> Period:
    return Period(desde=date(year, 1, 1), hasta=date(year, 12, 31))


def _candidates(text: str, reference: date) -> list[Period]:
    ranges = []
    for match in _RANGE_RE.finditer(text):
        start, end = _date(*match.groups()[:3]), _date(*match.groups()[3:])
        if start and end and start <= end:
            ranges.append(Period(desde=start, hasta=end))
    if len(ranges) >= 2:
        return ranges
    months: list[Period] = []
    for match in _MONTH_RE.finditer(text):
        period = _month_from_match(match, reference)
        if period not in months:
            months.append(period)
    this_month = month_period(reference.year, reference.month)
    if len(months) >= 2:
        return months
    if len(months) == 1 and _PREV_MONTH_RE.search(text):
        return [_previous_month(months[0]), months[0]]
    if _THIS_MONTH_RE.search(text) and _PREV_MONTH_RE.search(text):
        return [_previous_month(this_month), this_month]
    if _THIS_WEEK_RE.search(text) and _PREV_WEEK_RE.search(text):
        return [_week(reference, 1), _week(reference, 0)]
    years = sorted({int(y) for y in _YEAR_RE.findall(text)})
    if not months:
        if len(years) >= 2:
            return [_year(y) for y in years]
        if len(years) == 1 and _PREV_YEAR_RE.search(text):
            return [_year(years[0] - 1), _year(years[0])]
        if _THIS_YEAR_RE.search(text) and _PREV_YEAR_RE.search(text):
            return [_year(reference.year - 1), _year(reference.year)]
    return []


# --------------------------------------------------------------------------- v2 (``AI_COMPOSITE=2``)

MAX_PERIODS_V2 = 12  # evolución mensual de hasta un año
EVOLUTION_RE = re.compile(r"\bmes\s+a\s+mes\b|\bpor\s+mes(?:es)?\b|\bmensual(?:es|mente)?\b|\bcada\s+mes\b|\bevoluci[oó]n\b"
                          r"|\bevolucion(?:a|aron|ó)\b", re.IGNORECASE)
COMPARISON_CUE_RE = re.compile(
    r"\bcompar|\bfrente\s+a(?:l)?\b|\bvs\.?\b|\bversus\b|\bdiferencia|\bvaria(?:ci[oó]n|ron|ó)|\bcambi[oóa]|\baument|\bdisminu"
    r"|\bcreci|\bcreci[oó]|\bcrecieron|\bevoluci|\bcu[aá]nto\s+m[aá]s\b|\bcu[aá]nto\s+menos\b|\bmes\s+a\s+mes\b|\brespecto\b",
    re.IGNORECASE)


def _expressions(text: str, reference: date) -> list[tuple[int, int, Period, str]]:
    """Expresiones de período de ``text`` (inicio, fin, período, tipo), sin solaparse (gana la más larga)."""
    from ai_service.orchestrator import periods as base_periods

    found: list[tuple[int, int, Period, str]] = []

    def add(match: re.Match[str] | None, period: Period | None, kind: str) -> None:
        if match is not None and period is not None:
            found.append((match.start(), match.end(), period, kind))

    for m in _RANGE_RE.finditer(text):
        start, end = _date(*m.groups()[:3]), _date(*m.groups()[3:])
        if start and end and start <= end:
            add(m, Period(desde=start, hasta=end), "rango")
    for regex in (base_periods._MONTH_RANGE_RE, base_periods._LAST_MONTHS_RE, base_periods._PREV_QUARTER_RE,
                  base_periods._THIS_QUARTER_RE, base_periods._NTH_QUARTER_RE, base_periods._NTH_SEMESTER_RE, base_periods._YTD_RE):
        for m in regex.finditer(text):
            if regex is base_periods._MONTH_RANGE_RE and base_periods._between_compared(m, text):
                continue  # "compara … entre octubre y noviembre": son dos meses comparados, no un intervalo
            add(m, base_periods.range_period(m.group(0), reference), "rango")
    for m in _MONTH_RE.finditer(text):
        add(m, _month_from_match(m, reference), "mes")
    this_month = month_period(reference.year, reference.month)
    for m in _THIS_MONTH_RE.finditer(text):
        add(m, this_month, "mes")
    for m in _PREV_MONTH_RE.finditer(text):
        add(m, _previous_month(this_month), "mes")
    for m in _THIS_WEEK_RE.finditer(text):
        add(m, _week(reference, 0), "semana")
    for m in _PREV_WEEK_RE.finditer(text):
        add(m, _week(reference, 1), "semana")
    for m in _THIS_YEAR_RE.finditer(text):
        add(m, _year(reference.year), "año")
    for m in _PREV_YEAR_RE.finditer(text):
        add(m, _year(reference.year - 1), "año")
    for m in _YEAR_RE.finditer(text):
        add(m, _year(int(m.group(1))), "año")
    found.sort(key=lambda f: (f[0], -(f[1] - f[0])))
    kept: list[tuple[int, int, Period, str]] = []
    for item in found:
        if kept and item[0] < kept[-1][1]:  # se solapa con una expresión anterior más larga (p. ej. el año de "octubre de 2026")
            continue
        kept.append(item)
    return kept


def _months_of(period: Period) -> list[Period]:
    out, year, month = [], period.desde.year, period.desde.month
    while (year, month) <= (period.hasta.year, period.hasta.month):
        out.append(month_period(year, month))
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)
    return out


def _finish(found: list[Period], reference: date, limit: int) -> ComparisonPeriods | None:
    unique: list[Period] = []
    for p in found:
        if all((p.desde, p.hasta) != (q.desde, q.hasta) for q in unique):
            unique.append(p)
    unique.sort(key=lambda p: (p.desde, p.hasta))
    if len(unique) < 2 or len(unique) > limit or any(p.desde > reference for p in unique):
        return None
    clipped, partial = [], []
    for p in unique:
        partial.append(p.hasta > reference)
        clipped.append(Period(desde=p.desde, hasta=min(p.hasta, reference)))
    return ComparisonPeriods(periods=tuple(clipped), in_progress=tuple(partial))


def comparison_periods_v2(text: str, reference: date) -> ComparisonPeriods | None:
    """Comparación (dos o más períodos distintos) o evolución mensual de un intervalo ("mes a mes de agosto a
    noviembre"). Un intervalo continuo sin "mes a mes" es UN período: no es comparación (``None``).

    Los años sueltos solo cuentan si no hay meses (en "octubre de 2026" el año es parte del mes)."""
    exprs = _expressions(text, reference)
    if any(kind == "mes" for *_rest, kind in exprs):
        exprs = [e for e in exprs if e[3] != "año" or not _YEAR_RE.fullmatch(text[e[0]:e[1]].strip())]
    periods = [p for _s, _e, p, _k in exprs]
    if len(exprs) == 1 and exprs[0][3] == "rango":
        return _finish(_months_of(periods[0]), reference, MAX_PERIODS_V2) if EVOLUTION_RE.search(text) else None
    if len(periods) >= 2:
        return _finish(periods, reference, MAX_PERIODS_V2)
    return comparison_periods(text, reference)  # un mes y "el mes anterior", etc. (reglas de v1)


def is_continuous_range(text: str, reference: date) -> bool:
    exprs = _expressions(text, reference)
    return len(exprs) == 1 and exprs[0][3] == "rango"


def comparison_periods(text: str, reference: date) -> ComparisonPeriods | None:
    """Dos a ``MAX_PERIODS`` períodos distintos en orden cronológico, o ``None`` si la pregunta no los fija
    (período ambiguo: el pipeline pide aclaración en lugar de suponerlo)."""
    unique: list[Period] = []
    for p in _candidates(text, reference):
        if all((p.desde, p.hasta) != (q.desde, q.hasta) for q in unique):
            unique.append(p)
    found = sorted(unique, key=lambda p: (p.desde, p.hasta))
    if len(found) < 2:
        return None
    found = found[:MAX_PERIODS]
    if any(p.desde > reference for p in found):
        return None  # un período que aún no empieza no se compara (probable error de año)
    clipped, partial = [], []
    for p in found:
        if p.hasta > reference:
            clipped.append(Period(desde=p.desde, hasta=reference))
            partial.append(True)
        else:
            clipped.append(p)
            partial.append(False)
    return ComparisonPeriods(periods=tuple(clipped), in_progress=tuple(partial))
