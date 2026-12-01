# Ablación del contexto RAG de la ruta libre (optimización RAG v2) sobre eval/modelo_r_rag_v2 (pipeline real, XiYanSQL v1.7).
#   powershell -ExecutionPolicy Bypass -File scripts\eval\ablacion_rag_v2.ps1 [-Particion desarrollo] [-Configs A,B,C] [-Grabadas 1]
# Todas las configuraciones parten de la versión final anterior (banderas D: catálogo, año, reparación, contexto de explicación).
#   A: RAG v1 (evidencia actual)   B: v2 top-k sin filtros (k=4)   C: v2 subordinado al plan, orden de recuperación (k=4)
#   C2 / C6: igual con k=2 / k=6   P: v2 con prioridad por tipo (k=4; descartada en la medición local)
# -Grabadas 1: interpretaciones y explicaciones grabadas compartidas (AI_EVAL_LLM_REPLAY); la primera corrida las graba.
param([ValidateSet('desarrollo', 'reservado')][string]$Particion = 'desarrollo', [string[]]$Configs = @('A', 'B', 'C'),
      [string]$Grabadas = '1')
$ErrorActionPreference = 'Continue'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
Set-Location $servicio
$Configs = @($Configs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$salida = "optimizacion_rag_v2\ablacion_$Particion"
$dir = Join-Path $raiz "eval\sql\results\$salida"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item (Join-Path $raiz "eval\modelo_r_rag_v2\entrada_$Particion.json") (Join-Path $dir 'entrada.json') -Force
$base = @{ AI_METRICS_CATALOG = '1'; AI_PERIOD_YEAR = '1'; AI_SEMANTIC_REPAIR = '1'; AI_EXPLAIN_CONTEXT = '1' }
$rag = @{
    'A'  = @{}
    'A2' = @{}  # A repetida con interpretaciones grabadas: latencia comparable y control de determinismo
    'B'  = @{ AI_RAG_CORPUS = 'v2_naive'; AI_RAG_SQL_K = '4' }
    'C'  = @{ AI_RAG_CORPUS = 'v2'; AI_RAG_SQL_K = '4' }
    'C2' = @{ AI_RAG_CORPUS = 'v2'; AI_RAG_SQL_K = '2' }
    'C6' = @{ AI_RAG_CORPUS = 'v2'; AI_RAG_SQL_K = '6' }
    'P'  = @{ AI_RAG_CORPUS = 'v2_prio'; AI_RAG_SQL_K = '4' }
}
foreach ($c in $Configs) {
    foreach ($n in 'AI_METRICS_CATALOG', 'AI_PERIOD_YEAR', 'AI_SEMANTIC_REPAIR', 'AI_EXPLAIN_CONTEXT', 'AI_TRACE_FILE',
                   'AI_RAG_CORPUS', 'AI_RAG_SQL_K', 'AI_EVAL_LLM_REPLAY') { Remove-Item "Env:$n" -ErrorAction SilentlyContinue }
    foreach ($kv in $base.GetEnumerator() + $rag[$c].GetEnumerator()) { [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process') }
    $env:AI_TRACE_FILE = Join-Path $dir "trazas_$c.jsonl"
    if ($Grabadas -eq '1') { $env:AI_EVAL_LLM_REPLAY = Join-Path $raiz 'eval\sql\results\optimizacion_rag_v2\llm_grabado.jsonl' }
    Write-Host "== Configuración $c ($Particion)"
    powershell -ExecutionPolicy Bypass -File scripts\eval\ejecutar_modelo_r_60.ps1 -Salida $salida -Entrada entrada.json -Resultados "$c.jsonl" 2>$null | Select-String 'RAG-|ABORTO'
    .venv\Scripts\python.exe scripts\eval\evaluar_rag_v2.py --resultados (Join-Path $dir "$c.jsonl") --trazas (Join-Path $dir "trazas_$c.jsonl") `
        --referencias (Join-Path $raiz "eval\modelo_r_rag_v2\referencias_$Particion.json") --salida (Join-Path $dir "eval_$c.json")
}
Write-Host "Ablación terminada: $dir"
