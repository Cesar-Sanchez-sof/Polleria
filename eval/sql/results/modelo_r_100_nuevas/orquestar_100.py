"""Evaluación de Modelo R en las 100 preguntas nuevas selladas (eval/modelo_r_100_nuevas/), solo evaluación.

Seis corridas sobre la misma réplica congelada (erp_100, 127.0.0.1:5456, solo lectura; Gold sellado idéntico 100/100):
- corrida_1 … corrida_5: Modelo R completo con XiYanSQL + QLoRA v1.7 (intérprete OpenAI en vivo; la 1 graba las
  interpretaciones). Miden la variabilidad entre corridas, como las 7 corridas del benchmark de 350.
- sin_adaptador: el mismo pipeline con XiYanSQL SIN adaptador, reproduciendo en modo estricto las interpretaciones de
  corrida_1 (sin llamadas a OpenAI): su pareja justa es corrida_1, porque solo cambia el generador SQL.
Métricas por corrida: EX frente a las filas selladas de referencias.json (mismo comparador que el benchmark de 350),
VES/R-VES (ves_erp.py) y TS (suite propia de estas 100 preguntas, semilla 20261215).

    .venv\\Scripts\\python.exe ..\\eval\\sql\\results\\modelo_r_100_nuevas\\orquestar_100.py [todo|metricas]
Registro: orquestacion.log. Salidas locales (no versionadas): corrida_*/, sin_adaptador/, datos/.
"""
from __future__ import annotations

import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SVC = ROOT / "ai-service"
PY = str(SVC / ".venv/Scripts/python.exe")
CONJUNTO = ROOT / "eval" / "modelo_r_100_nuevas"
DATOS = HERE / "datos"
RUNNER = ROOT / "eval/sql/results/modelo_r_estabilidad/ejecutar_corrida.ps1"
WSL_HERE = "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/eval/sql/results/modelo_r_100_nuevas"
WSL_EVAL = "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/ai-service/scripts/eval"
WSL_PY = "~/erp_eval_pg/venv/bin/python"
DSN = "postgresql://xiyansql_readonly@127.0.0.1:5456/erp_100"
SEMILLA = "20261215"
V17 = "xiyansql_v17_json_v10_balanced_full"
BASE = "xiyansql_base_sin_adaptador"
CON_ADAPTADOR = [f"corrida_{i}" for i in range(1, 6)]
TODAS = CON_ADAPTADOR + ["sin_adaptador"]
CORTE_USD = "0.60"  # 5 corridas en vivo ≈ 5 × 0,07 US$; corte de seguridad


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with (HERE / "orquestacion.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def sh(cmd, cwd=None, check=True, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if check and r.returncode != 0:
        log(f"FALLO {cmd[:3]} rc={r.returncode} {r.stdout[-600:]} {r.stderr[-600:]}")
        raise SystemExit(2)
    return r


def wsl(script, check=True):
    return sh(["wsl.exe", "-e", "bash", "-lc", script], check=check)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def comprobar_entradas():
    for linea in (CONJUNTO / "SELLO.sha256").read_text(encoding="utf-8").splitlines():
        h, nombre = linea.split("  ", 1)
        if sha(CONJUNTO / nombre) != h:
            raise SystemExit(f"Sello inválido: {nombre}")
    v = json.loads((DATOS / "validacion_gold.json").read_text(encoding="utf-8"))
    if v["identicos"] != 100 or not v["conteos_iguales"] or v["replica_sha256"] != sha(DATOS / "replica_neon.json"):
        raise SystemExit("La réplica no está validada contra las referencias selladas")
    log(f"sello válido; réplica {v['replica_sha256'][:12]}… con Gold sellado idéntico 100/100")


def iniciar_pg():
    pg_ctl = "~/erp_eval_pg/venv/lib/python3.12/site-packages/pgserver/pginstall/bin/pg_ctl"
    estado = wsl(f"{pg_ctl} -D ~/erp_eval_pg/nuevas100_pgdata status > /dev/null; echo $?", check=False).stdout.strip()
    if estado != "0":
        wsl(f"cd '{WSL_HERE}' && {WSL_PY} preparar_replica_100.py iniciar")
    log("PostgreSQL erp_100 en 127.0.0.1:5456")


def iniciar_xiyan(adaptador: str):
    registro = HERE / f"xiyan_{adaptador}.log"
    inicio = registro.stat().st_size if registro.exists() else 0
    subprocess.Popen(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(SVC / "scripts/perf/iniciar_xiyan.ps1"),
                      "-Adaptador", adaptador, "-Warmup", "-QueueWait", "10"], cwd=SVC, stdout=open(registro, "a"),
                     stderr=subprocess.STDOUT)
    esperado = BASE if adaptador == "base" else V17
    for _ in range(120):
        time.sleep(5)
        texto = registro.read_bytes()[inicio:].decode("utf-8", errors="replace")
        if "[MODEL] WARMUP" in texto:
            break
    else:
        log(f"XiYanSQL ({adaptador}) no arrancó"); raise SystemExit(2)
    if f"adaptador={esperado}" not in texto:
        log("XiYanSQL no informa el adaptador esperado"); raise SystemExit(2)
    log(f"XiYanSQL listo ({esperado})")


def detener_xiyan():
    r = wsl("ps -eo pid,args | grep '[i]nference_server.main' | awk '{print $1}'", check=False)
    for pid in r.stdout.split():
        wsl(f"kill -TERM {pid}", check=False)
        log(f"XiYanSQL detenido (pid {pid})")
    time.sleep(5)


