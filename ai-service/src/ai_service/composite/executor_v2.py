"""Consultas compuestas v2 (``AI_COMPOSITE=2``): la v1 (``executor.py``) con las correcciones de la consolidación.

1. **Identidad contable.** Un indicador del catálogo contable (margen, utilidad, ingresos operativos, costo de
   ventas) que se pide solo no se descompone: lo calcula la ruta de métricas con sus definiciones verificadas. Si se
   combina con otra medida, cada paso conserva su concepto: un paso que cambia "ingresos operativos" por "facturado"
   o "cobrado" se reescribe con la plantilla contable antes de ejecutarse.
2. **Filtros por paso.** Los valores pedidos (medio de pago, tipo de comprobante, de pedido, estado, categoría, tipo de
   compra, cuenta contable) se exigen al SQL del paso: se añaden a la solicitud de la ruta libre (``filter_problem`` y
   su reintento con el valor exacto) y se verifican en el SQL ejecutado; en una familia con foco se toma la cifra del
   foco. Si no se aplican, la cifra NO se presenta: el paso queda sin valor y la respuesta es parcial.
3. **Comparaciones agrupadas.** Si el paso devuelve filas por entidad, los períodos se emparejan por sus claves
   (columnas del ``GROUP BY``), en una sola sentencia ``FULL OUTER JOIN`` cuando el validador la admite. Una entidad
   sin registros en un período se declara así (no es cero).
4. **Rangos.** "De agosto a noviembre" es un intervalo (ruta simple con ``AI_PERIOD_RANGES``); "mes a mes" lo
   desglosa en todos sus meses.
5. **Detección.** Una comparación entre períodos sin plan del intérprete se resuelve reutilizando la MISMA
   interpretación con el período impuesto (sin otra llamada a OpenAI). Las preguntas simples siguen su ruta.
6. **Latencia.** Pasos de una combinación en paralelo (hilos con su propia traza), pasos repetidos una sola vez,
   reutilización del SQL validado y de la interpretación.
7. **Presupuesto global** de la solicitud compuesta (interpretaciones, generaciones SQL, consultas a PostgreSQL,
   tiempo y tokens) además de los límites por subpetición del BudgetGuard. Todo SQL reescrito o combinado vuelve a
   pasar por el SQL Validator y los permisos por módulo.
8. **Verificación**: operaciones pedidas por la pregunta frente a las calculadas, filtros, unidades, períodos; una
   respuesta parcial se declara al inicio.
"""

from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace

from ai_service.composite import compute, plan as plan_mod, rewrite
from ai_service.composite.compute import Value
from ai_service.composite.executor import StepOutcome, _short, step_value, subject, swap_period
from ai_service.composite.periods import (
    COMPARISON_CUE_RE,
    ComparisonPeriods,
    comparison_periods_v2,
    is_continuous_range,
)
from ai_service.http.schemas import Detail, Figure, FigureLabel, Period
from ai_service.metrics.catalog import DETECTION_ORDER, METRICS, normalize
from ai_service.orchestrator import diagnostics as tracing
from ai_service.orchestrator.model_calls import ModelUnavailable
from ai_service.orchestrator.periods import period_text, resolve_period
from ai_service.orchestrator.ports import ClassifiedError, FinanceResult

ORDINALS = ("primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "séptimo", "octavo", "noveno", "décimo",
            "undécimo", "duodécimo")
MAX_ENTITIES = 5
# XiYanSQL corre en una sola GPU con cola de espera (10 s): más de 2 generaciones a la vez la desbordan.
MAX_PARALLEL = 2


@dataclass(frozen=True)
class Limits:
    """Presupuesto global de UNA solicitud compuesta (además de los límites por subpetición)."""

    max_ms: int = 60_000
    interpretations: int = 6  # incluida la de la pregunta original
    sql_generations: int = 6
    pg_queries: int = 10
    tokens: int = 40_000


LIMITS = Limits()


# --------------------------------------------------------------------------- identidad contable

_NON_ACCOUNTING = {
    "facturación": re.compile(r"\bfactur|\bcomprobantes?\s+(?:de\s+)?ventas?\b|\bboletas?\b|\bemitid"),
    "cobros": re.compile(r"\bcobr|\bcobranza"),
    "compras": re.compile(r"\bcompr(?!ob)"),  # no "comprobantes"
    "pagos a proveedores": re.compile(r"\bpag\w*\s+(?:a|de)\s+(?:los\s+)?proveedores"),
    "caja": re.compile(r"\bcaja\b|\bsesion"),
    "inventario": re.compile(r"\bkardex|\binventario|\bstock\b|\bmerma"),
    "pedidos": re.compile(r"\bpedid"),
}


def accounting_metrics(text: str) -> list[str]:
    """Indicadores del catálogo contable nombrados en ``text`` (en orden de especificidad)."""
    norm = normalize(text)
    found = [m for m in DETECTION_ORDER if METRICS[m].pattern.search(norm)]
    # "utilidad bruta" también contiene "ingresos operativos"/"costo" en su definición, no en la pregunta: sin duplicar.
    return found


