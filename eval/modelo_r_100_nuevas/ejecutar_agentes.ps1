param(
    [Parameter(Mandatory = $true)][ValidateSet('gemini', 'groq', 'all')][string]$Proveedor,
    [int]$Reporte = 1,
    [int]$Desde = 1,
    [int]$Limite = 100
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$root = (Resolve-Path (Join-Path $here '..\..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
& $python (Join-Path $here 'verificar_base.py')
if ($LASTEXITCODE -ne 0) { throw 'La base o el sello no coinciden; no se inicia la evaluación.' }

$runner = Join-Path $root 'test\agents\text-to-sql\evaluate_agents.py'
$reports = Join-Path $here 'resultados\agentes'
$runnerArgs = @('--provider', $Proveedor, '--report-number', $Reporte,
                '--cases-file', (Join-Path $here 'entrada.json'),
                '--referencias-file', (Join-Path $here 'referencias.json'),
                '--reports-dir', $reports, '--start-at', $Desde, '--limit', $Limite,
                '--seed', '20261215')
& $python $runner @runnerArgs
$evaluationExit = $LASTEXITCODE
& $python (Join-Path $here 'verificar_base.py')
if ($LASTEXITCODE -ne 0) { throw 'La base cambió durante la corrida; los resultados no se comparan como válidos.' }
exit $evaluationExit
