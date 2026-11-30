# Evaluación semántica (eval/modelo_r_semantica): EX con los datos actuales + TS PROPIA en estados distintos de la base.
#   powershell -ExecutionPolicy Bypass -File scripts\eval\evaluar_semantica.ps1 -Particion desarrollo -Configs BASE,SEM
# BASE: configuración consolidada (EX 83,1 % en el benchmark). Las demás añaden las optimizaciones semánticas (banderas).
# El reservado se ejecuta una vez por configuración y solo tras verificar su sello y el de su suite TS congelada.
[CmdletBinding()]
param([ValidateSet('desarrollo', 'reservado')][string]$Particion = 'desarrollo', [string[]]$Configs = @('BASE'))
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$Configs = @($Configs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$set = Join-Path $raiz 'eval\modelo_r_semantica'
$res = Join-Path $raiz 'eval\sql\results\modelo_r_optimizacion_semantica'
$salida = "modelo_r_optimizacion_semantica\$Particion"
$dir = Join-Path $res $Particion
$suite = Join-Path $res "suite_$Particion"
# Sellos: referencias del conjunto y suite TS congelada.
$linea = Get-Content (Join-Path $set 'SELLO.sha256') | Where-Object { $_ -match "referencias_$Particion\.json" }
$sello = ($linea -split '\s+')[0].ToLower()
$actual = (Get-FileHash (Join-Path $set "referencias_$Particion.json") -Algorithm SHA256).Hash.ToLower()
if ($sello -ne $actual) { throw "Sello del conjunto distinto: $actual frente a $sello" }
$suiteSello = ((Get-Content (Join-Path $suite 'ts_suite.sha256')) -split '\s+')[0].ToLower()
$suiteActual = (Get-FileHash (Join-Path $suite 'ts_suite.json') -Algorithm SHA256).Hash.ToLower()
if ($suiteSello -ne $suiteActual) { throw "Suite TS modificada: $suiteActual frente a $suiteSello" }
if ($Particion -eq 'reservado') {
    foreach ($c in $Configs) { if (Test-Path (Join-Path $dir "$c.jsonl")) { throw "El reservado ya se ejecutó con ${c}: no se repite." } }
}
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $set "entrada_$Particion.json") (Join-Path $dir 'entrada.json') -Force
$env:PYTHONUTF8 = '1'
# Referencias en el formato de evaluar_rag_v2.py (EX, columnas, tablas, filtros, agregación).
.venv\Scripts\python.exe -c @"
import json
r=json.load(open(r'$set\referencias_$Particion.json',encoding='utf-8'))['casos']
json.dump([dict(id=c['id'],modulo=c['modulo'],tipo=c['trampa'],pregunta=c['pregunta'],sql_referencia=c['sql_gold'],columnas=c['columnas'],filas=c['filas']) for c in r],
          open(r'$dir\referencias.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
"@
$ErrorActionPreference = 'Continue'
$base = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1';
           AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas'; AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' }
$cfg = @{
    'BASE' = @{}
    'SEM'  = @{ AI_ROBUST = 'claves,estados,sin_movimientos,metricas,empates' }
    'SEMK' = @{ AI_ROBUST = 'claves' }
    'SEME' = @{ AI_ROBUST = 'estados' }
    # SEMC (candidatos SQL adicionales, AI_SQL_CANDIDATES=3): prototipo medido y RETIRADO (no se activó en ningún conjunto).
}
$grabado = Join-Path $res 'llm_grabado.jsonl'
foreach ($c in $Configs) {
    if (-not $cfg.ContainsKey($c)) { throw "Configuración desconocida: $c" }
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE', 'AI_RAG_CORPUS',
                   'AI_RAG_SQL_K', 'AI_RAG_INTERPRETER', 'AI_EVAL_LLM_REPLAY', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_INTEGRAL',
                   'AI_COMPOSITE', 'AI_PERIOD_RANGES', 'AI_ROBUST', 'AI_SQL_CANDIDATES') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $base.GetEnumerator() + $cfg[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    $env:AI_EVAL_LLM_REPLAY = $grabado  # AI_ROBUST no cambia la entrada del intérprete: las configuraciones comparten interpretaciones
    Write-Host "== Semántica $c ($Particion)"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_rag_v2.py --resultados (Join-Path $dir "$c.jsonl") --trazas (Join-Path $dir "trazas_$c.jsonl") `
        --referencias (Join-Path $dir 'referencias.json') --salida (Join-Path $dir "eval_$c.json")
    # TS propia: la suite congelada ejecuta las predicciones guardadas en el PostgreSQL embebido aislado (WSL).
    Copy-Item (Join-Path $dir "$c.jsonl") (Join-Path $suite "$c.jsonl") -Force
    $wsl = "/mnt/" + $suite.Substring(0, 1).ToLower() + ($suite.Substring(2) -replace '\\', '/')
    $script = "cd '/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/ai-service/scripts/eval' && ~/erp_eval_pg/venv/bin/python ts_erp.py evaluate --dir '$wsl' --resultados $c.jsonl --salida ts_$c.json 2>&1 | tail -1"
    wsl.exe -e bash -lc $script
    Copy-Item (Join-Path $suite "ts_$c.json") (Join-Path $dir "ts_$c.json") -Force
}
Write-Host "Semántica terminado: $dir"
