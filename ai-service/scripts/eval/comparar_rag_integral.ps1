# Comparación experimental del RAG actualizado (corpus v2.1) en distintos puntos del pipeline (XiYanSQL v1.7 sin cambios).
#   powershell -ExecutionPolicy Bypass -File scripts\eval\comparar_rag_integral.ps1 [-Particion desarrollo] [-Configs A,A2,B,C,D,E]
# Base de todas: versión estable (catálogo de métricas, año, reparación semántica, contexto de explicación; RAG v1).
#   A : RAG v1 (estable). Graba interpretaciones y explicaciones.          A2: A repetida EN VIVO (variabilidad del intérprete).
#   B : v2.1 con inyección directa en XiYanSQL (k=2), reproduciendo las interpretaciones de A (aísla la inyección).
#   C : v2.1 en el intérprete (misma llamada).       D: C + fichas de forma de las consultas entrenadas (familias).
#   E : D solo cuando la pregunta lo justifica (recuperación selectiva).
# Conjunto: desarrollo = RAG v2 (29) + sin entrenamiento (23); el reservado de cada uno no se usa aquí.
param([ValidateSet('desarrollo', 'reservado')][string]$Particion = 'desarrollo', [string[]]$Configs = @('A', 'B', 'C', 'D', 'E', 'A2'))
$ErrorActionPreference = 'Continue'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$Configs = @($Configs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$salida = "rag_actualizacion\comparacion_$Particion"
$dir = Join-Path $raiz "eval\sql\results\$salida"
New-Item -ItemType Directory -Force $dir | Out-Null
$env:PYTHONUTF8 = '1'
.venv\Scripts\python.exe -c @"
import json
e1=json.load(open(r'$raiz\eval\modelo_r_rag_v2\entrada_$Particion.json',encoding='utf-8'))['casos']
e2=json.load(open(r'$raiz\eval\modelo_r_sin_entrenamiento\entrada_$Particion.json',encoding='utf-8'))['casos']
r1=json.load(open(r'$raiz\eval\modelo_r_rag_v2\referencias_$Particion.json',encoding='utf-8'))
r2=json.load(open(r'$raiz\eval\modelo_r_sin_entrenamiento\referencias_$Particion.json',encoding='utf-8'))
for r in r1: r.setdefault('tipo','libre')
json.dump({'casos':e1+e2},open(r'$dir\entrada.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(r1+r2,open(r'$dir\referencias.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
"@
$base = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1' }
$cfg = @{
    'A'  = @{}
    'A2' = @{}
    'B'  = @{ AI_RAG_CORPUS = 'v21'; AI_RAG_SQL_K = '2' }
    'C'  = @{ AI_RAG_INTERPRETER = 'v21' }
    'D'  = @{ AI_RAG_INTERPRETER = 'v21_familias' }
    'E'  = @{ AI_RAG_INTERPRETER = 'v21_selectivo' }
    # Combinaciones (reproducen las interpretaciones de D): DR control, DL contexto 1024 de entrada, DB + inyección directa.
    'DR' = @{ AI_RAG_INTERPRETER = 'v21_familias' }
    'DL' = @{ AI_RAG_INTERPRETER = 'v21_familias'; XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS = '1280' }
    'DB' = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_RAG_CORPUS = 'v21'; AI_RAG_SQL_K = '2' }
    # Optimización integral (reproducen las interpretaciones de D; AI_INTEGRAL no cambia la entrada del intérprete).
    'D211' = @{ AI_RAG_INTERPRETER = 'v21_familias' }  # D con el corpus v2.1.1 (compras_informales corregido)
    'DP'   = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion' }
    'DK'   = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'cuentas' }
    'DPK'  = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas' }
    # Regresión de las consultas compuestas: DPK + AI_COMPOSITE (instrucciones nuevas: interpretación en vivo).
    'DPKC' = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas'; AI_COMPOSITE = '1' }
    # Consolidación: DPK + AI_COMPOSITE=2 + AI_PERIOD_RANGES=1 (configuración consolidada propuesta).
    'DPKC2B' = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas'; AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' }
    # DPKC2RC (prototipo de candidatos): medido y retirado; su corrida coincidió con una carga de datos nueva en Neon.
    'DPKC2R' = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas'; AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1'; AI_ROBUST = 'claves,estados,sin_movimientos,metricas,empates' }
    'DPKC2' = @{ AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas'; AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' }
}
$grabado = Join-Path $raiz 'eval\sql\results\rag_actualizacion\llm_grabado.jsonl'
foreach ($c in $Configs) {
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE', 'AI_RAG_CORPUS',
                   'AI_RAG_SQL_K', 'AI_RAG_INTERPRETER', 'AI_EVAL_LLM_REPLAY', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_INTEGRAL', 'AI_COMPOSITE', 'AI_PERIOD_RANGES', 'AI_ROBUST', 'AI_SQL_CANDIDATES') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $base.GetEnumerator() + $cfg[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    # A graba; B reproduce las interpretaciones de A; C, D y E cambian la entrada del intérprete (siempre en vivo, también se graban).
    if ($c -ne 'A2') { $env:AI_EVAL_LLM_REPLAY = $grabado }
    Write-Host "== Configuración $c ($Particion)"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_rag_v2.py --resultados (Join-Path $dir "$c.jsonl") --trazas (Join-Path $dir "trazas_$c.jsonl") `
        --referencias (Join-Path $dir 'referencias.json') --salida (Join-Path $dir "eval_$c.json")
}
Write-Host "Comparación terminada: $dir"
