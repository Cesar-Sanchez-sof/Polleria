# Lote Modelo R (v1.7) por el pipeline real del chatbot. Reutiliza el entorno de iniciar_ai_service.ps1
# (-Modo optimizado -UsuarioEvaluador 1 -ExplainEffort low, sin caché) y ejecuta el lote en proceso.
#   powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 [-Solo TEST-001]
#   ... -Salida modelo_r_v17_350 -Entrada casos_350_entrada.json -Resultados resultados_350.jsonl   (lote de 350)
param([string]$Solo = '', [ValidateSet('v17', 'v21', 'base')][string]$Adaptador = 'v17', [string]$Salida = 'modelo_r_60',
      [string]$Entrada = '', [string]$Resultados = 'resultados_60.jsonl')
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
# Validación de configuración con el script existente (no arranca el servidor).
& powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador 1 -ExplainEffort low -Adaptador $Adaptador -SoloVerificar
if ($LASTEXITCODE -ne 0) { throw 'Configuración inválida' }

function Copiar-Claves([string]$archivo, [string[]]$nombres) {
    foreach ($linea in Get-Content $archivo) { foreach ($n in $nombres) {
        if ($linea -match "^\s*$n\s*=\s*(.+?)\s*$") { [Environment]::SetEnvironmentVariable($n, $Matches[1].Trim('"', "'"), 'Process') } } }
}
Copiar-Claves (Join-Path $servicio '.env') @('AI_SERVICE_INTERNAL_TOKEN', 'AI_ASSISTANT_AUDIT_HMAC_KEY')
Copiar-Claves (Join-Path $raiz '.env.local') @('AI_ASSISTANT_IDENTITY_KEY')
$env:AI_SQLGEN_TOKEN = Get-Content (Join-Path $env:TEMP 'erp_sqlgen_token.txt')
$env:PYTHONPATH = 'src'
$env:AI_SERVICE_ENV = 'development'; $env:AI_SERVICE_PORT = '8002'
$env:AI_SERVICE_EVAL_MODE = '1'; $env:AI_SERVICE_EVAL_REAL_DATA = '1'; $env:AI_SERVICE_EVAL_ALLOWED_USER_IDS = '1'
$env:AI_SERVICE_DIAGNOSTICS = '1'
$env:AI_SQL_GENERATOR = 'xiyansql'; $env:AI_SQLGEN_URL = 'http://127.0.0.1:8011'
$env:AI_SQLGEN_ADAPTER = if ($Adaptador -eq 'v21') { 'xiyansql_v21_struct_qv_constant_s42_exploratorio' } elseif ($Adaptador -eq 'base') { 'xiyansql_base_sin_lora' } else { 'xiyansql_v17_json_v10_balanced_full' }
$env:AI_SQL_EXECUTOR = 'postgres_readonly'; $env:AI_LLM_PROVIDER = 'openai'
$env:AI_SQLGEN_TIMEOUT_S = '15'; $env:AI_LLM_TIMEOUT_S = '15'; $env:AI_LLM_REASONING_EFFORT = 'low'
$env:AI_LLM_PRICE_INPUT_PER_1K_USD = '0.00011'; $env:AI_LLM_PRICE_OUTPUT_PER_1K_USD = '0.00055'
$env:AI_LLM_MAX_COST_PER_REQUEST_USD = '0.005'; $env:AI_LLM_MONTHLY_LIMIT_USD = '2.00'
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:AI_PERF_CONSOLE = '0'; $env:AI_PERF_OPT = '1'; $env:AI_LLM_EXPLAIN_REASONING_EFFORT = 'low'; $env:AI_PERF_CACHE = '0'

$res = Join-Path $raiz "eval\sql\results\$Salida"
# Entrada sin Gold: por defecto la de los 60 (solo lectura); -Entrada es un archivo dentro de la carpeta de salida.
$entrada = if ($Entrada) { Join-Path $res $Entrada } else { Join-Path $raiz 'eval\sql\results\modelo_r_60\casos_60_entrada.json' }
$argsPy = @('scripts\eval\ejecutar_modelo_r_60.py', '--entrada', $entrada, '--salida', $res, '--resultados', $Resultados)
if ($Solo) { $argsPy += @('--solo', $Solo) }
.venv\Scripts\python.exe @argsPy
exit $LASTEXITCODE
