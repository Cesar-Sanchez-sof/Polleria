"""Exporta, para publicación, los resultados por caso de Modelo R (asistente híbrido) en las 7 corridas de estabilidad
del benchmark congelado de 350 y en la corrida de control.

    python ai-service/scripts/eval/exportar_modelo_r_por_caso.py
    python ai-service/scripts/eval/exportar_modelo_r_por_caso.py --verificar   # solo comprueba que lo publicado coincide
    python ai-service/scripts/eval/exportar_modelo_r_por_caso.py --recalcular  # recalcula las cifras desde los CSV

Solo lee los archivos locales de ``eval/sql/results/modelo_r_estabilidad/<corrida>/`` (ignorados por Git porque
contienen filas de la base, trazas y grabaciones del intérprete) y escribe en
``eval/sql/results/publicado/modelo_r_350_estabilidad/`` una versión sin datos de la base:

- ``por_caso_y_corrida.csv``: una fila por caso y corrida: ruta del pipeline, estado, EX oficial (frente al Gold
  ejecutado en Neon), EX sobre la réplica congelada, TS, aporte a VES y R-VES, categoría del fallo, SQL generado por
  XiYanSQL + QLoRA v1.7, SQL validado y latencias.
- ``matriz_ex_oficial.csv``, ``matriz_ex_replica.csv``, ``matriz_ts.csv``: una fila por caso, con el resultado (1/0)
  de cada corrida y cuántas de las 7 corridas acertó.
- ``resumen.json``: métricas por corrida, media y desviación estándar, estabilidad por pregunta, configuración de cada
  corrida, parámetros de decodificación y semillas, y hashes SHA-256 de las fuentes.

No se publican filas devueltas por PostgreSQL, respuestas en texto, grabaciones de OpenAI, tiempos brutos ni rutas
locales. Las métricas se toman tal como las calcularon en su momento ``comparar`` (EX), ``ves_erp.py`` (VES y R-VES)
y ``ts_erp.py`` (TS y EX sobre la réplica), lanzados por ``modelo_r_estabilidad/metricas_wsl.sh``.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
FUENTE = RAIZ / "eval/sql/results/modelo_r_estabilidad"
DESTINO = RAIZ / "eval/sql/results/publicado/modelo_r_350_estabilidad"
CORRIDAS = [f"corrida_{i}" for i in range(1, 8)]
TODAS = CORRIDAS + ["control"]
BENCHMARK = RAIZ / "test/agents/text-to-sql/benchmark_cases_350.json"
ARCHIVOS = ("comparacion_350.json", "resultados_350.jsonl", "metricas_ves.json", "metricas_ts.json",
            "configuracion_ejecucion.json")
METRICAS = ("EX_oficial", "EX_replica", "VES", "R_VES", "TS")
CONFIGURACION = ("Configuración de las 7 corridas (1-12-2026): perfil 'final' de ai-service/scripts/perf/perfiles_modelo_r.json (commit 9dd6129, del 30-11) = consolidada + reglas semánticas del 29-11 (AI_ROBUST=claves,estados,sin_movimientos,metricas,empates) + 'definiciones' del 30-11 (pedidos,inventario,jerarquia,periodos,pronosticos). No es la configuración B del 29-11 (sin definiciones; EX 82,29 % en una corrida).")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def leer_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def leer_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def categoria(explicacion: str | None, estado: str) -> str:
    """Categoría del resultado sin cifras: la parte inicial de la explicación del comparador."""
    if estado == "CORRECTO" and not explicacion:
        return ""
    return (explicacion or estado).split(";")[0].strip()


def cargar(corrida: str) -> dict:
    d = FUENTE / corrida
    faltan = [n for n in ARCHIVOS if not (d / n).exists()]
    if faltan:
        raise SystemExit(f"{corrida}: faltan {faltan} (son archivos locales de la evaluación de estabilidad)")
    ts = leer_json(d / "metricas_ts.json")
    ves = leer_json(d / "metricas_ves.json")
    return {
        "comp": leer_json(d / "comparacion_350.json"),
        "res": {r["id"]: r for r in leer_jsonl(d / "resultados_350.jsonl")},
        "ves": ves, "ves_casos": {c["id"]: c for c in ves["casos"]},
        "ts": ts, "ts_casos": {c["id"]: c for c in ts["casos"]},
        "conf": leer_json(d / "configuracion_ejecucion.json"),
        "fuentes": {f"{corrida}/{n}": sha256(d / n) for n in ARCHIVOS},
    }


def ex_replica(caso_ts: dict) -> int:
    """Igual que analizar_estabilidad.py: la instancia 'replica_benchmark' de la suite TS."""
    return int(next((x["ok"] for x in caso_ts.get("detalle", []) if x["origen"] == "replica_benchmark"), False))


def estadisticas(valores: list[float]) -> dict:
    return {"media": round(statistics.mean(valores), 3), "de_muestral": round(statistics.stdev(valores), 3),
            "min": min(valores), "max": max(valores)}


def a_csv(filas: list[dict], campos: list[str]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    return buf.getvalue()


def construir() -> dict[str, str]:
    filas, fuentes, por_corrida, configuracion = [], {}, {}, {}
    matrices = {m: {} for m in ("EX_oficial", "EX_replica", "TS")}
    sql_por_caso: dict[str, set] = {}
    params_ts = protocolo_ves = None
    for corrida in TODAS:
        c = cargar(corrida)
        fuentes.update(c["fuentes"])
        casos = c["comp"]["casos"]
        assert len(casos) == 350 and len(c["ts_casos"]) == 350 and len(c["ves_casos"]) == 350, corrida
        for caso in casos:
            cid = caso["id"]
            r, t, v = c["res"][cid], c["ts_casos"][cid], c["ves_casos"][cid]
            valores = {"EX_oficial": int(caso["estado_comparacion"] == "CORRECTO"), "EX_replica": ex_replica(t),
                       "TS": int(t["estado"] == "PASA")}
            for m, x in valores.items():
                matrices[m].setdefault(cid, {"id": cid, "modulo": caso["modulo"], "dificultad": caso["dificultad"]})[corrida] = x
            if corrida in CORRIDAS:
                sql_por_caso.setdefault(cid, set()).add(r.get("sql_validado") or "")
            filas.append({
                "corrida": corrida, "id": cid, "modulo": caso["modulo"], "dificultad": caso["dificultad"],
                "pregunta": caso["pregunta"], "ruta": r.get("ruta") or "", "estado_modelo_r": r.get("estado") or "",
                "http": r.get("http"), "estado_comparacion": caso["estado_comparacion"],
                "ex_oficial": valores["EX_oficial"], "ex_replica": valores["EX_replica"], "ts": valores["TS"],
                "ts_estado": t["estado"], "ts_instancias": f"{t.get('instancias_superadas', 0)}/{t.get('instancias_validas', 0)}",
                "ves_aporte": round(v.get("aporte_ves", 0.0), 6), "rves_aporte": round(v.get("aporte_rves", 0.0), 6),
                "time_ratio": round(v.get("time_ratio", 0.0), 6),
                "categoria": categoria(caso.get("explicacion"), caso["estado_comparacion"]),
                "motivos_rechazo": "|".join(m if isinstance(m, str) else json.dumps(m, ensure_ascii=False)
                                            for m in r.get("motivos_rechazo") or []),
                "reintento": int(bool(r.get("reintento"))),
                "sql_generado": r.get("sql_generado") or "", "sql_validado": r.get("sql_validado") or "",
                "duracion_servidor_ms": r.get("duracion_servidor_ms"), "latencia_modelo_ms": r.get("latencia_modelo_ms"),
            })
        n = len(casos)
        por_corrida[corrida] = {
            "EX_oficial": round(100 * sum(matrices["EX_oficial"][i][corrida] for i in matrices["EX_oficial"]) / n, 2),
            "EX_replica": round(100 * sum(matrices["EX_replica"][i][corrida] for i in matrices["EX_replica"]) / n, 2),
            "VES": c["ves"]["VES"], "R_VES": c["ves"]["R_VES"], "TS": round(100 * c["ts"]["TS_sobre_total"], 2),
            "estados_comparacion": {k: v for k, v in c["comp"]["resumen"].items()
                                    if k in ("CORRECTO", "INCORRECTO", "ERROR", "NO_COMPARABLE")},
        }
        conf = c["conf"]
        configuracion[corrida] = {
            "adaptador": conf.get("adaptador_configurado"), "interprete": conf.get("llm"), "rag": conf.get("rag_mode"),
            "cache": conf.get("perf_cache"),
            "base_de_datos": {k: (conf.get("bd_inicio") or {}).get(k)
                              for k in ("database", "transaction_read_only", "server_version")},
            "inicio": (conf.get("bd_inicio") or {}).get("now"), "fin": (conf.get("bd_fin") or {}).get("now"),
        }
        params_ts = params_ts or {"parametros": c["ts"]["parametros"], "suite_sha256": c["ts"]["suite_sha256"]}
        protocolo_ves = protocolo_ves or c["ves"]["protocolo"]
        if corrida == "corrida_1":
            versiones = c["res"][casos[0]["id"]].get("versiones") or {}
            referencia = c["comp"]["referencia"]
    por_pregunta = {}
    for m, mat in matrices.items():
        for fila in mat.values():
            fila["aciertos_7"] = sum(fila[x] for x in CORRIDAS)
        conteos = [f["aciertos_7"] for f in mat.values()]
        por_pregunta[m] = {"siempre_correctas": conteos.count(7), "siempre_incorrectas": conteos.count(0),
                           "variables": sum(0 < x < 7 for x in conteos),
                           "control_igual_a_corrida_1": sum(f["control"] == f["corrida_1"] for f in mat.values())}
    resumen = {
        "descripcion": "Modelo R (asistente híbrido: intérprete OpenAI con RAG + planificador determinista + XiYanSQL "
                       "QLoRA v1.7 + reparaciones y validador SQL) sobre el benchmark congelado de 350 casos: 7 corridas "
                       "independientes y una corrida de control que reproduce las interpretaciones grabadas de la corrida 1.",
        "metricas": {
            "EX_oficial": "filas de Modelo R frente a las del SQL Gold ejecutado en Neon (solo lectura)",
            "EX_replica": "igual, sobre la réplica congelada de PostgreSQL 16 (instancia 'replica_benchmark' de la suite TS)",
            "VES_R_VES": "VES de BIRD y R-VES de mini_dev adaptados a PostgreSQL; protocolo en 'protocolo_VES'",
            "TS": "adaptación a PostgreSQL de la test-suite accuracy (Zhong et al., 2020); no es la TS oficial de Spider",
        },
        "configuracion_evaluada": CONFIGURACION,
        "corridas": por_corrida,
        "estadisticas_7_corridas": {m: estadisticas([por_corrida[c][m] for c in CORRIDAS]) for m in METRICAS},
        "por_pregunta_7_corridas": por_pregunta,
        "sql_validado_identico_7_corridas": sum(len(v) == 1 for v in sql_por_caso.values()),
        "configuracion_por_corrida": configuracion,
        "versiones_pipeline": versiones,
        "decodificacion_y_semillas": {
            "xiyansql_qlora_v17": "voraz: do_sample=False, num_beams=1, max_new_tokens=256; sin muestreo (la temperatura "
                                  "no se aplica y no hay semilla que fijar)",
            "interprete_openai": "Responses API, salida JSON estricta, reasoning effort 'low'; no se envía temperatura ni "
                                 "semilla, por eso el benchmark se repitió 7 veces y se añadió un control con las "
                                 "interpretaciones grabadas",
            "explicacion": "sustituida por texto determinista durante la evaluación",
            "TS": params_ts,
            "protocolo_VES": protocolo_ves,
        },
        "referencia_gold": {k: referencia.get(k) for k in ("commit", "ejecutado", "sha256_crlf_benchmark")},
        "benchmark_sha256": sha256(BENCHMARK),
        "fuentes_sha256": fuentes,
    }
    campos = list(filas[0])
    archivos = {"por_caso_y_corrida.csv": a_csv(filas, campos)}
    campos_m = ["id", "modulo", "dificultad", *CORRIDAS, "aciertos_7", "control"]
    for m, nombre in (("EX_oficial", "matriz_ex_oficial.csv"), ("EX_replica", "matriz_ex_replica.csv"),
                      ("TS", "matriz_ts.csv")):
        archivos[nombre] = a_csv(sorted(matrices[m].values(), key=lambda f: f["id"]), campos_m)
    archivos["resumen.json"] = json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"
    return archivos


def recalcular_publicado() -> int:
    """Recalcula EX, TS, VES y R-VES por corrida y la estabilidad por pregunta usando solo los CSV publicados, y los
    compara con resumen.json. No necesita los archivos locales: sirve para que un tercero compruebe las cifras."""
    resumen = leer_json(DESTINO / "resumen.json")
    filas = list(csv.DictReader((DESTINO / "por_caso_y_corrida.csv").open(encoding="utf-8")))
    errores = []
    for corrida in TODAS:
        fs = [f for f in filas if f["corrida"] == corrida]
        calc = {"EX_oficial": round(100 * sum(int(f["ex_oficial"]) for f in fs) / len(fs), 2),
                "EX_replica": round(100 * sum(int(f["ex_replica"]) for f in fs) / len(fs), 2),
                "TS": round(100 * sum(int(f["ts"]) for f in fs) / len(fs), 2),
                "VES": round(100 * sum(float(f["ves_aporte"]) for f in fs) / len(fs), 2),
                "R_VES": round(100 * sum(float(f["rves_aporte"]) for f in fs) / len(fs), 2)}
        for m, v in calc.items():
            if abs(v - resumen["corridas"][corrida][m]) > 0.011:
                errores.append(f"{corrida} {m}: {v} != {resumen['corridas'][corrida][m]}")
        print(corrida, calc)
    for m, nombre in (("EX_oficial", "matriz_ex_oficial.csv"), ("EX_replica", "matriz_ex_replica.csv"),
                      ("TS", "matriz_ts.csv")):
        conteos = [int(f["aciertos_7"]) for f in csv.DictReader((DESTINO / nombre).open(encoding="utf-8"))]
        calc = {"siempre_correctas": conteos.count(7), "siempre_incorrectas": conteos.count(0),
                "variables": sum(0 < x < 7 for x in conteos)}
        esperado = {k: resumen["por_pregunta_7_corridas"][m][k] for k in calc}
        if calc != esperado:
            errores.append(f"{m} por pregunta: {calc} != {esperado}")
    for m in METRICAS:
        print(m, estadisticas([resumen["corridas"][c][m] for c in CORRIDAS]))
    print("Coincide con resumen.json" if not errores else "\n".join(errores))
    return 1 if errores else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true", help="no escribe; falla si lo publicado no coincide")
    ap.add_argument("--recalcular", action="store_true",
                    help="recalcula las cifras desde los CSV publicados (no necesita los archivos locales)")
    args = ap.parse_args()
    if args.recalcular:
        return recalcular_publicado()
    archivos = construir()
    if args.verificar:
        distintos = [n for n, t in archivos.items()
                     if not (DESTINO / n).exists() or (DESTINO / n).read_text(encoding="utf-8") != t]
        print("Coincide" if not distintos else f"Distintos: {distintos}")
        return 1 if distintos else 0
    DESTINO.mkdir(parents=True, exist_ok=True)
    for viejo in [*DESTINO.glob("*.csv"), *DESTINO.glob("*.json")]:  # salidas antiguas; el README se conserva
        if viejo.name not in archivos:
            viejo.unlink()
    for n, t in archivos.items():
        (DESTINO / n).write_text(t, encoding="utf-8", newline="\n")
    r = json.loads(archivos["resumen.json"])
    print(json.dumps({"estadisticas_7_corridas": r["estadisticas_7_corridas"],
                      "por_pregunta": r["por_pregunta_7_corridas"],
                      "sql_identico": r["sql_validado_identico_7_corridas"]}, ensure_ascii=False, indent=1))
    print("->", DESTINO.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
