# Detiene SOLO el servidor MCP arrancado con iniciar_mcp_claude.ps1, tras verificar cada PID registrado:
# que existe, que su línea de órdenes es "-m ai_service.mcp_claude", que su hora de creación coincide con la
# registrada (un PID reutilizado por otro proceso no se toca) y que el servidor es quien escucha en el puerto.
# Si algo no coincide, no detiene nada e informa.
#
#   powershell -ExecutionPolicy Bypass -File scripts\mcp_claude\detener_mcp_claude.ps1               # verificar y detener
#   powershell -ExecutionPolicy Bypass -File scripts\mcp_claude\detener_mcp_claude.ps1 -SoloVerificar # solo mostrar qué se detendría
param([switch]$SoloVerificar)
$ErrorActionPreference = 'Stop'
$estado = Join-Path $env:LOCALAPPDATA 'erp-mcp\mcp-claude.pid.json'
if (-not (Test-Path $estado)) { Write-Host "[MCP-CLAUDE] no hay ningún servidor MCP registrado ($estado)."; exit 0 }
$registro = Get-Content $estado -Raw | ConvertFrom-Json

function Comprobar([int]$id, [string]$desde, [string]$papel) {
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id"
    if (-not $p) { return @{ ok = $false; vivo = $false; motivo = "$papel PID $id ya no existe" } }
    if ($p.CommandLine -notmatch '-m\s+ai_service\.mcp_claude(\s|$)') {
        return @{ ok = $false; vivo = $true; motivo = "$papel PID $id no es el servidor MCP (otra línea de órdenes)" }
    }
    if ($p.CreationDate.ToString('o') -ne $desde) {
        return @{ ok = $false; vivo = $true; motivo = "$papel PID $id fue reutilizado por otro proceso (hora distinta)" }
    }
    return @{ ok = $true; vivo = $true; motivo = "$papel PID $id verificado ($($p.Name))" }
}

$servidor = Comprobar $registro.servidor_pid $registro.servidor_desde 'servidor'
$lanzador = Comprobar $registro.lanzador_pid $registro.lanzador_desde 'lanzador'
$escucha = Get-NetTCPConnection -State Listen -LocalPort $registro.puerto -ErrorAction SilentlyContinue | Select-Object -First 1
$puertoOk = (-not $escucha) -or ($escucha.OwningProcess -eq $registro.servidor_pid)
Write-Host "[MCP-CLAUDE] perfil=$($registro.perfil) | $($servidor.motivo) | $($lanzador.motivo)"
Write-Host ("[MCP-CLAUDE] puerto {0}: {1}" -f $registro.puerto, $(if ($escucha) { "escucha PID $($escucha.OwningProcess)" } else { 'libre' }))

if (-not $puertoOk) { Write-Host "[MCP-CLAUDE] ABORTADO: otro proceso escucha en el puerto; no se detiene nada."; exit 2 }
foreach ($c in @($servidor, $lanzador)) {
    if ($c.vivo -and -not $c.ok) { Write-Host "[MCP-CLAUDE] ABORTADO: $($c.motivo); no se detiene nada."; exit 2 }
}
$objetivo = @()
if ($servidor.ok) { $objetivo += [int]$registro.servidor_pid }
if ($lanzador.ok) { $objetivo += [int]$registro.lanzador_pid }
if ($SoloVerificar) { Write-Host "[MCP-CLAUDE] se detendrían los PID: $($objetivo -join ', ') (nada detenido)"; exit 0 }

if ($objetivo.Count -gt 0) { Stop-Process -Id $objetivo -Confirm:$false }
Start-Sleep -Milliseconds 800
$sigue = Get-NetTCPConnection -State Listen -LocalPort $registro.puerto -ErrorAction SilentlyContinue
if ($sigue) { Write-Host "[MCP-CLAUDE] el puerto $($registro.puerto) sigue en uso; revisa manualmente."; exit 2 }
Remove-Item $estado
Write-Host "[MCP-CLAUDE] detenidos los PID $($objetivo -join ', '); puerto $($registro.puerto) libre."
