# Ablación incremental de la mejora 2026-11 sobre el conjunto especializado (pipeline real, XiYanSQL v1.7 en :8011).
#   powershell -ExecutionPolicy Bypass -File scripts\eval\ablacion_especializado.ps1 [-Particion desarrollo] [-Configs A,B,C,D]
# A: base (banderas apagadas) · B: +catálogo de métricas +año explícito · C: B + validación semántica/reparación
# D: C + contexto de la explicación. Cada configuración escribe <config>.jsonl y eval_<config>.json.
param([ValidateSet('desarrollo', 'reservado')][string]$Particion = 'desarrollo', [string[]]$Configs = @('A', 'B', 'C', 'D'))
$ErrorActionPreference = 'Continue'  # los avisos de Python en stderr no deben abortar el lote
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$Configs = @($Configs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })  # -File entrega "A,D" como una sola cadena
$salida ="mejora_2026-11\ablacion_$Particion"
$dir = Join-Path $raiz "eval\sql\results\$salida"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $raiz "eval\modelo_r_especializado\entrada_$Particion.json") (Join-Path $dir 'entrada.json') -Force
$banderas = @{
    'A' = @{}
    'B' = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1' }
    'C' = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1' }
    'D' = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1' }
}
foreach ($c in $Configs) {
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $banderas[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    Write-Host "== Configuración $c ($Particion)"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'ESP-|ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_especializado.py --resultados (Join-Path $dir "$c.jsonl") `
        --referencias (Join-Path $raiz "eval\modelo_r_especializado\referencias_$Particion.json") --salida (Join-Path $dir "eval_$c.json") | Out-Null
}
Write-Host "Ablación terminada: $dir"
