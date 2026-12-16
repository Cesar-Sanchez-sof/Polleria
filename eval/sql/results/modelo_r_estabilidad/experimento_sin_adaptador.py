"""Experimento de ablación (solo evaluación): Modelo R con XiYanSQL SIN el adaptador QLoRA v1.7, en los 350 casos.

Comparación justa con la corrida ``control`` de la evaluación de estabilidad; lo único que cambia es el generador SQL:
- mismas interpretaciones: reproducción ESTRICTA de ``corrida_1/llm_grabado.jsonl`` (ninguna llamada a OpenAI);
- misma réplica congelada (127.0.0.1:5455, solo lectura), perfil ``final``, Gold, evaluador, VES/R-VES y TS;
- mismo modelo base, cuantización NF4, tokenizador, plantilla y decodificación greedy; sin pesos QLoRA
  (``iniciar_xiyan.ps1 -Adaptador sin_adaptador`` → ``xiyansql_base_sin_adaptador``).

Uso:  .venv\\Scripts\\python.exe ..\\eval\\sql\\results\\modelo_r_estabilidad\\experimento_sin_adaptador.py [ejecutar|comparar|rehacer]
Salida: sin_adaptador/ (archivos locales, no versionados) y sin_adaptador/comparacion_vs_control.json
"""
from __future__ import annotations

import json, math, subprocess, sys, time

import orquestar as o

NOMBRE = "sin_adaptador"
BASE = "xiyansql_base_sin_adaptador"


# Las entradas de A (las mismas del control) quedaron repartidas entre el repositorio y el archivo personal tras la
# limpieza; se toma cada una de donde esté y se verifica que coincide byte a byte con la copia del control.
ARCHIVO_A = o.ROOT.parent / "ERP_archivo_personal/eval/sql/results/modelo_r_comparacion_robust/A"
ENTRADAS = ("gold_350.json", "benchmark_congelado.json", "benchmark_manifest.json", "casos_350_entrada.json",
            "ts/ts_suite.json", "ts/replica_neon.json", "ts/benchmark_congelado.json", "ts/ts_suite.sha256")


def _sha(p):
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()


def preparar():
    d = o.HERE / NOMBRE
    (d / "ts").mkdir(parents=True, exist_ok=True)
    for rel in ENTRADAS:
        origen = next((b / rel for b in (o.SRC, ARCHIVO_A) if (b / rel).exists()), None)
        if origen is None:
            raise SystemExit(f"falta la entrada {rel}")
        control = o.HERE / "control" / rel
        if control.exists() and _sha(control) != _sha(origen):
            raise SystemExit(f"{rel}: distinta de la copia del control")
        o.shutil.copy2(origen, d / rel)
    return d


def iniciar():
    o.wsl(f"cd '{o.CONGELADA}' && ~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py iniciar")
    o.log("PostgreSQL congelado iniciado (127.0.0.1:5455)")
    log = o.HERE / "xiyan_sin_adaptador.log"
    inicio = log.stat().st_size if log.exists() else 0  # el registro se acumula: solo cuenta lo de este arranque
    subprocess.Popen(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(o.SVC / "scripts/perf/iniciar_xiyan.ps1"),
                      "-Adaptador", "sin_adaptador", "-Warmup", "-QueueWait", "10"], cwd=o.SVC, stdout=open(log, "a"),
                     stderr=subprocess.STDOUT)
    for _ in range(120):
        time.sleep(5)
        texto = log.read_bytes()[inicio:].decode("utf-8", errors="replace") if log.exists() else ""
        if "[MODEL] WARMUP" in texto:
            break
    else:
        o.log("XiYanSQL (sin adaptador) no arranco"); raise SystemExit(2)
    if f"adaptador={BASE}" not in texto:
        o.log("XiYanSQL no informa el modelo base sin adaptador"); raise SystemExit(2)
    o.log("XiYanSQL listo (modelo base SIN QLoRA)")


def ejecutar() -> int:
    o.log(f"=== experimento {NOMBRE}: XiYanSQL sin adaptador, interpretaciones de corrida_1 (estricto) ===")
    if (o.HERE / NOMBRE / "resultados_350.jsonl").exists():
        o.log(f"{NOMBRE}: ya existen resultados; se reanuda (el ejecutor omite los casos hechos)")
    preparar()
    iniciar()
    try:
        st = o.run(NOMBRE, o.HERE / NOMBRE / "casos_350_entrada.json",
                   ["-Reproducir", str(o.HERE / "corrida_1" / "llm_grabado.jsonl"), "-Adaptador", BASE])
        if st in ("completa", "incompleta"):
            o.metrics(NOMBRE)
        nuevas = o.HERE / NOMBRE / "llm_nuevas_no_esperadas.jsonl"
        o.log(f"{NOMBRE}: {st}; interpretaciones no grabadas = {'SI' if nuevas.exists() else 'ninguna'}")
    finally:
        o.stop_services()
    return comparar()