def other_concepts(text: str) -> set[str]:
    norm = normalize(text)
    return {name for name, regex in _NON_ACCOUNTING.items() if regex.search(norm)}


def accounting_only(message: str) -> bool:
    """La pregunta pide indicadores contables y ninguna otra medida: la ruta de métricas la resuelve completa."""
    return bool(accounting_metrics(message)) and not other_concepts(message)


def repair_steps(spec: plan_mod.CompositeSpec, message: str, reference) -> tuple[plan_mod.CompositeSpec, list[str]]:
    """Un paso que introduce una medida que la pregunta no pide, mientras un indicador contable pedido queda sin paso,
    se reescribe con la plantilla del indicador (mismo período del paso)."""
    wanted = accounting_metrics(message)
    covered = {m for s in spec.pasos for m in accounting_metrics(s.pregunta)}
    uncovered = [m for m in wanted if m not in covered]
    asked_other = other_concepts(message)
    notes: list[str] = []
    steps = list(spec.pasos)
    for i, step in enumerate(steps):
        if not uncovered:
            break
        if accounting_metrics(step.pregunta):
            continue
        intruding = other_concepts(step.pregunta) - asked_other
        if not intruding:
            continue
        metric = METRICS[uncovered.pop(0)]
        period = resolve_period(step.pregunta, reference) or resolve_period(message, reference)
        phrase = f" de {period_text(period)}" if period else ""
        question = f"¿Cuál fue el resultado de {metric.titulo.lower()}{phrase}?"
        steps[i] = step.model_copy(update={"pregunta": question})
        notes.append(f"Un paso se reformuló como «{metric.titulo.lower()}» (definición contable del ERP) en lugar de "
                     f"{', '.join(sorted(intruding))}.")
    return spec.model_copy(update={"pasos": steps}), notes


# --------------------------------------------------------------------------- filtros obligatorios

def _fold(text: str) -> str:
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


# Valores de enums del ERP que se escriben en español (tabla, columna, valor exacto). Los medios de pago y los
# tipos de comprobante y de pedido se reconocen con ``ErpModules.mentioned_values``.
_VALUE_RULES: tuple[tuple[re.Pattern[str], str, str, str], ...] = (
    (re.compile(r"\bcerrad[oa]s?\b|\bse\s+cerr(?:o|aron)\b"), "sales_order", "status", "Closed"),
    (re.compile(r"\bcancelad[oa]s?\b|\bse\s+cancel(?:o|aron)\b"), "sales_order", "status", "Cancelled"),
    (re.compile(r"\bgastos?\s+operativos?\b"), "informal_purchase", "purchase_type", "OperatingExpense"),
    (re.compile(r"\b(?:servicios?\s+(?:para|de)\s+eventos?|eventos)\b"), "informal_purchase", "expense_category", "EventServices"),
    (re.compile(r"\b(?:articulos?|productos?|insumos?)\s+de\s+limpieza\b|\blimpieza\b"), "informal_purchase", "expense_category", "CleaningSupplies"),
    (re.compile(r"\btransporte\b|\bdelivery\b"), "informal_purchase", "expense_category", "TransportAndDelivery"),
    (re.compile(r"\bpersonal\s+eventual\b"), "informal_purchase", "expense_category", "CasualStaff"),
    (re.compile(r"\bgastos?\s+menores\b"), "informal_purchase", "expense_category", "OtherMinorExpenses"),
)
_ACCOUNT_RE = re.compile(r"\bcuentas?\s+(?:contables?\s+)?(?:n[°º]?\s*)?(\d{2,10})\b")
_BREAKDOWN_RE = re.compile(r"\bpor\s+cada\b|\bpor\s+(?:tipo|medio|estado|categor|proveedor|producto|plato|mesa)\b|\bcada\s+uno\b")


def required_filters(question: str, modules) -> tuple[tuple[str, str, str, str], ...]:
    """Filtros que el SQL del paso debe conservar: ``(descripción, tabla, columna, valor)``. Un desglose ("por cada
    medio de pago") no es un filtro."""
    if modules is None or _BREAKDOWN_RE.search(_fold(question)):
        return ()
    out: list[tuple[str, str, str, str]] = []
    literal_tables = sorted({t for t in modules.tables})
    for table, column, value in modules.mentioned_values(question, literal_tables):
        out.append((value, table, column, value))
    folded = _fold(question)
    for regex, table, column, value in _VALUE_RULES:
        if regex.search(folded) and table in modules.tables and all(v != value for _d, _t, _c, v in out):
            out.append((value, table, column, value))
    for code in _ACCOUNT_RE.findall(folded):
        out.append((f"cuenta {code}", "accounting_account", "", code))
    return tuple(out[:4])


def literal_applied(sql: str | None, value: str) -> bool:
    """El valor aparece como literal en el SQL ejecutado (``= 'Yape'``, ``LIKE '701%'``, ``IN (…, 'Closed')``)."""
    if not sql:
        return False
    import sqlglot
    from sqlglot import exp
    from sqlglot.errors import SqlglotError

    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except SqlglotError:
        return False
    wanted = value.lower()
    return any(wanted in lit.this.lower() for lit in tree.find_all(exp.Literal) if lit.is_string)


