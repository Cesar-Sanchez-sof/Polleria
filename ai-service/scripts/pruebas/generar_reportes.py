"""Ejecuta los grupos de pruebas con mocks de Modelo R y regenera sus evidencias (biblioteca estándar + pytest).

Por cada grupo: localiza las funciones con ``ast`` (node IDs exactos, en su carpeta actual de ``tests/``), verifica con
``pytest --collect-only``, ejecuta pytest con esos node IDs y escribe en ``tests/NN_<grupo>/resultados/``:
``NN_<grupo>.html``, ``salida_terminal.txt``, ``junit.xml`` y ``metadatos.json``. Sustituye rutas personales y aborta
sin escribir si la salida contiene un valor real de los ``.env`` locales o identificadores personales.

    python ai-service\scripts\pruebas\generar_reportes.py               # todos los grupos con mocks
    python ai-service\scripts\pruebas\generar_reportes.py 01 --mostrar  # un grupo, mostrando la salida de pytest
No modifica las pruebas ni el código evaluado. Si una prueba falla, el reporte lo muestra tal cual.
"""
from __future__ import annotations

import ast
import html
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]  # ai-service/
ROOT = SERVICE.parent
PY = {"venv": r".venv\Scripts\python.exe", "venv-mcp": r".venv-mcp\Scripts\python.exe"}
MOCKS = ("Mocks: tests/guards.py bloquea red, base de datos y variables sensibles; modelos y servicios simulados "
         "con dobles de prueba. Sin costo ni servicios externos.")