def correr(nombre: str, extra: list[str]) -> str:
    env = {**os.environ, "EST_CORTE_USD": CORTE_USD, "EST_SEMILLA": SEMILLA, "PYTHONHASHSEED": SEMILLA}
    d = HERE / nombre
    for intento in range(3):  # el ejecutor reanuda: omite los casos ya escritos
        r = sh(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER), "-Corrida", nombre,
                "-Entrada", str(CONJUNTO / "entrada.json"), "-Directorio", str(HERE), "-Dsn", DSN,
                "-Resultados", "resultados_100.jsonl", *extra],
               check=False, env=env)
        d.mkdir(exist_ok=True)
        with (d / "consola.log").open("a", encoding="utf-8") as fh:
            fh.write(r.stdout[-20000:] + r.stderr[-4000:])
        if r.returncode == 5:
            log(f"{nombre}: CORTE DE PRESUPUESTO"); return "presupuesto"
        if r.returncode == 4:
            log(f"{nombre}: caída transitoria, reanudando (intento {intento + 2})"); time.sleep(20); continue
        if r.returncode != 0:
            log(f"{nombre}: fallo rc={r.returncode} {r.stdout[-300:]}"); return "fallo"
        break
    res = d / "resultados_100.jsonl"
    n = sum(1 for x in res.read_text(encoding="utf-8").splitlines() if x.strip()) if res.exists() else 0
    no200 = [json.loads(x)["id"] for x in res.read_text(encoding="utf-8").splitlines()
             if x.strip() and json.loads(x).get("http") != 200] if res.exists() else []
    log(f"{nombre}: {n} casos; sin HTTP 200: {no200}")
    return "completa" if n == 100 and not no200 else "incompleta"


def metricas(nombre: str):
    d = HERE / nombre
    shutil.copy2(DATOS / "benchmark_congelado.json", d / "benchmark_congelado.json")
    sh([PY, "scripts/eval/comparar_modelo_r_60.py", "--resultados", str(d / "resultados_100.jsonl"), "--salida",
        str(d / "comparacion_100.json"), "--anotaciones", "ninguna", "--benchmark", str(DATOS / "benchmark_congelado.json"),
        "--referencia", str(DATOS / "gold_100.json")], cwd=SVC)
    wd = f"{WSL_HERE}/{nombre}"
    wsl(f"cd '{WSL_EVAL}' && {WSL_PY} replica_pg.py construir --replica '{WSL_HERE}/datos/replica_neon.json' > /dev/null 2>&1 && "
        f"cp '{WSL_HERE}/datos/replica_neon.json' '{wd}/replica_neon.json' && "
        f"{WSL_PY} ves_erp.py --dir '{wd}' --comparacion comparacion_100.json > '{wd}/ves.log' 2>&1")
    ts = DATOS / "ts"
    if (ts / "ts_suite.json").exists():
        shutil.copy2(d / "resultados_100.jsonl", ts / f"resultados_{nombre}.jsonl")
        wsl(f"cd '{WSL_EVAL}' && {WSL_PY} ts_erp.py evaluate --dir '{WSL_HERE}/datos/ts' --resultados resultados_{nombre}.jsonl "
            f"--salida metricas_ts_{nombre}.json > '{wd}/ts_evaluate.log' 2>&1")
        shutil.copy2(ts / f"metricas_ts_{nombre}.json", d / "metricas_ts.json")
    else:
        log(f"{nombre}: suite TS aún no construida; TS pendiente")
    c = json.loads((d / "comparacion_100.json").read_text(encoding="utf-8"))["resumen"]
    v = json.loads((d / "metricas_ves.json").read_text(encoding="utf-8"))
    t = json.loads((d / "metricas_ts.json").read_text(encoding="utf-8")) if (d / "metricas_ts.json").exists() else {}
    log(f"{nombre}: EX {c['CORRECTO']}/100 · VES {v['VES']:.2f} · R-VES {v['R_VES']:.2f} · "
        f"TS {100 * t['TS_sobre_total']:.2f}" if t else f"{nombre}: EX {c['CORRECTO']}/100 · VES {v['VES']:.2f}")


def todo() -> int:
    log("=== 100 preguntas nuevas: 5 corridas con QLoRA v1.7 + 1 sin adaptador ===")
    comprobar_entradas()
    iniciar_pg()
    try:
        iniciar_xiyan("v17")
        for nombre in CON_ADAPTADOR:
            extra = ["-Grabar", str(HERE / "corrida_1" / "llm_grabado.jsonl")] if nombre == "corrida_1" else []
            (HERE / nombre).mkdir(exist_ok=True)
            if correr(nombre, extra) == "presupuesto":
                break
        detener_xiyan()
        iniciar_xiyan("sin_adaptador")
        correr("sin_adaptador", ["-Reproducir", str(HERE / "corrida_1" / "llm_grabado.jsonl"), "-Adaptador", BASE])
        nuevas = HERE / "sin_adaptador" / "llm_nuevas_no_esperadas.jsonl"
        log(f"sin_adaptador: interpretaciones no grabadas = {'SÍ' if nuevas.exists() else 'ninguna'}")
    finally:
        detener_xiyan()
    for nombre in TODAS:
        if (HERE / nombre / "resultados_100.jsonl").exists():
            metricas(nombre)
    wsl(f"cd '{WSL_HERE}' && {WSL_PY} preparar_replica_100.py detener", check=False)
    log("PostgreSQL erp_100 detenido; === fin ===")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["metricas"]:
        for n in TODAS:
            if (HERE / n / "resultados_100.jsonl").exists():
                metricas(n)
        sys.exit(0)
    sys.exit(todo())