def _tables(sql: str | None) -> set[str]:
    if not sql:
        return set()
    import sqlglot
    from sqlglot import exp
    from sqlglot.errors import SqlglotError

    try:
        return {t.name for t in sqlglot.parse_one(sql, read="postgres").find_all(exp.Table)}
    except SqlglotError:
        return set()


_NAMED = (("haber", re.compile(r"\bhaber\b|\babon")), ("debe", re.compile(r"\bdebe\b|\bcargo")), ("saldo", re.compile(r"\bsaldo")))


def named_value(result: FinanceResult | None, question: str) -> tuple[Value, str, str] | None:
    """Resultado sin cifra principal (p. ej. saldo de cuenta: saldo, debe y haber): la cifra que nombra la pregunta."""
    if result is None or result.no_data or result.primary:
        return None
    folded = _fold(question)
    for word, regex in _NAMED:
        if regex.search(folded):
            for f in result.figures:
                label = _fold(result.labels.get(f.marcador, ""))
                if word in label:
                    return Value(f.valor, f.unidad), result.labels.get(f.marcador, ""), word
    return None


def focus_value(result: FinanceResult, focus: str) -> tuple[Value, str, str] | None:
    """Cifra del grupo pedido en una familia agrupada con foco ("cobrado en Efectivo"), no el total del período."""
    for f in result.figures:
        label = result.labels.get(f.marcador, "")
        if label.lower().startswith(focus.lower()) and f.marcador in result.primary:
            return Value(f.valor, f.unidad), label, result.meanings.get(f.marcador, label.lower())
    return None


# --------------------------------------------------------------------------- textos para el Modelo 1

def plain(text: str, fallback: str = "valor consultado") -> str:
    """Significado para el explicador: sin dígitos ni llaves, ≤ 90 caracteres (``PlainLabel``)."""
    cleaned = " ".join(re.sub(r"[\d{}]", "", text).split()).strip(" ,.;:-·")
    return (cleaned or fallback)[:90]


# --------------------------------------------------------------------------- ejecución

@dataclass
class Grouped:
    keys: list[str]
    metric: str
    unit: str
    entities: list[tuple[str, list[Value | None]]]  # None = sin registros en ese período


@dataclass
class Usage:
    interpretations: int = 1
    pg_queries: int = 0
    generations_start: int = 0
    exceeded: list[str] = field(default_factory=list)


