"""Orquestador de la evaluacion de estabilidad (solo evaluacion). Ejecuta en orden:
servicios (PostgreSQL congelado + XiYanSQL) -> prueba de humo (explicacion real frente a determinista, mismas
interpretaciones) -> corridas 1..5 en vivo (la 1 graba interpretaciones) -> control (reproduccion estricta de la 1)
-> EX oficial, VES/R-VES, TS y EX sobre la replica por corrida -> analisis -> apagado. Registro: orquestacion.log
"""
from __future__ import annotations

import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SVC = ROOT / "ai-service"
SRC = ROOT / "eval/sql/results/modelo_r_comparacion_robust/A"
PY = str(SVC / ".venv/Scripts/python.exe")
LOG = HERE / "orquestacion.log"
CONGELADA = "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/eval/sql/results/modelo_r_comparacion_robust"
WSL_DIR = "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/eval/sql/results/modelo_r_estabilidad"


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def sh(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        log(f"FALLO {cmd[:3]} rc={r.returncode} {r.stdout[-400:]} {r.stderr[-400:]}")
        raise SystemExit(2)
    return r


def wsl(script, check=True):
    return sh(["wsl.exe", "-e", "bash", "-lc", script], check=check)


def xiyan_ready():
    f = HERE / "xiyan.log"
    return f.exists() and "WARMUP" in f.read_text(encoding="utf-8", errors="replace")


def start_services():
    wsl(f"cd '{CONGELADA}' && ~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py iniciar")
    log("PostgreSQL congelado iniciado (127.0.0.1:5455)")
    subprocess.Popen(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(SVC / "scripts/perf/iniciar_xiyan.ps1"),
                      "-Warmup", "-QueueWait", "10"], cwd=SVC, stdout=open(HERE / "xiyan.log", "a"), stderr=subprocess.STDOUT)
    for _ in range(120):
        time.sleep(5)
        if xiyan_ready():
            break
    else:
        log("XiYanSQL no arranco"); raise SystemExit(2)
    log("XiYanSQL listo (QLoRA v1.7)")


def stop_services():
    r = wsl("ps -eo pid,args | grep '[i]nference_server.main' | awk '{print $1}'", check=False)
    for pid in r.stdout.split():
        wsl(f"kill -TERM {pid}", check=False)
        log(f"XiYanSQL detenido (pid {pid})")
    wsl(f"cd '{CONGELADA}' && ~/erp_eval_pg/venv/bin/python preparar_replica_congelada.py detener", check=False)
    log("PostgreSQL congelado detenido")


def prepare(name):
    d = HERE / name
    (d / "ts").mkdir(parents=True, exist_ok=True)
    for f in ("gold_350.json", "benchmark_congelado.json", "benchmark_manifest.json", "casos_350_entrada.json"):
        shutil.copy2(SRC / f, d / f)
    for f in ("ts_suite.json", "replica_neon.json", "benchmark_congelado.json", "ts_suite.sha256"):
        shutil.copy2(SRC / "ts" / f, d / "ts" / f)
    return d


def run(name, entrada, extra=()):
    d = HERE / name
    if not (d / "gold_350.json").exists():
        prepare(name)
    for attempt in range(3):  # reanudacion ante caidas transitorias (el ejecutor omite los casos ya hechos)
        r = sh(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "ejecutar_corrida.ps1"), "-Corrida", name,
                "-Entrada", str(entrada), *extra], check=False)
        with (d / "consola.log").open("a", encoding="utf-8") as fh:
            fh.write(r.stdout[-20000:] + r.stderr[-4000:])
        if r.returncode == 5:
            log(f"{name}: CORTE DE PRESUPUESTO"); return "presupuesto"
        if r.returncode == 4:
            log(f"{name}: caida transitoria, reanudando (intento {attempt + 2})"); continue
        if r.returncode != 0:
            log(f"{name}: fallo rc={r.returncode} {r.stdout[-300:]}"); return "fallo"
        break
    res = d / "resultados_350.jsonl"
    n = sum(1 for l in res.read_text(encoding="utf-8").splitlines() if l.strip()) if res.exists() else 0
    log(f"{name}: {n} casos")
    return "completa" if (n == 350 or name.startswith("humo")) else "incompleta"


def metrics(name):
    d = HERE / name
    sh([PY, "scripts/eval/comparar_modelo_r_60.py", "--resultados", str(d / "resultados_350.jsonl"), "--salida",
        str(d / "comparacion_350.json"), "--ref", "245c50ad", "--anotaciones", "ninguna", "--referencia", str(d / "gold_350.json")],
       cwd=SVC)
    wsl(f"bash '{WSL_DIR}/metricas_wsl.sh' '{WSL_DIR}/{name}'")
    log(f"{name}: metricas calculadas")


def load(path):
    return {json.loads(l)["id"]: json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()}


