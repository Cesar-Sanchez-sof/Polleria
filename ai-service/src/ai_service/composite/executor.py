"""Ejecución de una consulta compuesta (``AI_COMPOSITE``) con los componentes existentes del pipeline.

1. **Plan** (``composite.plan``): lo describe el intérprete en la misma llamada; aquí se valida (grafo acíclico).
2. **Pasos**: cada pregunta simple recorre el pipeline completo (prefiltro → intérprete → métrica, familia, libre o
   saldo → SQL Validator → Executor de solo lectura → cálculo), sin explicación. Nada se salta.
3. **Comparación entre períodos**: los períodos los resuelve el backend (``composite.periods``). El paso se ejecuta
   una vez y su SQL validado se reescribe con las fechas de cada período (mismos filtros y definiciones); si devuelve
   una fila, todos los períodos se leen en UNA sentencia (misma instantánea). Las rutas sin SQL reescribible
   (métricas contables, saldo) ejecutan el paso por período con la frase de período sustituida.
4. **Operaciones** (``composite.compute``): ``Decimal``, unidades, división por cero y datos ausentes.
5. **Verificación y respuesta**: cifras solo de resultados verificados; si falta un paso se responde lo que sí se
   obtuvo y se dice qué falta; fórmula y limitaciones en la respuesta.

Límites: 4 pasos, 4 períodos, 4 operaciones y ``BUDGET_MS`` de tiempo total; los reintentos son los de cada ruta.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from ai_service.composite import compute, plan as plan_mod, rewrite
from ai_service.composite.periods import ComparisonPeriods, comparison_periods
from ai_service.composite.compute import Value
from ai_service.http.schemas import Detail, Figure, FigureLabel, Period
from ai_service.orchestrator.model_calls import ModelUnavailable
from ai_service.orchestrator.periods import _MONTH_RE, _RANGE_RE, _YEAR_RE, month_period, period_text
from ai_service.orchestrator.ports import ClassifiedError, FinanceResult

if TYPE_CHECKING:  # pragma: no cover
    from ai_service.orchestrator.pipeline import Orchestrator, _Run

BUDGET_MS = 90_000
_ORDINALS = ("primer", "segundo", "tercer", "cuarto")
_TOTAL_PREFIXES = ("Total del período", "Total ·")
_PREPOSITION_RE = re.compile(r"(?:\b(?:en|durante|de|del)\s+)$", re.IGNORECASE)


@dataclass
class StepOutcome:
    id: str
    pregunta: str
    estado: str
    value: Value
    label: str = ""
    meaning: str = ""
    ruta: str | None = None
    periodo: Period | None = None
    sql: str | None = None
    notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- utilidades puras

def step_value(result: FinanceResult | None, estado: str, motivo: str | None = None) -> tuple[Value, str, str]:
    """Cifra única de un paso: el total del período si existe; si no, la primera cifra principal."""
    if result is None or result.no_data:
        reason = "sin registros en el período" if estado == "sin_datos" or (result and result.no_data) else (motivo or estado)
        return Value(None, "PEN", reason), "", ""
    figures = {f.marcador: f for f in result.figures}
    chosen = next((f for f in result.figures if result.labels.get(f.marcador, "").startswith(_TOTAL_PREFIXES)), None)
    if chosen is None:
        primary = [figures[m] for m in result.primary if m in figures]
        named = [f for f in primary if result.labels.get(f.marcador) != "Registros devueltos"]
        chosen = (named or primary or [None])[0]
    if chosen is None:
        return Value(None, "PEN", "el resultado no tiene una cifra principal"), "", ""
    label = result.labels.get(chosen.marcador, "")
    meaning = result.meanings.get(chosen.marcador, label.lower())
    return Value(chosen.valor, chosen.unidad), label, meaning


_DIGITS_RE = re.compile(r"\d+")


def subject(question: str) -> str:
    """Lo que mide un paso, en español y sin período ni dígitos (va al Modelo 1 como significado)."""
    text = question
    for regex in (_RANGE_RE, _MONTH_RE, _YEAR_RE):
        text = regex.sub("", text)
    text = _DIGITS_RE.sub("", text)
    text = re.sub(r"\b(?:en|durante|de|del)\s*(?=[?.,]|$)", "", text.strip(" ¿?.")).strip(" ,")
    text = re.sub(r"\s+(?:en|durante)(?:\s+el\s+mes)?(?:\s+de)?$", "", text)
    return " ".join(text.split())[:100] or "valor consultado"


def swap_period(question: str, target: Period) -> str:
    """La pregunta del paso con la frase de período sustituida por ``target`` (rutas sin SQL reescribible)."""
    full_month = target.desde.day == 1 and target.hasta == month_period(target.desde.year, target.desde.month).hasta
    phrase = period_text(target) if full_month else f"del {target.desde:%d/%m/%Y} al {target.hasta:%d/%m/%Y}"
    for regex in (_RANGE_RE, _MONTH_RE, _YEAR_RE):
        match = regex.search(question)
        if match:
            head = question[: match.start()]
            if not full_month:
                head = _PREPOSITION_RE.sub("", head)
            return f"{head}{' ' if head and not head.endswith(' ') else ''}{phrase}{question[match.end():]}".strip()
    return f"{question.rstrip(' ?¿.')} {phrase}?"


# --------------------------------------------------------------------------- ejecución

class CompositeRunner:
    def __init__(self, orchestrator: "Orchestrator", request, interpretation, run: "_Run", trace, authorization) -> None:
        self.o, self.request, self.interpretation = orchestrator, request, interpretation
        self.run, self.trace, self.authorization = run, trace, authorization
        self.started = time.perf_counter()
        self.notes: list[str] = []
        self.sqls: list[str] = []
        self.calls = 0

    # ------------------------------------------------------------------ pasos
    def _elapsed_ms(self) -> int:
        return int((time.perf_counter() - self.started) * 1000)

    def _sub(self, step_id: str, question: str) -> StepOutcome:
        from ai_service.orchestrator.pipeline import _Run

        if self._elapsed_ms() > BUDGET_MS:
            return StepOutcome(step_id, question, "omitido", Value(None, "PEN", "se agotó el tiempo de la consulta compuesta"))
        # Cada paso es una subpetición con su propio id de traza: el BudgetGuard le aplica sus límites por petición
        # (una interpretación, ninguna explicación) y el ejecutor acota el total (4 pasos o 4 períodos).
        self.calls += 1
        trace_id = f"{self.request.id_traza[:58]}-s{self.calls}"
        sub_request = self.request.model_copy(update={"mensaje": question, "historial": [], "id_traza": trace_id})
        sub = _Run(sub=True)
        try:
            self.o._run(sub_request, sub, self.authorization)
        except (ModelUnavailable, ClassifiedError) as exc:  # fallo transitorio de un paso: respuesta parcial
            code = getattr(exc, "code", "PASO_NO_DISPONIBLE")
            return StepOutcome(step_id, question, "error", Value(None, "PEN", f"el paso no se pudo ejecutar ({code})"))
        sub.ruta = self.trace.ruta  # la traza es compartida: la ruta del paso se lee al terminar el paso
        value, label, meaning = step_value(sub.result, sub.estado, sub.texto if sub.estado != "respondida" else None)
        if sub.estado not in ("respondida", "sin_datos") and value.valor is None:
            value = Value(None, "PEN", _short(sub.texto))
        out = StepOutcome(step_id, question, sub.estado, value, label, meaning, sub.ruta, sub.periodo, sub.normalized_sql)
        out._run = sub  # type: ignore[attr-defined]
        if sub.normalized_sql:
            self.sqls.append(sub.normalized_sql)
        return out

    def _rows(self, sql: str) -> list | None:
        """SQL Validator → permisos → Executor sobre un estado auxiliar (un fallo no cierra la respuesta)."""
        from ai_service.orchestrator.pipeline import _Run

        scratch = _Run()
        rows = self.o._validated_rows(sql, self.authorization, scratch, self.trace)
        if rows is not None:
            self.sqls.append(scratch.normalized_sql or sql)
        return rows

    # ------------------------------------------------------------------ comparación entre períodos
    def periods(self, spec: plan_mod.CompositeSpec) -> list[tuple[str, Value, str]] | None:
        reference = self.request.fecha_referencia_lima
        cp = comparison_periods(self.request.mensaje, reference)
        if cp is None:
            return None
        self.cp = cp
        if cp.mixed_completeness:
            self.notes.append("Se compara un período en curso (con datos hasta la fecha de hoy) con uno completo: la "
                              "variación no es homogénea.")
        step = spec.pasos[0]
        first = self._sub(step.id, swap_period(step.pregunta, cp.periods[0]))
        self.first = first
        values: list[Value] = []
        sub = getattr(first, "_run", None)
        if sub is not None and sub.plan is not None and sub.normalized_sql and sub.periodo is not None:
            values = self._rewritten(sub, cp) or []
        if not values:  # métrica contable, saldo o SQL sin fechas reconocibles: un paso por período
            values = [first.value] + [self._sub(step.id, swap_period(step.pregunta, p)).value for p in cp.periods[1:]]
        self.label = subject(step.pregunta).capitalize()[:60] or first.label or "Valor"
        self.meaning = subject(step.pregunta)
        return [(label, value, "periodo") for label, value in zip(cp.labels, values)]

    def _rewritten(self, sub: "_Run", cp: ComparisonPeriods) -> list[Value] | None:
        sqls = [rewrite.with_period(sub.normalized_sql, sub.periodo, p) for p in cp.periods]
        if not all(sqls):
            return None
        columns = rewrite.single_row_columns(sub.normalized_sql)
        if columns:
            rows = self._rows(rewrite.cross_join(sqls, columns))  # type: ignore[arg-type]
            if not rows:
                return None
            per_period = rewrite.split_row(rows[0], len(sqls), columns)
            self.notes.append("Todos los períodos se leyeron en una sola consulta (misma instantánea de datos).")
        else:
            per_period = []
            for sql in sqls:
                rows = self._rows(sql)  # type: ignore[arg-type]
                if rows is None:
                    return None
                per_period.append(rows)
            self.notes.append("Cada período se leyó en una consulta aparte.")
        values = []
        for period, rows in zip(cp.periods, per_period):
            try:
                result = self.o._finance.compute(replace(sub.plan, periodo=period), rows)
            except Exception:  # noqa: BLE001 - filas no interpretables: el período queda sin cifra
                values.append(Value(None, "PEN", "resultado no interpretable"))
                continue
            if result.no_data and columns:
                values.append(Value(compute.round2(0), "PEN" if not values else values[0].unidad))
                continue
            values.append(step_value(result, "sin_datos" if result.no_data else "respondida")[0])
        # Un período sin filas en una suma vale 0 con la unidad de los demás.
        units = {v.unidad for v in values if v.valor is not None}
        if len(units) == 1:
            unit = units.pop()
            values = [Value(v.valor, unit, v.motivo) for v in values]
        return values

    # ------------------------------------------------------------------ combinación
    def combination(self, spec: plan_mod.CompositeSpec) -> list[StepOutcome]:
        return [self._sub(step.id, step.pregunta) for step in spec.pasos]


def _short(text: str | None) -> str:
    return " ".join((text or "sin resultado").split())[:120]


# --------------------------------------------------------------------------- orquestación

def run_composite(orchestrator: "Orchestrator", request, interpretation, run: "_Run", trace, authorization) -> bool:
    """``True`` si la consulta se resolvió (o se cerró con un estado controlado) como compuesta."""
    try:
        spec = plan_mod.validate(interpretation.compuesta)
    except plan_mod.PlanError as exc:
        trace.event("COMPOSITE_PLAN_REJECTED", exc.code)
        return False  # sigue como consulta simple
    runner = CompositeRunner(orchestrator, request, interpretation, run, trace, authorization)
    trace.ruta = "compuesta"
    trace.consulta = f"compuesta_{spec.tipo}"
    figures: list[Figure] = []
    labels: dict[str, str] = {}
    meanings: dict[str, str] = {}
    text_labels: dict[str, str] = {}
    formulas: list[str] = []
    missing: list[str] = []

    def add(value: Value, label: str, meaning: str) -> str | None:
        if value.valor is None:
            missing.append(f"{label}: {value.motivo or 'no calculable'}")
            return None
        marker = f"c{len(figures) + 1}"
        figures.append(Figure(marcador=marker, valor=value.valor, unidad=value.unidad, origen="motor"))  # type: ignore[arg-type]
        labels[marker], meanings[marker] = label[:80], meaning
        return marker

    if spec.tipo == "comparacion_periodos":
        rows = runner.periods(spec)
        if rows is None:
            run.codes.append("COMPOSITE_PERIODS_AMBIGUOUS")
            orchestrator._finish(run, "requiere_aclaracion")
            run.texto = ("¿Qué períodos quieres comparar? Indícalos, por ejemplo: «octubre y noviembre de 2026», "
                         "«2025 frente a 2026» o «esta semana frente a la anterior».")
            return True
        values = [v for _, v, _ in rows]
        names = [label for label, _, _ in rows]
        for i, (name, value) in enumerate(zip(names, values)):
            text_labels[f"e{i + 1}"] = name
            add(value, f"{runner.label} · {name}", f"{runner.meaning} en el {_ORDINALS[i]} período")
        pairs = [(i - 1, i) for i in range(1, len(values))] + ([(0, len(values) - 1)] if len(values) > 2 else [])
        for a, b in pairs:
            diff = compute.apply("diferencia", [values[b], values[a]])
            add(diff, f"Diferencia ({names[b]} menos {names[a]})",
                f"diferencia del {_ORDINALS[b]} período respecto del {_ORDINALS[a]}")
            var = compute.apply("variacion", [values[a], values[b]])
            add(var, f"Variación porcentual ({names[a]} → {names[b]})",
                f"variación porcentual del {_ORDINALS[b]} período respecto del {_ORDINALS[a]}")
        formulas = ["diferencia = valor posterior − valor anterior", "variación = (posterior − anterior) / |anterior| × 100"]
        span = Period(desde=runner.cp.periods[0].desde, hasta=runner.cp.periods[-1].hasta)
        title = f"Comparación entre períodos · {runner.label}"
        steps_info = [runner.first]
    else:
        outcomes = runner.combination(spec)
        values: dict[str, Value] = {}
        names: dict[str, str] = {}
        for step in outcomes:
            values[step.id] = step.value
            period = f" ({period_text(step.periodo)})" if step.periodo else ""
            names[step.id] = subject(step.pregunta).capitalize()[:60] + period
            add(step.value, names[step.id], subject(step.pregunta))
        # Verificación: dos pasos con el mismo SQL ejecutado miden lo mismo (posible error del plan).
        executed = [s.sql for s in outcomes if s.sql]
        if len(set(executed)) < len(executed):
            runner.notes.append("Dos pasos ejecutaron la misma consulta: revisa si la pregunta pedía medidas distintas.")
        periods = {(s.periodo.desde, s.periodo.hasta) for s in outcomes if s.periodo}
        if len(periods) > 1:
            runner.notes.append("Los pasos usan períodos distintos; cada cifra indica el suyo.")
        for op in spec.operaciones:
            inputs = [values[ref] for ref in op.entradas]
            result = compute.apply(op.tipo, inputs)
            values[op.id] = result
            refs = ", ".join(names[r] for r in op.entradas)[:60]
            names[op.id] = (op.etiqueta or f"{op.tipo.capitalize()} de {refs}")[:80]
            add(result, names[op.id], f"{op.tipo} calculada a partir de las cifras anteriores")
            formulas.append(f"{names[op.id]}: {compute.FORMULAS[op.tipo]}")
        spans = [s.periodo for s in outcomes if s.periodo]
        span = Period(desde=min(p.desde for p in spans), hasta=max(p.hasta for p in spans)) if spans else None
        title = "Consulta compuesta"
        steps_info = outcomes

    trace.periodo = span
    trace.ruta, trace.consulta = "compuesta", f"compuesta_{spec.tipo}"  # los pasos la sobrescribieron
    run.normalized_sql = runner.sqls[-1] if runner.sqls else None
    if not figures:
        run.codes.append("COMPOSITE_NO_VERIFIED_FIGURES")
        orchestrator._finish(run, "no_resoluble")
        run.texto = ("No pude obtener cifras verificadas para ninguna parte de la consulta. "
                     + "; ".join(missing[:3]))[:900]
        return True

    text = _explain(orchestrator, request, interpretation, run, trace, figures, labels, meanings, text_labels, title, span)
    if text is None:
        return True
    notes = []
    if missing:
        notes.append("Respuesta parcial. Falta: " + "; ".join(missing[:3]) + ".")
    if formulas:
        notes.append("Fórmulas: " + "; ".join(formulas[:3]) + ".")
    notes.extend(runner.notes[:3])
    if notes:
        text = f"{text}\n\nNota: " + " ".join(notes)
    run.estado, run.texto, run.figures = "respondida", text[:3900], tuple(figures)
    run.rows = len(figures)
    run.detalle = Detail(
        tipo="consulta", titulo=title[:80], periodo=span,
        etiquetas=[FigureLabel(marcador=f.marcador, etiqueta=labels[f.marcador][:80]) for f in figures],
        nota=(" ".join(notes))[:200] or None,
    )
    trace.event("COMPOSITE", f"{spec.tipo}: {len(steps_info)} paso(s), {len(figures)} cifra(s), "
                              f"{len(missing)} faltante(s), {runner._elapsed_ms()} ms")
    return True


def _explain(orchestrator, request, interpretation, run, trace, figures, labels, meanings, text_labels, title, span):
    """Explicación con marcadores verificados (Modelo 1) o redacción determinista si se rechaza."""
    from ai_service.explanation.markers import MarkerValidationError, render_verified

    explained = tuple(figures)
    try:
        with trace.stage("explicacion"):
            return orchestrator._explainer.explain(
                trace_id=request.id_traza, intencion=interpretation.intencion, periodo=span, figures=explained,
                cuenta_nombre=None, consulta=title[:90], meanings=meanings, text_labels=text_labels,
                **orchestrator._explain_extra(request),
            )
    except MarkerValidationError as exc:
        run.codes.extend([exc.code, "EXPLANATION_FALLBACK"])
        draft = f"{title}: " + "; ".join(f"{labels[f.marcador]} {{{{{f.marcador}}}}}" for f in figures) + "."
        try:
            return render_verified(draft, explained, text_labels)
        except MarkerValidationError:
            orchestrator._finish(run, "no_resoluble", code="EXPLANATION_REJECTED")
            return None