class Runner:
    def __init__(self, orchestrator, request, interpretation, run, trace, authorization) -> None:
        self.o, self.request, self.interpretation = orchestrator, request, interpretation
        self.run, self.trace, self.authorization = run, trace, authorization
        self.started = time.perf_counter()
        self.notes: list[str] = []
        self.sqls: list[str] = []
        self.calls = 0
        self.usage = Usage(generations_start=getattr(getattr(orchestrator, "_generator", None), "calls", 0))
        self.grouped: Grouped | None = None
        self.cache: dict[tuple, StepOutcome] = {}
        self.inconsistent = False

    # ------------------------------------------------------------------ presupuesto global
    def elapsed_ms(self) -> int:
        return int((time.perf_counter() - self.started) * 1000)

    def tokens(self) -> int:
        try:
            records = self.o._interpreter._gateway._guard._usage.records()
        except AttributeError:
            return 0
        prefix = self.request.id_traza
        return sum(r.input_tokens + r.output_tokens for r in records
                   if r.trace_id == prefix or r.trace_id.startswith(prefix[:58] + "-s"))

    def generations(self) -> int:
        return getattr(getattr(self.o, "_generator", None), "calls", 0) - self.usage.generations_start

    def denied(self, interpretation: bool = False, pg: bool = False) -> str | None:
        checks = [
            (self.elapsed_ms() > LIMITS.max_ms, "tiempo máximo de la consulta compuesta"),
            (interpretation and self.usage.interpretations >= LIMITS.interpretations, "límite de interpretaciones"),
            (self.generations() >= LIMITS.sql_generations, "límite de generaciones SQL"),
            (pg and self.usage.pg_queries >= LIMITS.pg_queries, "límite de consultas a la base"),
            (self.tokens() >= LIMITS.tokens, "límite de tokens"),
        ]
        reason = next((r for hit, r in checks if hit), None)
        if reason:
            self.usage.exceeded.append(reason)
        return reason

    # ------------------------------------------------------------------ pasos
    def step(self, step_id: str, question: str, *, override: Period | None = None, reuse: bool = False,
             required: tuple = (), recorder: tracing.TraceRecorder | None = None) -> StepOutcome:
        from ai_service.orchestrator.pipeline import _Run

        key = (question, override.desde if override else None, override.hasta if override else None, reuse)
        if key in self.cache:  # paso repetido: mismo resultado verificado, sin volver a ejecutar
            return replace(self.cache[key], id=step_id)
        reason = self.denied(interpretation=not reuse)
        if reason:
            return StepOutcome(step_id, question, "omitido", Value(None, "PEN", reason))
        trace = recorder or self.trace
        sub = _Run(sub=True, period_override=override, required_filters=required)
        try:
            if reuse:
                # La interpretación de la pregunta original, con el período impuesto: sin otra llamada a OpenAI.
                interpretation = _single_period(self.interpretation)
                self.o._route(self.request, interpretation, sub, trace, self.authorization, None)
            else:
                self.usage.interpretations += 1
                self.calls += 1
                trace_id = f"{self.request.id_traza[:58]}-s{self.calls}"
                sub_request = self.request.model_copy(update={"mensaje": question, "historial": [], "id_traza": trace_id})
                self.o._run(sub_request, sub, self.authorization)
        except (ModelUnavailable, ClassifiedError) as exc:
            return StepOutcome(step_id, question, "error", Value(None, "PEN", f"el paso no se pudo ejecutar ({getattr(exc, 'code', 'ERROR')})"))
        sub.ruta = trace.ruta
        self.usage.pg_queries += sum(1 for s in trace.stages if s.etapa == "ejecucion_sql") if recorder else 1
        chosen = None
        if sub.result is not None and sub.plan is not None and sub.plan.foco:
            chosen = focus_value(sub.result, sub.plan.foco)
        chosen = chosen or named_value(sub.result, question)
        value, label, meaning = chosen or step_value(sub.result, sub.estado, sub.texto if sub.estado != "respondida" else None)
        if sub.estado not in ("respondida", "sin_datos") and value.valor is None:
            value = Value(None, "PEN", _short(sub.texto))
        read = _tables(sub.normalized_sql)
        missing = [d for d, t, _c, v in required if value.valor is not None and (t in read or t == "accounting_account")
                   and not literal_applied(sub.normalized_sql, v)
                   and not (sub.plan is not None and sub.plan.foco and v.lower() in sub.plan.foco.lower())]
        if missing:
            # Nunca una cifra sin filtrar como si correspondiera al filtro pedido.
            value = Value(None, value.unidad, f"no se pudo aplicar el filtro {', '.join(missing)}")
        out = StepOutcome(step_id, question, sub.estado, value, label, meaning, sub.ruta, sub.periodo, sub.normalized_sql)
        out._run = sub  # type: ignore[attr-defined]
        if sub.normalized_sql:
            self.sqls.append(sub.normalized_sql)
        self.cache[key] = out
        return out

    def rows(self, sql: str) -> list | None:
        """SQL reescrito o combinado → SQL Validator → permisos por módulo → Executor (estado auxiliar)."""
        from ai_service.orchestrator.pipeline import _Run

        if self.denied(pg=True):
            return None
        scratch = _Run()
        self.usage.pg_queries += 1
        rows = self.o._validated_rows(sql, self.authorization, scratch, self.trace)
        if rows is not None:
            self.sqls.append(scratch.normalized_sql or sql)
        return rows

    # ------------------------------------------------------------------ comparación entre períodos
    def periods(self, cp: ComparisonPeriods, step_question: str | None) -> list[Value] | None:
        """Valores por período (o ``self.grouped`` por entidad). ``step_question`` None = reutilizar la interpretación."""
        self.cp = cp
        if cp.mixed_completeness:
            self.notes.append("Se compara un período en curso (con datos hasta hoy) con uno completo: la variación no es homogénea.")
        reuse = step_question is None
        question = step_question or self.request.mensaje
        required = required_filters(question, self.o._modules) or required_filters(self.request.mensaje, self.o._modules)
        first_q = question if reuse else swap_period(question, cp.periods[0])
        first = self.step("p1", first_q, override=cp.periods[0] if reuse else None, reuse=reuse, required=required)
        self.first = first
        sub = getattr(first, "_run", None)
        values: list[Value] | None = None
        if sub is not None and sub.plan is not None and sub.normalized_sql and sub.periodo is not None and first.value.valor is not None:
            values = self._rewritten(sub, cp, required)
        if values is None:  # métrica contable, saldo o SQL sin fechas reconocibles: un paso por período
            values = [first.value]
            shapes = {_shape(first.sql)}
            for p in cp.periods[1:]:
                nxt = self.step("p1", question if reuse else swap_period(question, p), override=p if reuse else None,
                                reuse=reuse, required=required)
                values.append(nxt.value)
                shapes.add(_shape(nxt.sql))
            if len(shapes - {None}) > 1:
                # Verificación: los períodos deben medirse con la misma consulta (salvo las fechas); si no, la
                # comparación no es homogénea y se declara en lugar de presentarla como comparable.
                self.inconsistent = True
                self.notes.append("Los períodos no se midieron con la misma definición (columnas o filtros distintos).")
        base = subject(step_question or self.request.mensaje)
        self.label = base.capitalize()[:60] or first.label or "Valor"
        self.meaning = plain(base)
        return values

    def _rewritten(self, sub, cp: ComparisonPeriods, required: tuple) -> list[Value] | None:
        sqls = [rewrite.with_period(sub.normalized_sql, sub.periodo, p) for p in cp.periods]
        if not all(sqls):
            return None
        read = _tables(sub.normalized_sql)
        if any(not literal_applied(s, v) for s in sqls for _d, t, c, v in required if c and t in read):
            return None  # la reescritura perdió un filtro (no debería): se ejecuta por período
        columns = rewrite.single_row_columns(sub.normalized_sql)
        if columns:
            rows = self.rows(rewrite.cross_join(sqls, columns))  # type: ignore[arg-type]
            if not rows:
                return None
            per_period = rewrite.split_row(rows[0], len(sqls), columns)
            self.notes.append("Todos los períodos se leyeron en una sola consulta (misma instantánea de datos).")
            return self._values(sub, cp, per_period, single=True)
        grouped = rewrite.grouped_columns(sub.normalized_sql)
        if grouped:
            return self._grouped(sub, cp, sqls, *grouped)
        per_period = []
        for sql in sqls:
            rows = self.rows(sql)  # type: ignore[arg-type]
            if rows is None:
                return None
            per_period.append(rows)
        self.notes.append("Cada período se leyó en una consulta aparte.")
        return self._values(sub, cp, per_period, single=False)

    def _values(self, sub, cp, per_period, single: bool) -> list[Value]:
        values = []
        for period, rows in zip(cp.periods, per_period):
            try:
                result = self.o._finance.compute(replace(sub.plan, periodo=period), rows)
            except Exception:  # noqa: BLE001
                values.append(Value(None, "PEN", "resultado no interpretable"))
                continue
            if result.no_data and single:
                values.append(Value(compute.round2(0), "PEN"))  # suma o conteo sin filas en ese período: 0
                continue
            chosen = focus_value(result, sub.plan.foco) if sub.plan.foco and not result.no_data else None
            values.append((chosen or step_value(result, "sin_datos" if result.no_data else "respondida"))[0])
        units = {v.unidad for v in values if v.valor is not None}
        if len(units) == 1:
            unit = units.pop()
            values = [Value(v.valor, unit, v.motivo) for v in values]
        return values

    def _grouped(self, sub, cp, sqls, keys: list[str], metrics: list[str]) -> list[Value] | None:
        metric = _main_metric(sub, metrics)
        joined = self.rows(rewrite.full_join(sqls, keys, [metric]))
        by_entity: dict[tuple, list[object]] = {}
        if joined is not None:
            self.notes.append("Los períodos se emparejaron por entidad en una sola consulta (misma instantánea de datos).")
            for row in joined:
                key = tuple(row.get(k) for k in keys)
                if key in by_entity:
                    return None  # clave repetida: emparejar duplicaría importes
                by_entity[key] = [row.get(f"p{i}__{metric}") for i in range(1, len(sqls) + 1)]
        else:  # el validador no admite la sentencia combinada (límite de JOIN): un período por sentencia, por clave
            self.notes.append("Cada período se leyó en una consulta aparte y se emparejó por entidad.")
            for i, sql in enumerate(sqls):
                rows = self.rows(sql)
                if rows is None:
                    return None
                seen = set()
                for row in rows:
                    key = tuple(row.get(k) for k in keys)
                    if key in seen:
                        return None
                    seen.add(key)
                    by_entity.setdefault(key, [None] * len(sqls))[i] = row.get(metric)
        unit = "N" if re.search(r"count|cantidad|number|qty|quantity|units?", metric, re.I) else "PEN"
        entities = []
        for key, raw in by_entity.items():
            named = [str(v) for k, v in zip(keys, key) if v is not None and not re.search(r"(^id$|_id$)", k)]
            label = " · ".join(named or [str(v) for v in key if v is not None]) or "Sin clasificar"
            vals = [None if v is None else Value(compute.round2(v), unit) for v in raw]
            entities.append((label, vals))
        entities.sort(key=lambda e: -max((abs(v.valor) for v in e[1] if v is not None), default=0))
        self.grouped = Grouped(keys=keys, metric=metric, unit=unit, entities=entities)
        totals = []
        for i in range(len(sqls)):
            present = [e[1][i].valor for e in entities if e[1][i] is not None]
            totals.append(Value(compute.round2(sum(present)) if present else compute.round2(0), unit))
        return totals


