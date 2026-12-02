"""Visor de la evaluación EX, VES y TS de Modelo R v1.7 (solo lectura, Python estándar).

    python mostrar_metricas.py 1   # benchmark, modelo e integridad SHA-256
    python mostrar_metricas.py 2   # ejecución real de los 350 casos y EX
    python mostrar_metricas.py 3   # VES y tiempos de las consultas
    python mostrar_metricas.py 4   # TS y cumplimiento de los tres objetivos
    python mostrar_metricas.py sellar
"""
import hashlib
import json
import os
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
SELLO = D / "metricas_sha256.json"
FUENTES = ["benchmark_congelado.json", "benchmark_manifest.json", "casos_350_entrada.json", "resultados_350.jsonl",
           "gold_350.json", "replica_neon.json", "replica_validacion.json", "comparacion_350.json", "ts_suite.json",
           "metricas_ex.json", "metricas_ves.json", "metricas_ts.json", "comparacion_historica.json",
           "configuracion_evaluacion.json", "adaptador_sha256.txt"]
C = {"t": "\033[1;36m", "ok": "\033[1;32m", "bad": "\033[1;31m", "y": "\033[1;33m", "d": "\033[2m", "0": "\033[0m"}
W = 108


def sha(n):
    return hashlib.sha256((D / n).read_bytes()).hexdigest()


def load(n):
    return json.loads((D / n).read_text(encoding="utf-8-sig"))


def pct(x):
    return "—" if x is None else f"{x:.1f} %".replace(".", ",")


def head(n, title, files):
    print(f"{C['t']}{'=' * W}\n  MÉTRICAS · {n}/4 · {title}\n  Modelo R (XiYanSQL-QwenCoder-7B + QLoRA v1.7) · pipeline completo · TEST-001..350\n{'=' * W}{C['0']}")
    sello = json.loads(SELLO.read_text(encoding="utf-8")) if SELLO.exists() else {}
    print(f"{C['d']}Fuentes (eval/sql/results/modelo_r_v17_ex_ves_ts/) y SHA-256:{C['0']}")
    for f in files:
        h = sha(f)
        tag = f"{C['ok']}[VERIFICADO]{C['0']}" if sello.get(f) == h else f"{C['bad']}[NO COINCIDE CON SELLO]{C['0']}"
        print(f"  {f:<30} {h} {tag}")
    print("-" * W)


def kv(k, v, col="0"):
    print(f"  {k:<40} {C[col]}{v}{C['0']}")


def p1():
    head(1, "BENCHMARK, MODELO E INTEGRIDAD", ["benchmark_congelado.json", "benchmark_manifest.json", "configuracion_evaluacion.json",
                                            "adaptador_sha256.txt", "replica_validacion.json"])
    m, c, r = load("benchmark_manifest.json"), load("configuracion_evaluacion.json"), load("replica_validacion.json")
    kv("Benchmark", f"{m['archivo']} @ {m['commit'][:8]} (blob {m['blob'][:8]})")
    kv("SHA-256 CRLF", m["sha256_crlf"])
    kv("Casos / IDs únicos", f"{m['total']} / {m['ids_unicos']} ({m['rango'][0]}..{m['rango'][1]})")
    kv("Dificultad / módulo", f"{m['dificultad']} · 70 por módulo")
    f = m["frente_a_evaluacion_anterior"]
    kv("Frente a la evaluación anterior", f"idéntico={f['identico']} · preguntas distintas {f['preguntas_distintas']}", "y")
    print()
    kv("Modelo base", c["modelo_base"])
    kv("Adaptador", c["adaptador"], "ok")
    kv("Perfil", f"{c['perfil']['llm']} · RAG {c['perfil']['rag_mode']} · caché={c['perfil']['perf_cache']}")
    kv("BD de ejecución (Neon)", f"{c['bd_ejecucion']['database']} · {c['bd_ejecucion']['user']} · read_only={c['bd_ejecucion']['transaction_read_only']}")
    kv("Réplica aislada (VES/TS)", f"{c['replica_aislada']['motor']}")
    kv("Gold réplica = Gold Neon", f"{r['identicos']}/{r['casos']}", "ok" if r["identicos"] == r["casos"] else "bad")
    print(f"\n  {C['y']}Hashes del adaptador:{C['0']}")
    for line in (D / "adaptador_sha256.txt").read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            print("    " + line.strip())