def _ex(caso):
    return int(caso["estado_comparacion"] == "CORRECTO")


def _rep(caso_ts):
    return int(next((x["ok"] for x in caso_ts.get("detalle", []) if x["origen"] == "replica_benchmark"), False))


def _mcnemar(b: int, c: int) -> float:
    """p exacto bilateral (binomial con p = 0,5 sobre los casos discordantes)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def comparar() -> int:
    datos = {}
    for nombre in ("control", NOMBRE):
        d = o.HERE / nombre
        comp = json.loads((d / "comparacion_350.json").read_text(encoding="utf-8"))
        ts = json.loads((d / "metricas_ts.json").read_text(encoding="utf-8"))
        ves = json.loads((d / "metricas_ves.json").read_text(encoding="utf-8"))
        conf = json.loads((d / "configuracion_ejecucion.json").read_text(encoding="utf-8"))
        res = {r["id"]: r for r in o.load(d / "resultados_350.jsonl").values()}
        tsc = {c["id"]: c for c in ts["casos"]}
        datos[nombre] = {
            "casos": {c["id"]: {"EX_oficial": _ex(c), "EX_replica": _rep(tsc[c["id"]]), "TS": int(tsc[c["id"]]["estado"] == "PASA"),
                                "ruta": res.get(c["id"], {}).get("ruta")} for c in comp["casos"]},
            "VES": ves["VES"], "R_VES": ves["R_VES"], "adaptador": conf.get("adaptador_configurado"),
        }
    a, b = datos["control"], datos[NOMBRE]
    ids = sorted(a["casos"])
    assert ids == sorted(b["casos"]) and len(ids) == 350, "los dos conjuntos deben tener los mismos 350 casos"
    salida = {"control": {"adaptador": a["adaptador"]}, NOMBRE: {"adaptador": b["adaptador"]}, "metricas": {}}
    for m in ("EX_oficial", "EX_replica", "TS"):
        solo_qlora = [i for i in ids if a["casos"][i][m] and not b["casos"][i][m]]
        solo_base = [i for i in ids if b["casos"][i][m] and not a["casos"][i][m]]
        pa, pb = (100 * sum(x["casos"][i][m] for i in ids) / len(ids) for x in (a, b))
        salida["metricas"][m] = {"control_qlora_v17": round(pa, 2), "sin_adaptador": round(pb, 2),
                                 "diferencia_pp": round(pa - pb, 2), "solo_acierta_qlora": len(solo_qlora),
                                 "solo_acierta_base": len(solo_base), "mcnemar_p_exacto": float(f"{_mcnemar(len(solo_qlora), len(solo_base)):.3g}")}
    for m in ("VES", "R_VES"):
        salida["metricas"][m] = {"control_qlora_v17": a[m], "sin_adaptador": b[m], "diferencia": round(a[m] - b[m], 3)}
    rutas = {}
    for i in ids:
        r = a["casos"][i]["ruta"] or "?"
        x = rutas.setdefault(r, {"casos": 0, "ex_qlora": 0, "ex_base": 0})
        x["casos"] += 1; x["ex_qlora"] += a["casos"][i]["EX_oficial"]; x["ex_base"] += b["casos"][i]["EX_oficial"]
    salida["ex_oficial_por_ruta"] = rutas
    (o.HERE / NOMBRE / "comparacion_vs_control.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(salida["metricas"], ensure_ascii=False, indent=1))
    return 0


def rehacer() -> int:
    """Repite SOLO los casos sin HTTP 200 (p. ej. SQLGEN_TIMEOUT durante un corte de luz que dejó la GPU en batería):
    guarda sus registros fallidos en rehechos_fallidos.jsonl, los quita de resultados_350.jsonl y reanuda la corrida
    (el ejecutor solo hace los casos que faltan); después recalcula métricas y comparación."""
    res = o.HERE / NOMBRE / "resultados_350.jsonl"
    filas = [json.loads(x) for x in res.read_text(encoding="utf-8").splitlines() if x.strip()]
    fallidos = [r for r in filas if r.get("http") != 200]
    if not fallidos:
        o.log(f"{NOMBRE}: no hay casos sin HTTP 200"); return comparar()
    with (o.HERE / NOMBRE / "rehechos_fallidos.jsonl").open("a", encoding="utf-8") as fh:
        for r in fallidos:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    res.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in filas if r.get("http") == 200), encoding="utf-8")
    o.log(f"{NOMBRE}: se repiten {[r['id'] for r in fallidos]} (sin HTTP 200)")
    return ejecutar()


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "ejecutar"
    sys.exit({"comparar": comparar, "rehacer": rehacer}.get(accion, ejecutar)())