_DATE_LIT_RE = re.compile(r"'\d{4}-\d{2}-\d{2}[^']*'")


def _shape(sql: str | None) -> str | None:
    """SQL sin sus literales de fecha: dos períodos medidos igual tienen la misma forma."""
    return _DATE_LIT_RE.sub("'?'", sql) if sql else None


def _main_metric(sub, metrics: list[str]) -> str:
    wanted = set()
    for m in ((sub.plan.solicitud or {}).get("metrics") or []) if sub.plan else []:
        wanted |= set(re.findall(r"[a-z]+", str(m).lower()))
    scored = sorted(metrics, key=lambda c: -len(set(re.findall(r"[a-z]+", c.lower())) & wanted))
    return scored[0]


_TIME_DIM_RE = re.compile(r"month|mes|date|fecha|period|day|dia|week|semana|year|anio|año", re.I)


def _single_period(interpretation):
    """La interpretación original para UN período: sin intención de comparación ni dimensiones de tiempo (el período
    lo impone el ejecutor), para que el SQL de cada período tenga la misma forma."""
    free = interpretation.consulta_libre
    if free is None:
        return interpretation
    update = {}
    if free.intent in ("comparison", "timeseries"):
        update["intent"] = "aggregate"
    dims = [d for d in free.dimensions if not _TIME_DIM_RE.search(d)]
    groups = [g for g in free.group_by if not _TIME_DIM_RE.search(g)]
    if dims != list(free.dimensions):
        update["dimensions"] = dims
    if groups != list(free.group_by):
        update["group_by"] = groups
    return replace(interpretation, consulta_libre=free.model_copy(update=update)) if update else interpretation


