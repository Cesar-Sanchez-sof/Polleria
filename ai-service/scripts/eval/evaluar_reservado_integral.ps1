# Reservado de la optimización integral (eval/modelo_r_integral, 34 casos sellados). Se ejecuta UNA sola vez.
#   powershell -ExecutionPolicy Bypass -File scripts\eval\evaluar_reservado_integral.ps1
# D   : línea base (estrategia D, corpus v2.1.1), EN VIVO; graba interpretaciones y explicaciones.
# DPK : D + AI_INTEGRAL=proyeccion,cuentas, reproduciendo las MISMAS interpretaciones de D (comparación emparejada).
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$set = Join-Path $raiz 'eval\modelo_r_integral'
$salida = 'modelo_r_optimizacion_sin_entrenamiento\reservado_integral'
$dir = Join-Path $raiz "eval\sql\results\$salida"
if (Test-Path (Join-Path $dir 'D.jsonl')) { throw "El reservado ya se ejecutó ($dir): no se repite." }
# Sello: el reservado no cambió desde que se construyó.
$sello = (Get-Content (Join-Path $set 'SELLO.sha256') -Raw).Trim().Split(' ')[0].ToLower()
$actual = (Get-FileHash (Join-Path $set 'referencias_reservado.json') -Algorithm SHA256).Hash.ToLower()
if ($sello -ne $actual) { throw "Sello del reservado distinto: $actual frente a $sello" }
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $set 'entrada_reservado.json') (Join-Path $dir 'entrada.json')
Copy-Item (Join-Path $set 'referencias_reservado.json') (Join-Path $dir 'referencias.json')
"sello $sello verificado $(Get-Date -Format o)" | Out-File -Encoding utf8 (Join-Path $dir 'sello_verificado.txt')
$env:PYTHONUTF8 = '1'
$ErrorActionPreference = 'Continue'
$base = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1'; AI_RAG_INTERPRETER = 'v21_familias' }
$cfg = [ordered]@{ 'D' = @{}; 'DPK' = @{ AI_INTEGRAL = 'proyeccion,cuentas' } }
$grabado = Join-Path $dir 'llm_grabado.jsonl'
foreach ($c in $cfg.Keys) {
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE', 'AI_RAG_CORPUS',
                   'AI_RAG_SQL_K', 'AI_RAG_INTERPRETER', 'AI_EVAL_LLM_REPLAY', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_INTEGRAL') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $base.GetEnumerator() + $cfg[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    $env:AI_EVAL_LLM_REPLAY = $grabado
    Write-Host "== Reservado integral: $c"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_rag_v2.py --resultados (Join-Path $dir "$c.jsonl") --trazas (Join-Path $dir "trazas_$c.jsonl") `
        --referencias (Join-Path $dir 'referencias.json') --salida (Join-Path $dir "eval_$c.json")
}
Write-Host "Reservado terminado: $dir"
