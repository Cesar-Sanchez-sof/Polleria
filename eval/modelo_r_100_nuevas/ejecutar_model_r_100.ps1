param(
    [Parameter(Mandatory = $true)][ValidateSet('lora', 'base')][string]$Modelo,
    [string]$Solo = ''
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$root = (Resolve-Path (Join-Path $here '..\..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$verifier = Join-Path $here 'verificar_base.py'
& $python $verifier
if ($LASTEXITCODE -ne 0) { throw 'La base o el sello no coinciden; no se inicia la evaluación.' }

$adapter = if ($Modelo -eq 'base') { 'base' } else { 'v17' }
$runName = if ($Modelo -eq 'base') { 'modelo_r_100_base' } else { 'modelo_r_100_lora' }
$runDir = Join-Path $root "eval\sql\results\$runName"
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
Copy-Item -LiteralPath (Join-Path $here 'entrada.json') -Destination (Join-Path $runDir 'entrada.json') -Force
$runner = Join-Path $root 'ai-service\scripts\eval\ejecutar_modelo_r_60.ps1'
$runArgs = @('-ExecutionPolicy', 'Bypass', '-File', $runner, '-Adaptador', $adapter,
             '-Salida', $runName, '-Entrada', 'entrada.json', '-Resultados', 'resultados_100.jsonl')
if ($Solo) { $runArgs += @('-Solo', $Solo) }
& powershell @runArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python $verifier
if ($LASTEXITCODE -ne 0) { throw 'La base cambió durante la corrida; los resultados no se comparan como válidos.' }

$compare = Join-Path $here 'comparar_modelo_r.py'
$comparison = Join-Path $runDir 'comparacion_100.json'
& $python $compare '--resultados' (Join-Path $runDir 'resultados_100.jsonl') '--salida' $comparison
exit $LASTEXITCODE