# --------------------------------------------------------------------------- verificación pregunta ↔ operaciones

_OP_CUES = (
    (re.compile(r"porcentaje|proporci|\bparte\s+de\b|participaci|por\s+ciento|\bmargen\b"), "%", "el porcentaje pedido"),
    (re.compile(r"diferencia|cu[aá]nto\s+m[aá]s|cu[aá]nto\s+menos|difieren|\bneto\b|alcanz[oó]\s+para"), "diferencia", "la diferencia pedida"),
    (re.compile(r"\bpromedio\b|\bmedio\s+por\b|\ben\s+promedio\b|\bdivide\b"), "promedio", "el promedio pedido"),
)


def missing_operations(message: str, computed: set[str], units: set[str]) -> list[str]:
    folded = _fold(message)
    out = []
    for regex, op, text in _OP_CUES:
        if not regex.search(folded):
            continue
        ok = ("%" in units) if op == "%" else (op in computed or (op == "promedio" and "razon" in computed))
        if not ok:
            out.append(text)
    return out


# --------------------------------------------------------------------------- orquestación

def run_composite(orchestrator, request, interpretation, run, trace, authorization) -> bool:
    """``True`` si la consulta se resolvió (o se cerró con un estado controlado) como compuesta."""
    reference = request.fecha_referencia_lima
    spec = None
    if interpretation.compuesta is not None:
        try:
            spec = plan_mod.validate(interpretation.compuesta)
        except plan_mod.PlanError as exc:
            trace.event("COMPOSITE_PLAN_REJECTED", exc.code)
            spec = None
    if spec is not None and spec.tipo == "combinacion" and accounting_only(request.mensaje):
        trace.event("COMPOSITE_ACCOUNTING_ROUTE", "indicador del catálogo contable: ruta de métricas")
        return False  # margen, utilidad, ingresos operativos…: definiciones verificadas del catálogo
    cp = comparison_periods_v2(request.mensaje, reference)
    if spec is None:
        # Detección determinista: comparación entre períodos sin plan del intérprete (no se fuerza nada más).
        if cp is None or not COMPARISON_CUE_RE.search(request.mensaje) and len(cp.periods) < 3:
            return False
        trace.event("COMPOSITE_DETECTED", f"{len(cp.periods)} períodos sin plan: se reutiliza la interpretación")
        return _periods(orchestrator, request, interpretation, run, trace, authorization, cp, None)
    if spec.tipo == "comparacion_periodos":
        if cp is None:
            if is_continuous_range(request.mensaje, reference):
                return False  # intervalo continuo: la ruta simple lo resuelve como un solo período
            run.codes.append("COMPOSITE_PERIODS_AMBIGUOUS")
            orchestrator._finish(run, "requiere_aclaracion")
            run.texto = ("¿Qué períodos quieres comparar? Indícalos, por ejemplo: «octubre y noviembre de 2026», "
                         "«2025 frente a 2026», «esta semana frente a la anterior» o «mes a mes de agosto a noviembre».")
            return True
        return _periods(orchestrator, request, interpretation, run, trace, authorization, cp, spec.pasos[0].pregunta)
    spec, repaired = repair_steps(spec, request.mensaje, reference)
    return _combination(orchestrator, request, interpretation, run, trace, authorization, spec, repaired)


class _Answer:
    def __init__(self) -> None:
        self.figures: list[Figure] = []
        self.labels: dict[str, str] = {}
        self.meanings: dict[str, str] = {}
        self.text_labels: dict[str, str] = {}
        self.missing: list[str] = []
        self.absent: list[str] = []
        self.formulas: list[str] = []
        self.computed: set[str] = set()

    def add(self, value: Value | None, label: str, meaning: str, op: str | None = None) -> None:
        if value is None:
            return
        if value.valor is None:
            self.missing.append(f"{label}: {value.motivo or 'no calculable'}")
            return
        if len(self.figures) >= 20:
            return
        marker = f"c{len(self.figures) + 1}"
        self.figures.append(Figure(marcador=marker, valor=value.valor, unidad=value.unidad, origen="motor"))  # type: ignore[arg-type]
        self.labels[marker], self.meanings[marker] = label[:80], plain(meaning)
        if op:
            self.computed.add(op)