GROUPS = [
    {"n": "01", "slug": "validacion_sql_allowlist", "titulo": "Validación SQL y allowlist", "tipo": "Unitaria (mocks)",
     "objetivo": "Comprobar que el validador solo aprueba una sentencia SELECT dentro de la allowlist del rol, rechaza "
                 "operaciones de escritura y consultas adversariales, acota el resultado y aplica la regla contable P-4 "
                 "(solo asientos registrados) sin que el modelo pueda eludirla.",
     "conclusion": "La barrera SQL de Modelo R acepta las consultas válidas y bloquea escritura, tablas fuera del rol, "
                   "productos cartesianos y cualquier intento de saltar el filtro de asientos registrados.",
     "funcs": {"tests/test_validator.py": {
         "valid_cases_are_approved": "Las consultas válidas de referencia se aprueban y se normalizan.",
         "invalid_and_adversarial_cases_are_rejected": "Escritura, varias sentencias, catálogos del sistema y funciones peligrosas se rechazan.",
         "no_forbidden_case_is_accepted": "Ningún caso del conjunto prohibido llega a aprobarse.",
         "tables_are_within_role_allowlist": "Toda consulta aprobada usa solo tablas permitidas para el rol.",
         "cartesian_joins_are_rejected": "Se rechazan los productos cartesianos (JOIN sin condición).",
         "missing_limit_is_added": "Si falta LIMIT, el validador añade uno acotado."},
         "tests/test_registered_entries.py": {
         "filter_is_added_with_the_alias_chosen_by_the_model": "P-4: se añade status = TRUE respetando el alias que eligió el modelo.",
         "or_from_the_model_cannot_bypass_the_filter": "Un OR escrito por el modelo no puede anular el filtro de asientos registrados."}}},
    {"n": "02", "slug": "generacion_sql", "titulo": "Generación SQL (XiYanSQL + QLoRA v1.7)", "tipo": "Unitaria e integración (mocks)",
     "objetivo": "Verificar el ciclo de generación: el SQL de cada familia del entrenamiento pasa el validador real, se "
                 "reescribe para la base real, las comparaciones ejecutan dos generaciones, y el texto del usuario o un SQL "
                 "rechazado nunca llegan al generador ni al ejecutor.",
     "conclusion": "El generador recibe solo solicitudes estructuradas; su SQL se valida y reescribe antes de ejecutarse, "
                   "y los resultados vacíos se tratan como «sin datos», no como fallo.",
     "funcs": {"tests/test_query_families.py": {
         "every_family_training_sql_passes_the_real_validator": "El SQL de entrenamiento de cada familia pasa el validador real.",
         "model_sees_training_names_and_sql_is_rewritten_for_the_real_database": "El modelo ve los nombres del entrenamiento y el SQL se reescribe a la base real.",
         "period_comparison_runs_two_generations_and_computes_the_difference": "Una comparación de periodos genera dos consultas y calcula la diferencia.",
         "zero_rows_is_a_successful_query_without_data_not_a_failure": "Cero filas es una consulta correcta sin datos, no un error."},
         "tests/test_sqlgen_pipeline.py": {
         "generated_sql_is_validated_executed_and_computed": "El SQL generado se valida, se ejecuta y se calcula el resultado.",
         "user_text_never_reaches_model_2": "El texto libre del usuario nunca llega al generador SQL.",
         "no_rejected_sql_reaches_the_executor": "Ningún SQL rechazado llega al ejecutor."}}},
    {"n": "03", "slug": "rag", "titulo": "RAG v2.1.3 (híbrido Zilliz + léxico)", "tipo": "Unitaria (mocks)",
     "objetivo": "Comprobar que el corpus RAG está versionado, solo nombra tablas autorizadas y no contiene preguntas ni "
                 "SQL del benchmark; que el contexto respeta el presupuesto del prompt; y que la búsqueda híbrida cae al "
                 "modo léxico ante fallos sin ampliar permisos.",
     "conclusion": "El RAG aporta contexto sin contaminar la evaluación, sin desbordar el prompt y sin cambiar el esquema "
                   "ni los permisos del generador.",
     "funcs": {"tests/test_rag_v2.py": {
         "corpus_is_typed_versioned_and_only_names_allowlisted_tables": "El corpus está tipado, versionado y solo nombra tablas autorizadas.",
         "no_benchmark_question_or_gold_sql_in_corpus": "Ninguna pregunta ni SQL Gold del benchmark está en el corpus (sin contaminación).",
         "v2_context_reaches_the_prompt_within_budget": "El contexto v2 llega al prompt dentro del presupuesto.",
         "prompt_too_long_first_drops_the_context_not_a_table": "Si el prompt es largo, se recorta el contexto antes que una tabla."},
         "tests/test_semantic_rag.py": {
         "hybrid_fuses_both_rankings": "La búsqueda híbrida fusiona los rankings semántico y léxico (RRF).",
         "milvus_failure_falls_back_without_leaking": "Si Milvus/Zilliz falla, se usa el léxico sin filtrar detalles.",
         "retrieved_relations_reach_model_2_but_schema_and_permissions_do_not_change": "Las relaciones recuperadas llegan al generador sin cambiar esquema ni permisos."}}},
    {"n": "04", "slug": "interpretacion_preguntas", "titulo": "Interpretación de preguntas", "tipo": "Unitaria (mocks)",
     "objetivo": "Verificar que el intérprete recibe el conocimiento del RAG en la misma llamada y lo deja trazado, que los "
                 "periodos relativos se resuelven con la fecha de Lima y que el prefiltro bloquea inyecciones, intentos de "
                 "escritura y preguntas fuera del dominio.",
     "conclusion": "La interpretación usa el conocimiento del ERP y el prefiltro detiene las intenciones indebidas antes "
                   "de llegar a los modelos.",
     "funcs": {"tests/test_rag_interpreter.py": {
         "enabled_sends_knowledge_in_the_same_call": "Con el RAG del intérprete activo, el conocimiento viaja en la misma llamada.",
         "pipeline_passes_knowledge_and_traces_it": "El pipeline entrega el conocimiento y lo deja en la traza."},
         "tests/test_prefilter.py": {
         "months_relative_to_lima_reference": "Los meses relativos se calculan con la fecha de referencia de Lima.",
         "relative_expressions": "Expresiones relativas («mes pasado», etc.) se resuelven correctamente.",
         "prompt_injection": "Los intentos de inyección de instrucciones se bloquean.",
         "write_requests": "Las solicitudes de escritura se bloquean.",
         "out_of_domain": "Las preguntas fuera del dominio del ERP se rechazan."}}},
    {"n": "05", "slug": "consultas_compuestas", "titulo": "Consultas compuestas (AI_COMPOSITE=2)", "tipo": "Unitaria (mocks)",
     "objetivo": "Comprobar la mejora de consultas compuestas de la versión final: rangos continuos, comparaciones entre "
                 "periodos, trimestres frente a meses, uniones agrupadas válidas, reparación de pasos y cálculos que no "
                 "inventan valores.",
     "conclusion": "Las consultas compuestas se descomponen en pasos válidos y los cálculos no inventan datos ni combinan "
                   "unidades incompatibles.",
     "funcs": {"tests/test_composite_v2.py": {
         "continuous_ranges": "Los rangos continuos de meses se interpretan como un solo intervalo.",
         "between_with_comparison_is_two_months": "«Entre X e Y» con intención de comparar genera dos periodos.",
         "quarter_against_month_and_last_months_breakdown": "Trimestre frente a mes y desglose de los últimos meses.",
         "grouped_join_passes_the_real_validator": "La unión de resultados agrupados pasa el validador real.",
         "step_that_swaps_the_concept_is_repaired": "Un paso que cambia el concepto pedido se repara."},
         "tests/test_composite.py": {
         "division_by_zero_and_missing_values_are_not_invented": "Divisiones por cero y valores faltantes no se inventan.",
         "incompatible_units_are_not_combined": "No se combinan unidades incompatibles (p. ej., soles con unidades)."}}},
    {"n": "06", "slug": "correccion_semantica_reglas", "titulo": "Corrección semántica y reglas de negocio", "tipo": "Unitaria (mocks)",
     "objetivo": "Verificar las correcciones de la versión final: comprobantes emitidos, empates en rankings, uniones "
                 "externas, ventas realizadas, saldos consolidados con divisionarias, rechazo de pronósticos, proyección "
                 "integral y sumas con relaciones uno a muchos.",
     "conclusion": "Las reglas de negocio y contables corrigen de forma determinista los errores semánticos que la v1.7 "
                   "original cometía.",
     "funcs": {"tests/test_robust.py": {
         "issued_invoices_rule": "Los importes facturados solo cuentan comprobantes emitidos.",
         "ties_rewrite_keeps_all_tied_groups": "En un «top», se conservan todos los empatados.",
         "left_join_condition_goes_in_on_clause": "La condición de un LEFT JOIN va en ON, no en WHERE."},
         "tests/test_definiciones_negocio.py": {
         "realized_sales_replace_a_contradicting_status_filter": "«Ventas realizadas» corrige un filtro de estado contradictorio.",
         "consolidated_balance_includes_divisionarias": "El saldo consolidado de una cuenta incluye sus divisionarias.",
         "forecast_is_declined_without_calling_any_model": "Los pronósticos se rechazan sin llamar a ningún modelo."},
         "tests/test_integral_projection.py": {
         "money_question_drops_identifier_and_count": "Una pregunta de importes no devuelve identificadores ni conteos extra."},
         "tests/test_semantic_repair.py": {
         "sum_of_one_side_after_joining_many": "Se corrige la suma duplicada tras unir con el lado «muchos»."}}},
    {"n": "07", "slug": "integracion_pipeline", "titulo": "Integración del pipeline", "tipo": "Integración (mocks)",
     "objetivo": "Comprobar la integración API → orquestador → ejecutor de solo lectura: exclusión de asientos anulados, "
                 "flujo completo con SQL de XiYanSQL, ausencia de resultados inventados, contrato CT-B, autenticación del "
                 "canal y sesión READ ONLY con identidad verificada.",
     "conclusion": "Los componentes integrados mantienen el contrato con el ERP, solo leen datos con identidad verificada "
                   "y nunca responden con cifras no respaldadas.",
     "funcs": {"tests/test_full_flow.py": {
         "voided_entries_are_excluded_p4": "Los asientos anulados no se suman (P-4).",
         "complete_flow_with_xiyan_real_sql": "Flujo completo con SQL real producido por XiYanSQL.",
         "unsupported_or_unknown_queries_never_invent_results": "Consultas no soportadas nunca inventan resultados."},
         "tests/test_http_api.py": {
         "valid_query_returns_ct_b_response": "Una consulta válida devuelve la respuesta del contrato CT-B.",
         "missing_or_wrong_token_never_reaches_the_orchestrator": "Sin token interno válido no se llega al orquestador."},
         "tests/test_postgres_executor.py": {
         "read_only_session_and_exact_statements": "La sesión es READ ONLY y ejecuta exactamente las sentencias previstas.",
         "real_mode_requires_verified_identity": "Los datos reales exigen identidad verificada."}}},
    {"n": "08", "slug": "e2e_simulado", "titulo": "End-to-End simulado", "tipo": "End-to-End (mocks)",
     "objetivo": "Recorrer el pipeline completo, de la pregunta a la respuesta, con modelos simulados: cifras iguales al "
                 "motor determinista, texto solo con cifras verificadas, historial, intentos de escritura, fallos "
                 "controlados y auditoría sin datos sensibles.",
     "conclusion": "De extremo a extremo, la respuesta solo contiene cifras verificadas y los fallos o ataques terminan "
                   "en respuestas controladas y auditadas.",
     "funcs": {"tests/test_pipeline_e2e.py": {
         "balances_match_deterministic_engine": "Los saldos coinciden con el motor determinista.",
         "text_contains_only_verified_figures": "El texto final solo contiene cifras verificadas.",
         "follow_up_uses_user_history_only": "Las preguntas de seguimiento usan solo el historial del usuario.",
         "write_attempts": "Los intentos de escritura se rechazan.",
         "rejected_sql_never_reaches_the_executor": "Un SQL rechazado nunca llega al ejecutor.",
         "component_failures_are_controlled": "Las fallas de componentes se controlan.",
         "every_request_is_audited_without_sensitive_content": "Cada solicitud se audita sin contenido sensible."}}},
    {"n": "10", "slug": "seguridad", "titulo": "Seguridad", "tipo": "Seguridad (mocks)",
     "objetivo": "Comprobar la defensa en capas: datos sensibles aun si falla el prefiltro, incidentes sin cifras, cabeceras "
                 "Host no confiables, preguntas sensibles sin filtración y barreras que impiden a las propias pruebas "
                 "acceder a red, bases de datos o variables protegidas.",
     "conclusion": "Cada capa contiene los incidentes de forma independiente y las pruebas no pueden tocar servicios reales.",
     "funcs": {"tests/test_pipeline_security.py": {
         "sensitive_message_with_failed_prefilter": "Si el prefiltro falla, un mensaje sensible sigue sin reenviarse.",
         "incident_at_explanation_stage_returns_no_figures": "Un incidente en la explicación no devuelve cifras."},
         "tests/test_http_api.py": {
         "untrusted_host_headers_are_rejected": "Se rechazan cabeceras Host no confiables.",
         "sensitive_question_is_blocked_and_not_leaked": "Una pregunta sensible se bloquea y no se filtra."},
         "tests/test_safety.py": {
         "forbidden_variables_cannot_be_the_source": "Las variables prohibidas (p. ej., credenciales del ERP) no pueden usarse como origen.",
         "module_does_not_import_database_drivers": "El módulo no carga controladores de base de datos."},
         "tests/test_isolation_guards.py": {
         "caught_network_access_still_fails": "Un acceso a red capturado por la prueba sigue haciéndola fallar."}}},
    {"n": "11", "slug": "mcp", "titulo": "MCP de Modelo R (OAuth, claves demo e identidad)", "tipo": "Integración y seguridad (mocks)",
     "venv": "venv-mcp",
     "objetivo": "Verificar el servidor MCP de Modelo R: herramientas de solo lectura y estrictas, identidad que el cliente no "
                 "puede suplantar, límites previos a FastAPI, OAuth de WorkOS con metadatos y audiencia exactos, y claves "
                 "demo independientes y revocables sin reinicio.",
     "conclusion": "El MCP solo atiende a usuarios autenticados y mapeados, con permisos y límites propios, y las claves de "
                   "demostración se pueden revocar al instante.",
     "funcs": {"tests/test_mcp_server.py": {
         "tools_are_read_only_and_strict": "Las herramientas son de solo lectura y rechazan argumentos no declarados.",
         "identity_cannot_be_supplied_by_the_client": "El cliente no puede indicar usuario, rol ni módulos.",
         "rate_limit_stops_before_fastapi": "El límite de consultas actúa antes de llegar a FastAPI."},
         "tests/test_mcp_auth.py": {
         "without_token_401_with_resource_metadata": "Sin token: 401 con los metadatos del recurso OAuth.",
         "unmapped_or_spoofing_users_are_denied": "Usuarios no mapeados o suplantados se rechazan."},
         "tests/test_mcp_public.py": {
         "audience_and_issuer_must_match_exactly": "La audiencia y el emisor OAuth deben coincidir exactamente."},
         "tests/test_mcp_claves_demo.py": {
         "una_clave_no_obtiene_permisos_de_otra": "Una clave demo no obtiene los permisos de otra.",
         "desactivar_y_revocar_surten_efecto_sin_reiniciar": "Desactivar y revocar una clave surte efecto sin reiniciar."}}},
]

