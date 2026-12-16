# Arranca ai-service (Windows, :8002) con el perfil de evaluación del runbook (guia_demostracion.md §2) y las
# optimizaciones de rendimiento DESACTIVADAS (-Modo base) o ACTIVADAS (-Modo optimizado).
#
#   powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_ai_service.ps1 -Modo base -UsuarioEvaluador <id>
#   powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador <id>
#   ... -Modo optimizado -Cache                 # además, cachés deterministas (medición aparte)
#   ... -Modo optimizado -ExplainEffort low     # si el modelo no admite 'minimal'
#   ... -Perfil final                           # configuración recomendada de Modelo R (consolidada + AI_ROBUST)
#   ... -Perfil final -Componentes contable,interprete   # activación progresiva (orden en perfiles_modelo_r.json:
#       contable, interprete, integral, compuestas, robustez, definiciones)
#
# Perfiles (scripts\perf\perfiles_modelo_r.json): 'estable' (por defecto) reproduce el comportamiento anterior y
# BORRA del proceso cualquier bandera heredada (mejoras, experimentos, reproducción de evaluación, trazas a archivo);
# 'final' borra lo mismo y fija solo las banderas de los componentes elegidos (todos por defecto).
#
# Credenciales: AI_SERVICE_INTERNAL_TOKEN y AI_ASSISTANT_AUDIT_HMAC_KEY de ai-service\.env; AI_ASSISTANT_IDENTITY_KEY
# del .env.local de la raíz (la que firma el proxy del ERP y usa el benchmark). Se copian al entorno de ESTE proceso
# sin mostrarse. El resto (OPENAI_*, DATABASE_URL_READONLY, ZILLIZ_*, AI_RAG_*) lo lee el servicio de ai-service\.env.
param(
    [Parameter(Mandatory = $true)][ValidateSet('base', 'optimizado')][string]$Modo,
    [Parameter(Mandatory = $true)][ValidatePattern('^\d+(,\d+)*$')][string]$UsuarioEvaluador,   # uno o varios ids: 1 o 1,90001,90002
    [switch]$Cache,
    [ValidateSet('minimal', 'low', 'medium', 'high')][string]$ExplainEffort = 'minimal',
    [ValidateSet('v17', 'v21', 'base')][string]$Adaptador = 'v17',   # debe coincidir con el de iniciar_xiyan.ps1
    [ValidateSet('estable', 'final')][string]$Perfil = 'estable',
    [string[]]$Componentes = @(),   # solo con -Perfil final; vacío = todos
    [switch]$SoloVerificar
)
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio

function Copiar-Claves([string]$archivo, [string[]]$nombres) {
    if (-not (Test-Path $archivo)) { throw "No existe $archivo" }
    foreach ($linea in Get-Content $archivo) {
        foreach ($nombre in $nombres) {
            if ($linea -match "^\s*$nombre\s*=\s*(.+?)\s*$") {
                [Environment]::SetEnvironmentVariable($nombre, $Matches[1].Trim('"', "'"), 'Process')
            }
        }
    }
}
Copiar-Claves (Join-Path $servicio '.env') @('AI_SERVICE_INTERNAL_TOKEN', 'AI_ASSISTANT_AUDIT_HMAC_KEY')
Copiar-Claves (Join-Path $raiz '.env.local') @('AI_ASSISTANT_IDENTITY_KEY')
$tokenFile = Join-Path $env:TEMP 'erp_sqlgen_token.txt'
if (Test-Path $tokenFile) {
    $env:AI_SQLGEN_TOKEN = Get-Content $tokenFile
} elseif ($SoloVerificar) {
    $env:AI_SQLGEN_TOKEN = -join ((1..64) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) })  # solo para validar
} else {
    throw "Falta ${tokenFile}: arranca primero el servicio XiYanSQL (iniciar_xiyan.ps1)."
}