def smoke():
    casos = json.loads((SRC / "casos_350_entrada.json").read_text(encoding="utf-8"))
    routes = {i: r.get("ruta") for i, r in load(SRC.parent / "B/resultados_350.jsonl").items()}
    pick = []
    for want, k in (("entrenada", 2), ("ampliada", 2), ("metrica", 1), ("saldo", 1)):
        pick += [c for c in casos["casos"] if routes.get(c["id"]) == want][:k]
    entrada = HERE / "casos_humo.json"
    entrada.write_text(json.dumps({**casos, "casos": pick}, ensure_ascii=False), encoding="utf-8")
    (HERE / "humo_real").mkdir(exist_ok=True)
    graba = HERE / "humo_real" / "llm_grabado.jsonl"
    s1 = run("humo_real", entrada, ["-ConExplicacion", "-Grabar", str(graba)])
    s2 = run("humo_determinista", entrada, ["-Reproducir", str(graba)])
    a, b = load(HERE / "humo_real/resultados_350.jsonl"), load(HERE / "humo_determinista/resultados_350.jsonl")
    keys = ("ruta", "sql_generado", "sql_validado", "motivos_rechazo", "filas_total", "estado")
    diffs = {i: [k for k in keys if a[i].get(k) != b.get(i, {}).get(k)] for i in a}
    pg = {i: [(e["sql"], e["filas"]) for e in a[i]["ejecuciones_pg"]] == [(e["sql"], e["filas"]) for e in b.get(i, {}).get("ejecuciones_pg", [])] for i in a}
    cif = {i: [c["valor"] for c in (a[i]["cifras"] or [])] == [c["valor"] for c in (b.get(i, {}).get("cifras") or [])] for i in a}
    ok = s1 == s2 == "completa" and len(a) == len(b) == len(pick) and not any(diffs.values()) and all(pg.values()) and all(cif.values())
    (HERE / "humo_resultado.json").write_text(json.dumps({"casos": [c["id"] for c in pick], "rutas": {i: a[i].get("ruta") for i in a},
        "diferencias": diffs, "ejecuciones_iguales": pg, "cifras_iguales": cif, "valido": ok}, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"HUMO: {'VALIDO' if ok else 'NO VALIDO'} | diferencias={ {i: v for i, v in diffs.items() if v} }")
    return ok


def ampliar(desde=6, hasta=10, adicional="1.30"):
    """Corridas adicionales (misma configuracion; sin humo ni control). Corte = gasto previo + adicional."""
    from decimal import Decimal
    ledger = HERE / "presupuesto.jsonl"
    previo = sum((Decimal(json.loads(l)["costo"]) for l in ledger.read_text(encoding="utf-8").splitlines() if l.strip()), Decimal("0"))
    os.environ["EST_CORTE_USD"] = str(previo + Decimal(adicional))
    log(f"=== ampliacion: corridas {desde}-{hasta}; gasto previo {previo} USD; corte acumulado {os.environ['EST_CORTE_USD']} ===")
    start_services()
    try:
        entrada = SRC / "casos_350_entrada.json"
        for i in range(desde, hasta + 1):
            name = f"corrida_{i}"
            prepare(name)
            st = run(name, entrada, [])
            if st in ("completa", "incompleta") or (st == "presupuesto" and (HERE / name / "resultados_350.jsonl").exists()):
                metrics(name)
            if st == "presupuesto":
                log(f"{name}: corte de presupuesto alcanzado; se detiene la ampliacion"); break
    finally:
        stop_services()
        sh([PY, str(HERE / "analizar_estabilidad.py")], check=False)
        log("=== fin de la ampliacion ===")
    return 0


def main():
    log("=== inicio de la evaluacion de estabilidad ===")
    start_services()
    try:
        if not smoke():
            log("Prueba de humo no valida: la evaluacion completa NO se ejecuta"); return 3
        entrada = SRC / "casos_350_entrada.json"
        stopped = False
        for i in range(1, 6):
            name = f"corrida_{i}"
            prepare(name)
            extra = ["-Grabar", str(HERE / name / "llm_grabado.jsonl")] if i == 1 else []
            st = run(name, entrada, extra)
            if st in ("completa", "incompleta") or (st == "presupuesto" and (HERE / name / "resultados_350.jsonl").exists()):
                metrics(name)
            if st == "presupuesto":
                stopped = True
                break
        if not stopped:
            st = run("control", entrada, ["-Reproducir", str(HERE / "corrida_1" / "llm_grabado.jsonl")])
            if st in ("completa", "incompleta"):
                metrics("control")
    finally:
        stop_services()
        sh([PY, str(HERE / "analizar_estabilidad.py")], check=False)
        log("=== fin ===")
    return 0


if __name__ == "__main__":
    sys.exit(ampliar() if "ampliar" in sys.argv[1:] else main())