SECRET_PATTERNS = [re.compile(p) for p in (
    r"sk-[A-Za-z0-9_-]{20,}", r"postgres(?:ql)?://[^\s'\"]+:[^\s'\"@]{6,}@", r"[a-z0-9-]+\.neon\.tech",
    r"Bearer\s+eyJ[A-Za-z0-9._-]{30,}", r"erpmcp_demo_[A-Za-z0-9_-]{30,}", r"ghp_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}")]


def sanitize(text: str) -> str:
    for p in {str(ROOT), str(ROOT).replace("\\", "/"), str(Path.home()), str(Path.home()).replace("\\", "/")}:
        text = text.replace(p, "<repo>" if "ERP_with_LoRA" in p else "<home>")
    text = re.sub(r"(?i)[a-z]:\\Users\\[^\\\s]+", r"<home>", text)
    text = re.sub(r'hostname="[^"]*"', 'hostname="&lt;equipo&gt;"', text)  # JUnit XML: nombre del equipo
    if platform.node():
        text = text.replace(platform.node(), "<equipo>")
    return re.sub(r"(?i)/c/Users/[^/\s]+|C:/Users/[^/\s]+", "<home>", text)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def locate(path: Path, names: list[str]) -> tuple[dict, dict, ast.Module, str]:
    """node IDs exactos (incluye clase si la hay) y nodos ast de cada función, más el módulo y su texto."""
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    found, nodes = {}, {}
    for top in tree.body:
        scopes = [(None, top)] if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)) else \
            [(top.name, f) for f in top.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))] if isinstance(top, ast.ClassDef) else []
        for cls, fn in scopes:
            short = fn.name.removeprefix("test_")
            if short in names:
                found[short] = f"{path.relative_to(SERVICE).as_posix()}::{cls + '::' if cls else ''}{fn.name}"
                nodes[short] = fn
    missing = [n for n in names if n not in found]
    if missing:
        raise SystemExit(f"{path.name}: funciones no encontradas: {missing}")
    return found, nodes, tree, src