def p2():
    head(2, "EJECUCIÓN REAL DE LOS 350 CASOS Y EX", ["resultados_350.jsonl", "gold_350.json", "comparacion_350.json", "metricas_ex.json"])
    e = load("metricas_ex.json")
    x = e["ejecucion"]
    kv("Casos ejecutados / IDs únicos", f"{x['casos']} / {x['ids_unicos']}", "ok")
    kv("HTTP", x["http"])
    kv("Llegaron a PostgreSQL", f"{x['llegaron_a_postgresql']}/350")
    kv("Estados del chatbot", x["estados_chatbot"])
    kv("Reintentos / adaptadores", f"{x['reintentos']} / {x['adaptadores']}")
    kv("Generación SQL (mediana)", f"{x['ms_generacion_sql_mediana']} ms")
    kv("Tiempo total del chatbot", f"mediana {x['ms_total_chatbot']['mediana']} ms · total {x['ms_total_chatbot']['total_min']} min")
    print(f"\n  {C['y']}EX estricta (N = {e['N']}):{C['0']} CORRECTO {e['CORRECTO']} · INCORRECTO {e['INCORRECTO']} · "
          f"ERROR {e['ERROR']} · NO_COMPARABLE {e['NO_COMPARABLE']}")
    col = "ok" if e["cumplimiento"] == "CUMPLE" else "bad"
    print(f"  {C[col]}EX = {pct(e['EX'])}  (meta {pct(e['meta'])}: {e['cumplimiento']}){C['0']}")
    print(f"\n  {'Módulo':<14}{'n':>4}{'Correctos':>11}{'EX':>10}     {'Dificultad':<10}{'n':>5}{'Correctos':>11}{'EX':>10}")
    mods, difs = list(e["por_modulo"].items()), list(e["por_dificultad"].items())
    for i in range(max(len(mods), len(difs))):
        a = mods[i] if i < len(mods) else None
        b = difs[i] if i < len(difs) else None
        left = f"  {a[0]:<14}{a[1]['n']:>4}{a[1]['CORRECTO']:>11}{pct(100 * a[1]['EX']):>10}" if a else " " * 41
        right = f"     {b[0]:<10}{b[1]['n']:>5}{b[1]['CORRECTO']:>11}{pct(100 * b[1]['EX']):>10}" if b else ""
        print(left + right)
    print(f"\n  {C['y']}Causas principales:{C['0']} " + ", ".join(f"{k} ({v})" for k, v in list(e["causas_principales"].items())[:5]))


