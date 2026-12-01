# Comparación controlada A′ (consolidada) frente a B (+ AI_ROBUST) sobre el MISMO estado congelado de PostgreSQL.
#   powershell -ExecutionPolicy Bypass -File ejecutar_comparacion.ps1 -Config A|B
# - Ambas ejecutan el pipeline contra erp_congelada (127.0.0.1:5455, rol de solo lectura; ver preparar_replica_congelada.py).
# - A′ graba interpretaciones y explicaciones en A\llm_grabado.jsonl. B las LEE (archivo protegido: hash y solo lectura),
#   escribe las explicaciones nuevas en B\llm_grabado_nuevas.jsonl y reproduce las interpretaciones en modo ESTRICTO.
[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('A', 'B')][string]$Config)
$ErrorActionPreference = 'Stop'
$aqui = $PSScriptRoot
$servicio = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $aqui)))) 'ai-service'
Set-Location $servicio
$grabadoA = Join-Path $aqui 'A\llm_grabado.jsonl'
if ($Config -eq 'B') {
    if (-not (Test-Path $grabadoA)) { throw 'Falta la grabación de A′.' }
    $esperado = (Get-Content (Join-Path $aqui 'A\llm_grabado.sha256')).Split(' ')[0]
    if ((Get-FileHash $grabadoA -Algorithm SHA256).Hash.ToLower() -ne $esperado) { throw 'La grabación de A′ cambió.' }
}
$ErrorActionPreference = 'Continue'
foreach ($n in 'AI_RAG_CORPUS', 'AI_RAG_SQL_K', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_ROBUST', 'AI_TRACE_FILE', 'AI_EVAL_LLM_REPLAY',
               'AI_EVAL_LLM_REPLAY_WRITE', 'AI_EVAL_LLM_REPLAY_STRICT') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
$env:PYTHONUTF8 = '1'
$env:AI_METRICS_CATALOG = '1'; $env:AI_PERIOD_YEAR = '1'; $env:AI_SEMANTIC_REPAIR = '1'; $env:AI_EXPLAIN_CONTEXT = '1'
$env:AI_RAG_INTERPRETER = 'v21_familias'; $env:AI_INTEGRAL = 'proyeccion,cuentas'; $env:AI_COMPOSITE = '2'; $env:AI_PERIOD_RANGES = '1'
# Estado congelado (solo para este proceso; .env no se modifica).
$env:DATABASE_URL_READONLY = 'postgresql://xiyansql_readonly@127.0.0.1:5455/erp_congelada'
$env:AI_TRACE_FILE = Join-Path $aqui "$Config\trazas_350.jsonl"
$env:AI_EVAL_LLM_REPLAY = $grabadoA
if ($Config -eq 'B') {
    $env:AI_ROBUST = 'claves,estados,sin_movimientos,metricas,empates'
    $env:AI_EVAL_LLM_REPLAY_WRITE = Join-Path $aqui 'B\llm_grabado_nuevas.jsonl'
    $env:AI_EVAL_LLM_REPLAY_STRICT = 'interpretacion'
}
powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida "modelo_r_comparacion_robust\$Config" -Entrada casos_350_entrada.json -Resultados resultados_350.jsonl 2>$null | Select-String 'ABORTO'
if ($Config -eq 'A') {
    (Get-FileHash $grabadoA -Algorithm SHA256).Hash.ToLower() + '  llm_grabado.jsonl' | Out-File -Encoding ascii (Join-Path $aqui 'A\llm_grabado.sha256')
    Set-ItemProperty $grabadoA -Name IsReadOnly -Value $true  # protegido para B
}
Write-Host "Corrida $Config terminada"