$env:PYTHONPATH = 'src'
$env:AI_SERVICE_ENV = 'development'
$env:AI_SERVICE_PORT = '8002'
$env:AI_SERVICE_EVAL_MODE = '1'
$env:AI_SERVICE_EVAL_REAL_DATA = '1'
$env:AI_SERVICE_EVAL_ALLOWED_USER_IDS = "$UsuarioEvaluador"
$env:AI_SERVICE_DIAGNOSTICS = '1'
$env:AI_SQL_GENERATOR = 'xiyansql'
$env:AI_SQLGEN_URL = 'http://127.0.0.1:8011'
$env:AI_SQLGEN_ADAPTER = if ($Adaptador -eq 'v21') { 'xiyansql_v21_struct_qv_constant_s42_exploratorio' } elseif ($Adaptador -eq 'base') { 'xiyansql_base_sin_lora' } else { 'xiyansql_v17_json_v10_balanced_full' }
$env:AI_SQL_EXECUTOR = 'postgres_readonly'
$env:AI_LLM_PROVIDER = 'openai'
$env:AI_SQLGEN_TIMEOUT_S = '15'
$env:AI_LLM_TIMEOUT_S = '15'
$env:AI_LLM_REASONING_EFFORT = 'low'
$env:AI_LLM_PRICE_INPUT_PER_1K_USD = '0.00011'
$env:AI_LLM_PRICE_OUTPUT_PER_1K_USD = '0.00055'
$env:AI_LLM_MAX_COST_PER_REQUEST_USD = '0.005'
$env:AI_LLM_MONTHLY_LIMIT_USD = '2.00'
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue   # el servicio exige una conexión de solo lectura distinta

# Registros [PERF]/[OPT] en ambos modos (para medir también la línea base).
$env:AI_PERF_CONSOLE = '1'
if ($Modo -eq 'optimizado') {
    $env:AI_PERF_OPT = '1'
    $env:AI_LLM_EXPLAIN_REASONING_EFFORT = $ExplainEffort
} else {
    $env:AI_PERF_OPT = '0'
    Remove-Item Env:AI_LLM_EXPLAIN_REASONING_EFFORT -ErrorAction SilentlyContinue  # explicar = 'low', como antes
}
$env:AI_PERF_CACHE = if ($Cache) { '1' } else { '0' }

# Perfil de Modelo R: limpia SIEMPRE las banderas heredadas y aplica solo las del perfil elegido.
$perfiles = Get-Content (Join-Path $PSScriptRoot 'perfiles_modelo_r.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($n in $perfiles.limpiar_siempre) { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
$Componentes = @($Componentes | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$conocidos = @($perfiles.componentes | ForEach-Object { $_.nombre })
if ($Perfil -eq 'estable' -and $Componentes.Count) { throw '-Componentes solo se admite con -Perfil final.' }
foreach ($c in $Componentes) { if ($conocidos -notcontains $c) { throw "Componente desconocido: $c (validos: $($conocidos -join ', '))" } }
$activos = @()
if ($Perfil -eq 'final') {
    foreach ($comp in $perfiles.componentes) {
        if ($Componentes.Count -and $Componentes -notcontains $comp.nombre) { continue }
        foreach ($b in $comp.banderas.PSObject.Properties) {
            $valor = $b.Value
            $previo = [Environment]::GetEnvironmentVariable($b.Name, 'Process')
            # Variables de lista (AI_ROBUST): varios componentes suman opciones en lugar de sustituirse.
            if ($previo -and @($perfiles.acumulables) -contains $b.Name) { $valor = "$previo,$valor" }
            [Environment]::SetEnvironmentVariable($b.Name, $valor, 'Process')
        }
        $activos += $comp.nombre
    }
}
Write-Host "[PERFIL] $Perfil componentes=$(if ($activos.Count) { $activos -join ',' } else { 'ninguno' })"

Write-Host "[OPT] ai-service adaptador=$($env:AI_SQLGEN_ADAPTER) modo=$Modo cache=$($env:AI_PERF_CACHE) explicar=$(if ($Modo -eq 'optimizado') { $ExplainEffort } else { 'low (igual que interpretar)' }) usuario evaluador=$UsuarioEvaluador"
Write-Host "[OPT] credenciales copiadas al proceso (valores no mostrados): token interno y HMAC de ai-service\.env; identidad de .env.local"
if ($SoloVerificar) {
    .venv\Scripts\python.exe -c "import os; from pathlib import Path; from ai_service.config.settings import load_service_settings; s = load_service_settings(os.environ, dotenv_path=Path('.env')); print('[OPT] configuración válida: perf_opt=%s perf_cache=%s perf_console=%s explicar=%s' % (s.perf_opt, s.perf_cache, s.perf_console, s.llm.explain_reasoning_effort)); print('[PERFIL] efectivo: catalogo=%s anio=%s reparacion=%s explicacion=%s interprete=%r integral=%s compuestas=%s rangos=%s robust=%s corpus=%s replay=%s traza=%s' % (s.metrics_catalog, s.period_year, s.semantic_repair, s.explain_context, s.rag_interpreter, sorted(s.integral), s.composite, s.period_ranges, sorted(s.robust), s.rag_corpus, s.eval_llm_replay, s.trace_file))"
    exit $LASTEXITCODE
}
.venv\Scripts\python.exe -m ai_service.main