def p3():
    head(3, "VES: EFICIENCIA DE LAS CONSULTAS SQL", ["metricas_ves.json", "replica_validacion.json"])
    v = load("metricas_ves.json")
    kv("Fórmula", v["formula"])
    p = v["protocolo"]
    kv("Protocolo", f"{p['motor']} · {p['tiempo']}")
    kv("", f"{p['iteraciones']} iteraciones · {p['calentamiento']} calentamientos · orden {p['orden']} · atípicos {p['atipicos']}")
    kv("N / pares equivalentes medidos", f"{v['N']} / {v['medidos']} (no equivalentes aportan 0: {v['no_equivalentes']})")
    kv("Mediana t_gold / t_pred", f"{v['mediana_t_gold_ms']} ms / {v['mediana_t_pred_ms']} ms (tiempo de servidor)")
    kv("Mediana time_ratio (gold/pred)", f"{v['time_ratio_mediana']} · pred más rápida {v['pred_mas_rapida']} · más lenta {v['pred_mas_lenta']}")
    kv("Estabilidad (mitades de iteraciones)", f"{v['VES_mitades_iteraciones'][0]} / {v['VES_mitades_iteraciones'][1]}")
    col = "ok" if v["VES"] >= 60 else "bad"
    print(f"\n  {C[col]}VES = {pct(v['VES'])}  (meta 60,0 %: {'CUMPLE' if v['VES'] >= 60 else 'NO CUMPLE'}){C['0']}")
    print(f"  {C['d']}R-VES (mini_dev, métrica distinta, solo referencia): {pct(v['R_VES'])}{C['0']}")
    print(f"\n  {C['y']}Muestra de pares medidos:{C['0']}")
    print(f"    {'ID':<10}{'t_gold ms':>11}{'t_pred ms':>11}{'ratio':>9}{'±σ':>9}")
    for c in [c for c in v["casos"] if c.get("medido")][:6]:
        print(f"    {c['id']:<10}{c['t_gold_ms']['mediana']:>11}{c['t_pred_ms']['mediana']:>11}{c['time_ratio']:>9}{c['ratio_std']:>9}")


def p4():
    head(4, "TS DEL BENCHMARK ERP Y CUMPLIMIENTO", ["ts_suite.json", "metricas_ts.json", "metricas_ex.json", "metricas_ves.json",
                                                "comparacion_historica.json"])
    t, e, v, h = load("metricas_ts.json"), load("metricas_ex.json"), load("metricas_ves.json"), load("comparacion_historica.json")
    kv("Método", "TS propia (adaptación PostgreSQL de Zhong et al. 2020), no la suite oficial de Spider")
    kv("Suite congelada (sin leer predicciones)", f"SHA-256 {t['suite_sha256'][:16]}… · {t['parametros']['bases_aleatorias_por_caso']} bases aleatorias/caso")
    kv("Instancias válidas", f"{t['instancias_validas_total']} · por caso {t['instancias_por_caso']}")
    kv("PASA / FALLA / NO_EVALUABLE", f"{t['PASA']} / {t['FALLA']} / {t['NO_EVALUABLE']}")
    ts = None if t["TS_evaluables"] is None else 100 * t["TS_evaluables"]
    kv("TS sobre evaluables / sobre 350", f"{pct(ts)} / {pct(100 * t['TS_sobre_total'])}")
    print(f"\n  {C['y']}{'Métrica':<22}{'Meta':>8}{'Resultado':>12}   Cumplimiento{C['0']}")
    for name, meta, val in (("EX", 60.0, e["EX"]), ("VES", 60.0, v["VES"]), ("TS (benchmark ERP)", 73.0, ts)):
        st = "NO MEDIBLE" if val is None else "CUMPLE" if val >= meta else "NO CUMPLE"
        col = "ok" if st == "CUMPLE" else "bad" if st == "NO CUMPLE" else "y"
        print(f"  {name:<22}{pct(meta):>8}{pct(val):>12}   {C[col]}{st}{C['0']}")
    a = h["anterior"]
    print(f"\n  {C['d']}Histórico (mismo benchmark {h['actual']['sha256_crlf'][:12]}…): EX anterior {pct(a['EX'])} ({a['CORRECTO']}/350) → "
          f"actual {pct(h['actual']['EX'])} ({h['actual']['CORRECTO']}/350) · transiciones {h['transiciones_por_id']}{C['0']}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    os.system("")
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "sellar":
        if SELLO.exists():
            sys.exit("El sello ya existe; no se sobrescribe.")
        SELLO.write_text(json.dumps({f: sha(f) for f in FUENTES if (D / f).exists()}, indent=1), encoding="utf-8")
        print("Sello creado:", SELLO.name)
    elif arg in ("1", "2", "3", "4"):
        {"1": p1, "2": p2, "3": p3, "4": p4}[arg]()
    else:
        print(__doc__)