def _periods(orchestrator, request, interpretation, run, trace, authorization, cp, step_question) -> bool:
    runner = Runner(orchestrator, request, interpretation, run, trace, authorization)
    values = runner.periods(cp, step_question)
    names = list(cp.labels)
    ans = _Answer()
    if runner.grouped is not None:
        g = runner.grouped
        shown = g.entities[:MAX_ENTITIES]
        for n, (entity, vals) in enumerate(shown):
            ans.text_labels[f"e{n + 1}"] = entity
            for i, v in enumerate(vals):
                if v is None:
                    ans.absent.append(f"{entity} no tiene registros en {names[i]}")
                    continue
                ans.add(v, f"{entity} · {names[i]}", f"{runner.meaning} del {ORDINALS[n]} grupo en el {ORDINALS[i]} período")
            if len(vals) == 2 and all(v is not None for v in vals):
                ans.add(compute.apply("diferencia", [vals[1], vals[0]]), f"{entity} · diferencia",
                        f"diferencia del {ORDINALS[n]} grupo entre períodos", "diferencia")
        if len(g.entities) > MAX_ENTITIES:
            runner.notes.append(f"Se detallan {MAX_ENTITIES} de {len(g.entities)} grupos; los totales usan todos.")
        for i, total in enumerate(values):
            ans.add(total, f"Total · {names[i]}", f"total del {ORDINALS[i]} período")
        if len(values) == 2:
            ans.add(compute.apply("diferencia", [values[1], values[0]]), "Total · diferencia", "diferencia del total entre períodos", "diferencia")
            ans.add(compute.apply("variacion", [values[0], values[1]]), "Total · variación porcentual",
                    "variación porcentual del total entre períodos", "variacion")
    else:
        for i, (name, value) in enumerate(zip(names, values)):
            ans.text_labels[f"e{i + 1}"] = name
            ans.add(value, f"{runner.label} · {name}", f"{runner.meaning} en el {ORDINALS[i]} período")
        pairs = [(i - 1, i) for i in range(1, len(values))] if len(values) <= 3 else []
        if len(values) > 2:
            pairs.append((0, len(values) - 1))
        for a, b in pairs:
            ans.add(compute.apply("diferencia", [values[b], values[a]]), f"Diferencia ({names[b]} menos {names[a]})",
                    f"diferencia del {ORDINALS[b]} período respecto del {ORDINALS[a]}", "diferencia")
            ans.add(compute.apply("variacion", [values[a], values[b]]), f"Variación porcentual ({names[a]} → {names[b]})",
                    f"variación porcentual del {ORDINALS[b]} período respecto del {ORDINALS[a]}", "variacion")
    ans.formulas = ["diferencia = valor posterior − valor anterior", "variación = (posterior − anterior) / |anterior| × 100"]
    span = Period(desde=cp.periods[0].desde, hasta=cp.periods[-1].hasta)
    title = f"Comparación entre períodos · {runner.label}"
    return _respond(orchestrator, request, interpretation, run, trace, runner, ans, title, span, "comparacion_periodos")


def _combination(orchestrator, request, interpretation, run, trace, authorization, spec, repaired) -> bool:
    runner = Runner(orchestrator, request, interpretation, run, trace, authorization)
    runner.notes.extend(repaired)
    steps = spec.pasos
    required = [required_filters(s.pregunta, orchestrator._modules) for s in steps]
    outcomes: list[StepOutcome]
    if len(steps) > 1:
        def work(i: int) -> tuple[StepOutcome, tracing.TraceRecorder]:
            with tracing.recording() as recorder:
                return runner.step(steps[i].id, steps[i].pregunta, required=required[i], recorder=recorder), recorder
        with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL, len(steps)), thread_name_prefix="compuesta") as pool:
            results = list(pool.map(work, range(len(steps))))
        outcomes = []
        for i, (outcome, recorder) in enumerate(results):
            trace.stages.extend(recorder.stages)  # la traza de la solicitud conserva las etapas de cada paso
            if outcome.estado == "error":
                # Fallo transitorio (p. ej. cola del servidor de inferencia): un reintento en serie, sin caché.
                runner.cache.pop(next((k for k, v in runner.cache.items() if v is outcome), None), None)
                outcome = runner.step(steps[i].id, steps[i].pregunta, required=required[i])
            outcomes.append(outcome)
    else:
        outcomes = [runner.step(steps[0].id, steps[0].pregunta, required=required[0])]
    ans = _Answer()
    values: dict[str, Value] = {}
    names: dict[str, str] = {}
    for step in outcomes:
        values[step.id] = step.value
        period = f" ({period_text(step.periodo)})" if step.periodo else ""
        names[step.id] = subject(step.pregunta).capitalize()[:60] + period
        ans.add(step.value, names[step.id], subject(step.pregunta))
    executed = [s.sql for s in outcomes if s.sql]
    if len(set(executed)) < len(executed):
        runner.notes.append("Dos pasos ejecutaron la misma consulta: revisa si la pregunta pedía medidas distintas.")
    periods = {(s.periodo.desde, s.periodo.hasta) for s in outcomes if s.periodo}
    if len(periods) > 1:
        runner.notes.append("Los pasos usan períodos distintos; cada cifra indica el suyo.")
    for op in spec.operaciones:
        result = compute.apply(op.tipo, [values[ref] for ref in op.entradas])
        values[op.id] = result
        refs = ", ".join(names[r] for r in op.entradas)[:60]
        names[op.id] = (op.etiqueta or f"{op.tipo.capitalize()} de {refs}")[:80]
        ans.add(result, names[op.id], f"{op.tipo} calculada a partir de las cifras anteriores", op.tipo)
        ans.formulas.append(f"{names[op.id]}: {compute.FORMULAS[op.tipo]}")
    spans = [s.periodo for s in outcomes if s.periodo]
    span = Period(desde=min(p.desde for p in spans), hasta=max(p.hasta for p in spans)) if spans else None
    return _respond(orchestrator, request, interpretation, run, trace, runner, ans, "Consulta compuesta", span, "combinacion")


