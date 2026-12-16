# Arranca ERP Claude (Streamable HTTP, siempre en 127.0.0.1:8101; generado desde scripts\mcp\iniciar_mcp.ps1) y registra sus PID para detenerlo
# después con detener_mcp.ps1, que los vuelve a verificar antes de parar nada.
#
#   powershell -ExecutionPolicy Bypass -File scripts\mcp\iniciar_mcp.ps1                  # perfil local (MCP-07/08.2)
#   powershell -ExecutionPolicy Bypass -File scripts\mcp\iniciar_mcp.ps1 -Perfil publico   # solo con autorización (MCP-08.4)
#
# - local:   fuerza MCP_PUBLIC_ENABLED=0 en ESTE proceso; con una audiencia https en .env.mcp el servidor no arranca.
# - publico: fuerza MCP_PUBLIC_ENABLED=1; el servidor exige audiencia https exacta, fuente 'vista' y el resto de
#            condiciones de config.load_public_profile. Este script NO abre ningún túnel ni puerto público.
# Configuración: ai-service\.env.mcp (operador) y ai-service\.env (secretos, nunca se muestran).
# Registro: %LOCALAPPDATA%\erp-mcp\logs\mcp-<fecha>.log (sin tokens ni preguntas). Estado: %LOCALAPPDATA%\erp-mcp\mcp.pid.json
param(
    [ValidateSet('local', 'publico')][string]$Perfil = 'local',
    [ValidateRange(5, 120)][int]$EsperaSegundos = 30
)
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $servicio
$puerto = 8101
$estado = Join-Path $env:LOCALAPPDATA 'erp-mcp\mcp-claude.pid.json'
$logs = Join-Path $env:LOCALAPPDATA 'erp-mcp\logs'
New-Item -ItemType Directory -Force $logs | Out-Null

$python = Join-Path $servicio '.venv-mcp-claude\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "No existe .venv-mcp-claude." }
if (Test-Path $estado) {
    $previo = Get-Content $estado -Raw | ConvertFrom-Json
    if (Get-Process -Id $previo.servidor_pid -ErrorAction SilentlyContinue) {
        throw "Ya hay un servidor MCP registrado (PID $($previo.servidor_pid)). Detenlo con detener_mcp_claude.ps1."
    }
    Remove-Item $estado  # estado huérfano: el proceso ya no existe
}
if (Get-NetTCPConnection -State Listen -LocalPort $puerto -ErrorAction SilentlyContinue) {
    throw "El puerto $puerto ya está en uso por otro proceso; no se arranca un duplicado."
}

$env:PYTHONPATH = 'src'
$env:PYTHONIOENCODING = 'utf-8'
$env:MCP_CLAUDE_PUBLIC_ENABLED = if ($Perfil -eq 'publico') { '1' } else { '0' }
$fecha = Get-Date -Format 'yyyyMMdd-HHmmss'
$log = Join-Path $logs "mcp-claude-$fecha.log"
$salida = Join-Path $logs "mcp-claude-$fecha.stdout.log"
$lanzador = Start-Process -FilePath $python -ArgumentList '-m', 'ai_service.mcp_claude', '--transport', 'http' `
    -WorkingDirectory $servicio -RedirectStandardError $log -RedirectStandardOutput $salida -WindowStyle Hidden -PassThru

# El python.exe del venv es un lanzador: el que escucha es su proceso hijo. Se espera a que escuche.
$limite = (Get-Date).AddSeconds($EsperaSegundos)
$escucha = $null
while (-not $escucha -and (Get-Date) -lt $limite) {
    if ($lanzador.HasExited) { break }
    Start-Sleep -Milliseconds 500
    $escucha = Get-NetTCPConnection -State Listen -LocalPort $puerto -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $escucha) {
    Write-Host "[MCP-CLAUDE] el servidor no llegó a escuchar; últimas líneas del registro:"
    Get-Content $log -Tail 15 -Encoding UTF8 -ErrorAction SilentlyContinue
    if (-not $lanzador.HasExited) { Stop-Process -Id $lanzador.Id -Confirm:$false }
    exit 2
}
$servidor = Get-CimInstance Win32_Process -Filter "ProcessId=$($escucha.OwningProcess)"
$padre = Get-CimInstance Win32_Process -Filter "ProcessId=$($lanzador.Id)"
if ($escucha.LocalAddress -ne '127.0.0.1') { throw "El servidor escucha en $($escucha.LocalAddress), no en 127.0.0.1." }
if ($servidor.ParentProcessId -ne $lanzador.Id -and $servidor.ProcessId -ne $lanzador.Id) {
    throw "El proceso que escucha en $puerto (PID $($servidor.ProcessId)) no es el que se acaba de lanzar."
}
@{
    perfil         = $Perfil
    servidor_pid   = $servidor.ProcessId
    servidor_desde = $servidor.CreationDate.ToString('o')
    lanzador_pid   = $padre.ProcessId
    lanzador_desde = $padre.CreationDate.ToString('o')
    puerto         = $puerto
    registro       = $log
} | ConvertTo-Json | Set-Content -Encoding utf8 $estado

try { $salud = (Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:$puerto/health").StatusCode } catch { $salud = 'sin respuesta' }
Write-Host "[MCP-CLAUDE] perfil=$Perfil | 127.0.0.1:$puerto | PID servidor $($servidor.ProcessId) (lanzador $($padre.ProcessId)) | /health $salud"
Write-Host "[MCP-CLAUDE] registro: $log"
Write-Host "[MCP-CLAUDE] ver en vivo:  Get-Content '$log' -Wait -Tail 20 -Encoding UTF8"
Write-Host "[MCP-CLAUDE] detener:      powershell -ExecutionPolicy Bypass -File scripts\mcp_claude\detener_mcp_claude.ps1"
Get-Content $log -Tail 6 -Encoding UTF8
