# Una corrida de estabilidad (solo evaluación). Entorno idéntico a scripts\eval\ejecutar_modelo_r_60.ps1 + perfil final de
# scripts\perf\perfiles_modelo_r.json + réplica congelada (127.0.0.1:5455, solo lectura). No modifica .env ni el servicio.
#   -Grabar <archivo>          graba interpretaciones (corrida 1, para el control)
#   -Reproducir <archivo>      reproduce en modo ESTRICTO las interpretaciones grabadas (control; sin llamadas nuevas)
#   -ConExplicacion            usa la explicación generativa real (solo en la prueba de humo)
#   -Adaptador <id>            adaptador que debe servir XiYanSQL (por defecto QLoRA v1.7; xiyansql_base_sin_adaptador
#                              = experimento del modelo base sin QLoRA, con iniciar_xiyan.ps1 -Adaptador base)
#   -Directorio <dir>          carpeta de salida y de presupuesto.jsonl (por defecto, la de este script)
#   -Dsn <uri>                 base de solo lectura (por defecto, la réplica congelada erp_congelada en 5455)
param([Parameter(Mandatory)][string]$Corrida, [Parameter(Mandatory)][string]$Entrada, [string]$Grabar = '',
      [string]$Reproducir = '', [switch]$ConExplicacion,
      [ValidateSet('xiyansql_v17_json_v10_balanced_full', 'xiyansql_base_sin_adaptador')][string]$Adaptador = 'xiyansql_v17_json_v10_balanced_full',
      [string]$Directorio = '', [string]$Dsn = 'postgresql://xiyansql_readonly@127.0.0.1:5455/erp_congelada',
      [ValidatePattern('^resultados_\w+\.jsonl$')][string]$Resultados = 'resultados_350.jsonl')
$ErrorActionPreference = 'Stop'
# Ampliacion corregida por el usuario: 7 corridas principales en total y presupuesto adicional de US$ 0,60.
if ($Corrida -match '^corrida_(\d+)$' -and [int]$Matches[1] -ge 8) { Write-Output 'LIMITE: solo 7 corridas principales'; exit 5 }
$aqui = $PSScriptRoot
$raiz = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $aqui)))
$servicio = Join-Path $raiz 'ai-service'
Set-Location $servicio
function Copiar-Claves([string]$archivo, [string[]]$nombres) {
    foreach ($linea in Get-Content $archivo) { foreach ($n in $nombres) {
        if ($linea -match "^\s*$n\s*=\s*(.+?)\s*$") { [Environment]::SetEnvironmentVariable($n, $Matches[1].Trim('"', "'"), 'Process') } } }
}
$perfiles = Get-Content (Join-Path $servicio 'scripts\perf\perfiles_modelo_r.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($n in $perfiles.limpiar_siempre) { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
foreach ($comp in $perfiles.componentes) { foreach ($b in $comp.banderas.PSObject.Properties) {
    $prev = [Environment]::GetEnvironmentVariable($b.Name, 'Process')
    $val = if ($prev -and @($perfiles.acumulables) -contains $b.Name) { "$prev,$($b.Value)" } else { $b.Value }
    [Environment]::SetEnvironmentVariable($b.Name, $val, 'Process') } }
Copiar-Claves (Join-Path $servicio '.env') @('AI_SERVICE_INTERNAL_TOKEN', 'AI_ASSISTANT_AUDIT_HMAC_KEY')
Copiar-Claves (Join-Path $raiz '.env.local') @('AI_ASSISTANT_IDENTITY_KEY')
$env:AI_SQLGEN_TOKEN = Get-Content (Join-Path $env:TEMP 'erp_sqlgen_token.txt')
$env:PYTHONPATH = 'src'; $env:PYTHONUTF8 = '1'
$env:AI_SERVICE_ENV = 'development'; $env:AI_SERVICE_PORT = '8002'
$env:AI_SERVICE_EVAL_MODE = '1'; $env:AI_SERVICE_EVAL_REAL_DATA = '1'; $env:AI_SERVICE_EVAL_ALLOWED_USER_IDS = '1'
$env:AI_SERVICE_DIAGNOSTICS = '1'
$env:AI_SQL_GENERATOR = 'xiyansql'; $env:AI_SQLGEN_URL = 'http://127.0.0.1:8011'; $env:AI_SQLGEN_ADAPTER = $Adaptador
$env:AI_SQL_EXECUTOR = 'postgres_readonly'; $env:AI_LLM_PROVIDER = 'openai'
$env:AI_SQLGEN_TIMEOUT_S = '15'; $env:AI_LLM_TIMEOUT_S = '15'; $env:AI_LLM_REASONING_EFFORT = 'low'
$env:AI_LLM_PRICE_INPUT_PER_1K_USD = '0.00011'; $env:AI_LLM_PRICE_OUTPUT_PER_1K_USD = '0.00055'
$env:AI_LLM_MAX_COST_PER_REQUEST_USD = '0.005'; $env:AI_LLM_MONTHLY_LIMIT_USD = '2.00'
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
if ($Dsn -notmatch '^postgresql://xiyansql_readonly@127\.0\.0\.1:\d+/\w+$') { Write-Output 'Dsn: solo réplicas locales de solo lectura'; exit 2 }
$env:DATABASE_URL_READONLY = $Dsn
$env:AI_PERF_CONSOLE = '0'; $env:AI_PERF_OPT = '1'; $env:AI_LLM_EXPLAIN_REASONING_EFFORT = 'low'; $env:AI_PERF_CACHE = '0'
$base = if ($Directorio) { $Directorio } else { $aqui }
$salida = Join-Path $base $Corrida
$env:EST_LEDGER = Join-Path $base 'presupuesto.jsonl'
New-Item -ItemType Directory -Force $salida | Out-Null
$env:AI_TRACE_FILE = Join-Path $salida 'trazas_350.jsonl'
$env:EST_CORRIDA = $Corrida; if (-not $env:EST_CORTE_USD) { $env:EST_CORTE_USD = '1.30' }
if ($Corrida -in @('corrida_6', 'corrida_7')) { $env:EST_CORTE_USD = '1.86930705' }  # 1,26930705 previo + 0,60
$env:EST_SIN_EXPLICACION = if ($ConExplicacion) { '0' } else { '1' }
if ($Grabar) { $env:AI_EVAL_LLM_REPLAY = $Grabar }
if ($Reproducir) {
    $env:AI_EVAL_LLM_REPLAY = $Reproducir; $env:AI_EVAL_LLM_REPLAY_STRICT = 'interpretacion'
    $env:AI_EVAL_LLM_REPLAY_WRITE = Join-Path $salida 'llm_nuevas_no_esperadas.jsonl'
}
.venv\Scripts\python.exe (Join-Path $aqui 'ejecutar_corrida.py') --entrada $Entrada --salida $salida --resultados $Resultados
exit $LASTEXITCODE