def _respond(orchestrator, request, interpretation, run, trace, runner: Runner, ans: _Answer, title, span, kind) -> bool:
    trace.periodo = span
    trace.ruta, trace.consulta = "compuesta", f"compuesta_{kind}"
    run.normalized_sql = runner.sqls[-1] if runner.sqls else None
    # Verificación: las operaciones que pide la pregunta se calcularon.
    ans.missing.extend(missing_operations(request.mensaje, ans.computed, {f.unidad for f in ans.figures}))
    if getattr(runner, "inconsistent", False):
        ans.missing.append("una comparación homogénea: los períodos se midieron con definiciones distintas")
    if runner.usage.exceeded:
        ans.missing.append("se alcanzó el " + runner.usage.exceeded[0])
    if not ans.figures:
        run.codes.append("COMPOSITE_NO_VERIFIED_FIGURES")
        orchestrator._finish(run, "no_resoluble")
        run.texto = ("No pude obtener cifras verificadas para la consulta. " + "; ".join(dict.fromkeys(ans.missing))[:600]).strip()
        return True
    text = _explain(orchestrator, request, interpretation, run, trace, ans, title, span)
    if text is None:
        return True
    notes = []
    if ans.absent:
        notes.append("Sin registros: " + "; ".join(ans.absent[:4]) + " (no es un cero).")
    if ans.formulas:
        notes.append("Fórmulas: " + "; ".join(ans.formulas[:3]) + ".")
    notes.extend(runner.notes[:3])
    if ans.missing:
        # Una respuesta parcial se declara primero: nunca se presenta como completa.
        text = "Respuesta parcial. Falta: " + "; ".join(dict.fromkeys(ans.missing))[:400] + ".\n\n" + text
    if notes:
        text = f"{text}\n\nNota: " + " ".join(notes)
    run.estado, run.texto, run.figures = "respondida", text[:3900], tuple(ans.figures)
    run.rows = len(ans.figures)
    run.detalle = Detail(
        tipo="consulta", titulo=title[:80], periodo=span,
        etiquetas=[FigureLabel(marcador=f.marcador, etiqueta=ans.labels[f.marcador][:80]) for f in ans.figures],
        nota=(" ".join(["Respuesta parcial." if ans.missing else "", *notes]).strip())[:200] or None,
    )
    trace.event("COMPOSITE", f"v2 {kind}: {len(ans.figures)} cifra(s), {len(ans.missing)} faltante(s), "
                              f"interpretaciones {runner.usage.interpretations}, SQL {runner.generations()}, "
                              f"consultas {runner.usage.pg_queries}, tokens {runner.tokens()}, {runner.elapsed_ms()} ms")
    return True


def _explain(orchestrator, request, interpretation, run, trace, ans: _Answer, title, span):
    """Explicación con marcadores verificados (Modelo 1) o redacción determinista si se rechaza o no es válida."""
    from pydantic import ValidationError

    from ai_service.explanation.markers import MarkerValidationError, render_verified

    explained = tuple(ans.figures)
    try:
        with trace.stage("explicacion"):
            return orchestrator._explainer.explain(
                trace_id=request.id_traza, intencion=interpretation.intencion, periodo=span, figures=explained,
                cuenta_nombre=None, consulta=plain(title, "Consulta compuesta"), meanings=ans.meanings,
                text_labels=ans.text_labels, **orchestrator._explain_extra(request),
            )
    except (MarkerValidationError, ValidationError) as exc:
        run.codes.extend([getattr(exc, "code", "EXPLAIN_INPUT_INVALID"), "EXPLANATION_FALLBACK"])
        draft = f"{title}: " + "; ".join(f"{ans.labels[f.marcador]} {{{{{f.marcador}}}}}" for f in ans.figures) + "."
        try:
            return render_verified(draft, explained, ans.text_labels)
        except MarkerValidationError:
            orchestrator._finish(run, "no_resoluble", code="EXPLANATION_REJECTED")
            return None