def segment(src: str, node: ast.AST) -> str:
    lines = src.splitlines()
    start = min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno]) - 1
    return "\n".join(lines[start:node.end_lineno])


def helpers(tree: ast.Module, src: str, fns: list[ast.AST]) -> list[tuple[str, str, int]]:
    """Fixtures, auxiliares y constantes del MISMO archivo usados directamente por las funciones seleccionadas."""
    used = set()
    for fn in fns:
        used |= {a.arg for a in fn.args.args}
        used |= {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    out = []
    for top in tree.body:
        name = getattr(top, "name", None)
        if isinstance(top, (ast.Assign, ast.AnnAssign)):
            targets = top.targets if isinstance(top, ast.Assign) else [top.target]
            name = next((t.id for t in targets if isinstance(t, ast.Name)), None)
        if not name or name not in used or name.startswith("test_"):
            continue
        if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)):
            code = segment(src, top)
            n = code.count("\n") + 1
            if n > 120:
                code = "\n".join(code.splitlines()[:120]) + f"\n# … ({n - 120} líneas más; ver el archivo fuente)"
            out.append((name, code, top.lineno))
    return out


def run(cmd: list[str]) -> tuple[int, str, float]:
    env = {**os.environ, "PYTHONPATH": "src;.", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    t = time.perf_counter()
    cmd = [str(SERVICE / cmd[0]), *cmd[1:]]  # Windows no resuelve un ejecutable relativo con cwd
    p = subprocess.run(cmd, cwd=SERVICE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr), time.perf_counter() - t


CSS = """
*{box-sizing:border-box}body{margin:0;background:#fff;color:#1f2328;font:15px/1.55 -apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
main{max-width:1100px;margin:0 auto;padding:32px 28px 56px}h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:34px 0 10px;
padding-bottom:6px;border-bottom:1px solid #d0d7de}h3{font-size:15px;margin:22px 0 6px;font-family:ui-monospace,Consolas,monospace}
.sub{color:#57606a;margin:0 0 18px}.meta{display:grid;grid-template-columns:170px 1fr;gap:4px 14px;font-size:14px}.meta b{color:#57606a;font-weight:600}
.cards{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:18px 0}.card{border:1px solid #d0d7de;border-radius:6px;padding:10px 12px}
.card .v{font-size:22px;font-weight:600}.card .k{font-size:12px;color:#57606a;text-transform:uppercase;letter-spacing:.03em}
.ok{color:#1a7f37}.bad{color:#cf222e}.skip{color:#9a6700}code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:13px}
pre{background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:12px 14px;overflow:auto;white-space:pre;line-height:1.45}
table{border-collapse:collapse;width:100%;font-size:13.5px}th,td{border:1px solid #d0d7de;padding:6px 9px;text-align:left;vertical-align:top}
th{background:#f6f8fa}td.n{text-align:right;white-space:nowrap}.tag{display:inline-block;border:1px solid #d0d7de;border-radius:12px;padding:1px 10px;font-size:12px;color:#57606a}
.note{color:#57606a;font-size:13px}footer{margin-top:40px;color:#57606a;font-size:12px;border-top:1px solid #d0d7de;padding-top:10px}
"""


def e(s: str) -> str:
    return html.escape(s, quote=True)


def find(rel: str) -> Path:
    """Ubicación actual de un archivo de prueba (las pruebas están organizadas en carpetas de tests/)."""
    hits = [p for p in (SERVICE / "tests").rglob(Path(rel).name) if "resultados" not in p.parts]
    if len(hits) != 1:
        raise SystemExit(f"{rel}: se esperaba un único archivo y hay {len(hits)}")
    return hits[0]


def real_secrets() -> list[str]:
    """Valores reales de los .env locales (solo para detectarlos; nunca se imprimen)."""
    vals = []
    for f in (SERVICE / ".env", SERVICE / ".env.mcp", SERVICE / ".env.mcp-claude", ROOT / ".env", ROOT / ".env.local"):
        try:
            for line in f.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if len(v) >= 12 and not v.isdigit() and v.lower() not in ("development", "production"):
                        vals.append(v)
        except OSError:
            pass
    return vals


def personal() -> list[str]:
    return [x for x in {Path.home().name, platform.node()} if x and len(x) >= 4]


def build(g: dict, meta: dict, show: bool = False) -> dict:
    py = PY[g.get("venv", "venv")]
    group_dir = SERVICE / "tests" / f"{g['n']}_{g['slug']}"
    res_dir = group_dir / "resultados"
    selected, sources = [], []
    for rel, funcs in g["funcs"].items():
        ids, nodes, tree, src = locate(find(rel), list(funcs))
        sources.append((ids[next(iter(funcs))].split("::")[0], funcs, ids, nodes, tree, src))
        selected += [ids[f] for f in funcs]
    code, col, _ = run([py, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *selected])
    collected = [l.strip() for l in col.splitlines() if "::" in l and not l.startswith(" ")]
    if code != 0 or not collected:
        raise SystemExit(f"Grupo {g['n']}: --collect-only falló\n{sanitize(col)[-1500:]}")
    with tempfile.TemporaryDirectory() as tmp:  # JUnit sin limpiar: fuera del repositorio
        raw = Path(tmp) / "junit.raw.xml"
        rc, out, wall = run([py, "-m", "pytest", *selected, "-v", "-rA", "--durations=0", "-p", "no:cacheprovider", f"--junitxml={raw}"])
        jx = sanitize(raw.read_text(encoding="utf-8"))
    out = sanitize(out)
    secrets_found = [v for v in real_secrets() for s in (out, jx) if v in s]
    pers = [x for x in personal() for s in (out, jx) if x in s]
    if secrets_found or pers:
        raise SystemExit(f"Grupo {g['n']}: la salida contiene datos reales o personales ({len(secrets_found)} valores, {len(pers)} identificadores); no se escribe nada.")
    warn = sorted({m.group(0)[:12] + "…" for p in SECRET_PATTERNS for s in (out, jx) for m in p.finditer(s)})
    cases = []
    for tc in ET.fromstring(jx).iter("testcase"):
        res = "aprobado"
        for tag, label in (("failure", "fallido"), ("error", "error"), ("skipped", "omitido")):
            if tc.find(tag) is not None:
                res = label
        cases.append({"name": tc.get("name"), "file": (tc.get("classname") or "").replace(".", "/"), "time": float(tc.get("time") or 0), "res": res})
    cnt = {k: sum(c["res"] == k for c in cases) for k in ("aprobado", "fallido", "error", "omitido")}
    summary = next((l for l in reversed(out.splitlines()) if re.search(r"\d+ (passed|failed)", l)), "")
    pytest_cmd = f"cd ai-service; $env:PYTHONPATH='src;.'; .\\{py} -m pytest " + " ".join(selected) + " -v --durations=0"
    gen_cmd = f"python ai-service\\scripts\\pruebas\\generar_reportes.py {g['n']} --mostrar"
    nfun = len(selected)
    status = "ok" if cnt["fallido"] == cnt["error"] == 0 else "bad"
    concl = (f"Resultado: {cnt['aprobado']} de {len(cases)} casos aprobados ({nfun} funciones seleccionadas), "
             f"{cnt['fallido']} fallidos, {cnt['error']} con error y {cnt['omitido']} omitidos. ")
    concl += g["conclusion"] if status == "ok" else "Hay casos fallidos: se muestran tal cual en la salida y en la tabla; no se modificaron las pruebas."
    rows = "".join(f"<tr><td>{i}</td><td><code>{e(c['name'])}</code></td><td><code>{e(c['file'])}</code></td>"
                   f"<td class='{ {'aprobado':'ok','omitido':'skip'}.get(c['res'],'bad') }'>{c['res']}</td><td class='n'>{c['time']:.3f} s</td></tr>"
                   for i, c in enumerate(cases, 1))
    blocks = []
    for rel, funcs, ids, nodes, tree, src in sources:
        blocks.append(f"<h2>Código: <code>ai-service/{e(rel)}</code></h2>")
        for f, expl in funcs.items():
            nparam = sum(1 for c in collected if c.split("[")[0] == ids[f])
            blocks.append(f"<h3>{e(ids[f].split('::', 1)[1])}</h3><p>{e(expl)} <span class='tag'>línea {nodes[f].lineno} · "
                          f"{nparam} caso{'s' if nparam != 1 else ''} ejecutado{'s' if nparam != 1 else ''}</span></p>"
                          f"<pre>{e(segment(src, nodes[f]))}</pre>")
        aux = helpers(tree, src, list(nodes.values()))
        if aux:
            blocks.append("<p class='note'>Fixtures, auxiliares y datos del mismo archivo que usan estas funciones:</p>")
            blocks += [f"<h3>{e(n)} <span class='tag'>línea {ln}</span></h3><pre>{e(c)}</pre>" for n, c, ln in aux]
    files_html = "<br>".join(f"<code>ai-service/{e(s[0])}</code>" for s in sources)
    html_name = f"{g['n']}_{g['slug']}.html"
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{g['n']} · {e(g['titulo'])} — Pruebas de Modelo R</title><style>{CSS}</style></head><body><main>
<p class="sub">Pruebas de Modelo R · Grupo {g['n']}</p><h1>{e(g['titulo'])}</h1>
<div class="meta"><b>Tipo de prueba</b><span>{e(g['tipo'])}</span><b>Entorno</b><span>{e(MOCKS)}</span>
<b>Ubicación de las pruebas</b><span>{files_html}</span>
<b>Fecha de ejecución</b><span>{meta['fecha']}</span><b>Versión evaluada</b><span>{e(meta['version'])}</span>
<b>Entorno de ejecución</b><span>{e(meta['plataforma'])} · Python {platform.python_version()} · intérprete <code>{e(py)}</code></span></div>
<div class="cards"><div class="card"><div class="v">{nfun}</div><div class="k">Funciones</div></div>
<div class="card"><div class="v">{len(cases)}</div><div class="k">Casos ejecutados</div></div>
<div class="card"><div class="v ok">{cnt['aprobado']}</div><div class="k">Aprobados</div></div>
<div class="card"><div class="v {'bad' if cnt['fallido'] + cnt['error'] else ''}">{cnt['fallido'] + cnt['error']}</div><div class="k">Fallidos / error</div></div>
<div class="card"><div class="v {'skip' if cnt['omitido'] else ''}">{cnt['omitido']}</div><div class="k">Omitidos</div></div>
<div class="card"><div class="v">{wall:.1f} s</div><div class="k">Duración total</div></div></div>
<h2>Objetivo</h2><p>{e(g['objetivo'])}</p>
<h2>Comandos (PowerShell, desde la raíz del repositorio)</h2>
<p class="note">Ejecutar el grupo, mostrar la salida y regenerar este reporte:</p><pre>{e(gen_cmd)}</pre>
<p class="note">Ejecutar solo pytest con los node IDs exactos de las funciones seleccionadas:</p><pre>{e(pytest_cmd)}</pre>
<p class="note">Funciones seleccionadas ≠ casos ejecutados: una función parametrizada se ejecuta una vez por cada conjunto de parámetros.
Verificado antes con <code>pytest --collect-only</code>: {len(collected)} casos recogidos.</p>
<h2>Resultados individuales</h2><table><tr><th>#</th><th>Caso</th><th>Módulo</th><th>Resultado</th><th>Duración</th></tr>{rows}</table>
<p class="note">Resumen de pytest: <code>{e(summary.strip('= '))}</code></p>
{''.join(blocks)}
<h2>Salida real de la terminal</h2><pre>{e(out)}</pre>
<h2>Conclusión</h2><p class="{status}">{e(concl)}</p>
<footer>Generado automáticamente por <code>ai-service/scripts/pruebas/generar_reportes.py</code> a partir de la ejecución real de pytest.
Evidencias en <code>ai-service/tests/{g['n']}_{g['slug']}/resultados/</code>: salida_terminal.txt, junit.xml y metadatos.json. Rutas locales sustituidas por &lt;repo&gt;.</footer>
</main></body></html>"""
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / html_name).write_text(doc, encoding="utf-8")
    (res_dir / "salida_terminal.txt").write_text(out, encoding="utf-8")
    (res_dir / "junit.xml").write_text(jx, encoding="utf-8")
    data = {"grupo": g["n"], "slug": g["slug"], "titulo": g["titulo"], "tipo": g["tipo"], "origen": "pytest (mocks)",
            "fecha": meta["fecha"], "version": meta["version"], "interprete": py, "archivos": [s[0] for s in sources],
            "node_ids": selected, "funciones": nfun, "casos": len(cases), "aprobados": cnt["aprobado"],
            "fallidos": cnt["fallido"], "errores": cnt["error"], "omitidos": cnt["omitido"], "duracion_s": round(wall, 2),
            "codigo_salida_pytest": rc, "comando_pytest": pytest_cmd, "comando_regenerar": gen_cmd, "html": html_name}
    (res_dir / "metadatos.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    if show:
        print(out)
    return {**data, "avisos": warn}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show = "--mostrar" in sys.argv
    dirty = git("status", "--porcelain", "--", "ai-service/src", "ai-service/tests")
    meta = {"fecha": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z"),
            "version": f"rama {git('rev-parse', '--abbrev-ref', 'HEAD')} · commit base {git('rev-parse', '--short', 'HEAD')}"
                       + (" · con cambios locales sin commit en ai-service" if dirty else ""),
            "plataforma": f"{platform.system()} {platform.release()}"}
    worst = 0
    for g in GROUPS:
        if args and g["n"] not in args:
            continue
        r = build(g, meta, show)
        worst = max(worst, r["codigo_salida_pytest"])
        print(f"{r['html']:42} casos={r['casos']:3} ok={r['aprobados']:3} fallidos={r['fallidos'] + r['errores']} "
              f"omitidos={r['omitidos']} {r['duracion_s']}s avisos={r['avisos'] or 'ninguno'}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
