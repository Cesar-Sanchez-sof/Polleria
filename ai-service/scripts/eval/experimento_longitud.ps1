# Experimento de longitud del prompt de XiYanSQL (QLoRA v1.7 sin cambios) sobre eval/modelo_r_rag_v2 (desarrollo, 29).
# Reutiliza las interpretaciones grabadas de optimizacion_rag_v2: todas las variantes parten de la MISMA interpretación.
#   -Total 1024 (entrada 768, perfil estable) | 1280 (1024) | 1792 (1536) | 2304 (2048). El servidor XiYanSQL debe estar
#   iniciado con el mismo valor (iniciar_xiyan.ps1 -MaxTotalTokens; 0 = 1024).
#   -Variante v1  : sin contexto RAG (control: efecto de solo permitir prompts más largos)
#   -Variante v21 : corpus v2.1 con inyección directa en el prompt de la ruta libre (k crece con el presupuesto)
param([ValidateSet(1024, 1280, 1792, 2304)][int]$Total = 1024, [ValidateSet('v1', 'v21')][string]$Variante = 'v21')
$ErrorActionPreference = 'Continue'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$salida = 'rag_actualizacion\longitud'
$dir = Join-Path $raiz "eval\sql\results\$salida"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $raiz 'eval\modelo_r_rag_v2\entrada_desarrollo.json') (Join-Path $dir 'entrada.json') -Force
foreach ($n in 'AI_RAG_CORPUS', 'AI_RAG_SQL_K', 'AI_RAG_INTERPRETER', 'XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS', 'AI_TRACE_FILE') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
$env:AI_METRICS_CATALOG = '1'; $env:AI_PERIOD_YEAR = '1'; $env:AI_SEMANTIC_REPAIR = '1'; $env:AI_EXPLAIN_CONTEXT = '1'
$k = @{ 1024 = '4'; 1280 = '6'; 1792 = '8'; 2304 = '10' }[$Total]
if ($Variante -eq 'v21') { $env:AI_RAG_CORPUS = 'v21'; $env:AI_RAG_SQL_K = $k }
if ($Total -ne 1024) { $env:XIYAN_EXPERIMENTAL_MAX_TOTAL_TOKENS = "$Total" }
# Interpretaciones grabadas en la primera corrida de este experimento (L1024_v1); el archivo histórico no se toca.
$env:AI_EVAL_LLM_REPLAY = Join-Path $dir 'llm_grabado.jsonl'
$nombre = "L$($Total)_$Variante"
$env:AI_TRACE_FILE = Join-Path $dir "trazas_$nombre.jsonl"
powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$nombre.jsonl" 2>$null | Select-String 'ABORTO'
$env:PYTHONUTF8 = '1'
.venv\Scripts\python.exe scripts\eval\evaluar_rag_v2.py --resultados (Join-Path $dir "$nombre.jsonl") --trazas (Join-Path $dir "trazas_$nombre.jsonl") `
    --referencias (Join-Path $raiz 'eval\modelo_r_rag_v2\referencias_desarrollo.json') --salida (Join-Path $dir "eval_$nombre.json")
