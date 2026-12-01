# Suite E2E del chatbot Modelo R contra los servicios ya en ejecución (:8002 y :8011, QLoRA v1.7).
#   powershell -ExecutionPolicy Bypass -File ai-service\scripts\eval\e2e_modelo_r.ps1
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raiz = Split-Path -Parent $servicio
$salida = Join-Path $raiz 'eval\sql\results\e2e_modelo_r'
$env:PYTHONPATH = Join-Path $servicio 'src'
& (Join-Path $servicio '.venv\Scripts\python.exe') (Join-Path $PSScriptRoot 'e2e_modelo_r.py') --salida $salida
exit $LASTEXITCODE
