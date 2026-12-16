# Arranca el servicio de inferencia XiYanSQL + QLoRA v1.7 en WSL (:8011), como guia_demostracion.md §1, con los
# indicadores de rendimiento del servidor (por defecto, todos desactivados = comportamiento previo).
#
#   powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_xiyan.ps1                       # base
#   powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_xiyan.ps1 -Warmup -QueueWait 10 # optimizado
#   powershell -ExecutionPolicy Bypass -File scripts\perf\iniciar_xiyan.ps1 -Warmup -QueueWait 10 -PromptLookup 10
#
# Genera un token nuevo de 32 bytes (no se muestra), lo pasa a WSL por WSLENV y lo deja en %TEMP% para ai-service.
param(
    # v21: QLoRA v2.1 (enlaces en ~/modelos/modelo_r_adapters). Sin QLoRA (solo evaluación):
    #   base: XiYanSQL sin cargar LoRA, tokenizador de la caché del modelo base (xiyansql_base_sin_lora).
    #   sin_adaptador: XiYanSQL sin cargar LoRA, tokenizador y plantilla de v1.7 (xiyansql_base_sin_adaptador);
    #   es el modo de las ablaciones publicadas.
    [ValidateSet('v17', 'v21', 'base', 'sin_adaptador')][string]$Adaptador = 'v17',
    [ValidateRange(0, 20)][int]$PromptLookup = 0,
    [switch]$Warmup,
    [ValidateRange(0, 30)][int]$QueueWait = 0,
    # Solo experimentos medidos (rag_actualizacion): longitud total prompt + salida. 0 = perfil estable (1024).
    [ValidateSet(0, 1280, 1792, 2304)][int]$MaxTotalTokens = 0  # entrada 1024 / 1536 / 2048 + 256 de salida
)
$ErrorActionPreference = 'Stop'
$b = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
$env:XIYAN_SERVER_TOKEN = ($b | ForEach-Object { $_.ToString('x2') }) -join ''
$env:XIYAN_PROMPT_LOOKUP = "$PromptLookup"
$env:XIYAN_WARMUP = if ($Warmup) { '1' } else { '0' }
$env:XIYAN_QUEUE_WAIT_S = "$QueueWait"
$adaptadores = @{
    'v17' = @('xiyansql_v17_json_v10_balanced_full', '/home/ronaldo/proyectos/modeloQLoRA/outputs/adapters')
    'v21' = @('xiyansql_v21_struct_qv_constant_s42_exploratorio', '/home/ronaldo/modelos/modelo_r_adapters')
    'base' = @('xiyansql_base_sin_lora', '')
}
if ($Adaptador -eq 'sin_adaptador') {
    $env:XIYAN_ADAPTER_ID = 'xiyansql_base_sin_adaptador'
    $env:XIYAN_ADAPTER_DIR = "$($adaptadores['v17'][1])/$($adaptadores['v17'][0])"
} else {
    $env:XIYAN_ADAPTER_ID = $adaptadores[$Adaptador][0]
    $env:XIYAN_ADAPTER_DIR = if ($adaptadores[$Adaptador][1]) { "$($adaptadores[$Adaptador][1])/$($env:XIYAN_ADAPTER_ID)" } else { '' }
}
$env:WSLENV = 'XIYAN_SERVER_TOKEN:XIYAN_PROMPT_LOOKUP:XIYAN_WARMUP:XIYAN_QUEUE_WAIT_S:XIYAN_ADAPTER_ID:XIYAN_ADAPTER_DIR'
if ($MaxTotalTokens -gt 0) {
    $env:XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS = "$MaxTotalTokens"
    $env:WSLENV += ':XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS'
    Write-Host "[MODEL] EXPERIMENTO: longitud total $MaxTotalTokens tokens (perfil estable: 1024)"
}
Set-Content -Path (Join-Path $env:TEMP 'erp_sqlgen_token.txt') -Value $env:XIYAN_SERVER_TOKEN -NoNewline
Write-Host "[MODEL] XiYanSQL: adaptador=$($env:XIYAN_ADAPTER_ID) prompt_lookup=$PromptLookup warmup=$($env:XIYAN_WARMUP) espera_cola=$QueueWait s (token nuevo, no mostrado)"

wsl --cd "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/ai-service" -e bash -c '
  export XIYAN_SERVER_ENV=development
  export HF_HUB_CACHE=/home/ronaldo/modelos/huggingface-hub
  export PYTHONPATH=src:.
  exec /home/ronaldo/proyectos/modeloQLoRA/venvQLoRA/bin/python -m inference_server.main'
