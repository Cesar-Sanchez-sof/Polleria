# Consultas compuestas: configuración anterior frente a AI_COMPOSITE (v1) y AI_COMPOSITE=2 (v2).
#   powershell -ExecutionPolicy Bypass -File scripts\eval\comparar_compuestas.ps1 -Conjunto modelo_r_compuestas_v2 -Particion desarrollo -Configs ACT,CMP,CMP2
# Base de todas: estable + estrategia D + AI_INTEGRAL=proyeccion,cuentas (corpus v2.1.1).
#   ACT : sin consultas compuestas.   CMP : AI_COMPOSITE=1 (implementación v1).
#   CMP2: AI_COMPOSITE=2 + AI_PERIOD_RANGES=1 (implementación v2 corregida).
# Las interpretaciones se graban por conjunto; el reservado se ejecuta una vez y solo tras verificar su sello.
# [CmdletBinding()] rechaza parámetros desconocidos (sin él, un -Conjunto inexistente se ignoraba en silencio).
[CmdletBinding()]
param([ValidateSet('desarrollo', 'reservado')][string]$Particion = 'desarrollo', [string[]]$Configs = @('ACT', 'CMP'),
      [ValidateSet('modelo_r_compuestas', 'modelo_r_compuestas_v2')][string]$Conjunto = 'modelo_r_compuestas')
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$Configs = @($Configs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$set = Join-Path $raiz "eval\$Conjunto"
$salida = "$Conjunto\$Particion"
$dir = Join-Path $raiz "eval\sql\results\$salida"
if ($Particion -eq 'reservado') {
    $linea = Get-Content (Join-Path $set 'SELLO.sha256') | Where-Object { $_ -match 'referencias_reservado\.json' }
    $sello = ($linea -split '\s+')[0].ToLower()
    $actual = (Get-FileHash (Join-Path $set 'referencias_reservado.json') -Algorithm SHA256).Hash.ToLower()
    if ($sello -ne $actual) { throw "Sello del reservado distinto: $actual frente a $sello" }
    foreach ($c in $Configs) { if (Test-Path (Join-Path $dir "$c.jsonl")) { throw "El reservado ya se ejecutó con ${c}: no se repite." } }
}
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $set "entrada_$Particion.json") (Join-Path $dir 'entrada.json') -Force
Copy-Item (Join-Path $set "referencias_$Particion.json") (Join-Path $dir 'referencias.json') -Force
$env:PYTHONUTF8 = '1'
$ErrorActionPreference = 'Continue'
$base = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1';
           AI_RAG_INTERPRETER = 'v21_familias'; AI_INTEGRAL = 'proyeccion,cuentas' }
$cfg = @{ 'ACT' = @{}; 'CMP' = @{ AI_COMPOSITE = '1' }; 'CMP2' = @{ AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' };
         'CMP2B' = @{ AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' }; 'CMP2C' = @{ AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1' };
         'CMP2R' = @{ AI_COMPOSITE = '2'; AI_PERIOD_RANGES = '1'; AI_ROBUST = 'claves,estados,sin_movimientos,metricas,empates' } }  # CMP2B: v2 tras las correcciones de regresión (solo desarrollo y regresión)
$grabado = Join-Path $raiz "eval\sql\results\$Conjunto\llm_grabado.jsonl"
foreach ($c in $Configs) {
    if (-not $cfg.ContainsKey($c)) { throw "Configuración desconocida: $c" }
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE', 'AI_RAG_CORPUS',
                   'AI_RAG_SQL_K', 'AI_RAG_INTERPRETER', 'AI_EVAL_LLM_REPLAY', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_INTEGRAL',
                   'AI_COMPOSITE', 'AI_PERIOD_RANGES', 'AI_ROBUST') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $base.GetEnumerator() + $cfg[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    $env:AI_EVAL_LLM_REPLAY = $grabado
    Write-Host "== Compuestas $c ($Conjunto, $Particion)"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_compuestas.py --resultados (Join-Path $dir "$c.jsonl") --referencias (Join-Path $dir 'referencias.json') `
        --salida (Join-Path $dir "eval_$c.json") --trazas (Join-Path $dir "trazas_$c.jsonl")
}
Write-Host "Compuestas terminado: $dir"
