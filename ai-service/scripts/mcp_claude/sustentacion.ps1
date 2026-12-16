# Sustentación: ERP Modelo R y ERP Claude en Claude Desktop (stdio, sin túnel ni endpoints públicos).
# Reutiliza scripts\presentacion\presentacion.ps1 (XiYanSQL + FastAPI, Neon de solo lectura). Ejecutar desde ai-service\.
#
#   .\scripts\mcp_claude\sustentacion.ps1 estado      # solo lectura: puertos, FastAPI y permisos de ERP Claude (operativo)
#   .\scripts\mcp_claude\sustentacion.ps1 iniciar     # XiYanSQL y FastAPI (perfil final) en ventanas visibles + estado
#   .\scripts\mcp_claude\sustentacion.ps1 detener     # indica qué cerrar; no mata procesos por puerto
#   .\scripts\mcp_claude\sustentacion.ps1 evaluacion  # además enciende la BD congelada 5466 (modo evaluación)
#   .\scripts\mcp_claude\sustentacion.ps1 remoto [-Publico]  # Claude.ai: sincronización Neon→copia restringida + ERP Claude HTTP 8101
#   .\scripts\mcp_claude\sustentacion.ps1 detener-remoto     # detiene ERP Claude HTTP (PID verificado)
#   Modelo R en Claude.ai: presentacion.ps1 tunel / publicar -Url https://mcp.modelorerp.dev/mcp / apagar (sin cambios)
#
# Claude Desktop lanza y cierra por sí mismo los dos MCP (stdio). Nunca muestra credenciales.
param([Parameter(Mandatory = $true, Position = 0)][ValidateSet('estado', 'iniciar', 'detener', 'evaluacion', 'remoto', 'detener-remoto')][string]$Paso, [switch]$Publico)
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $servicio
$p = Join-Path $servicio 'scripts\presentacion\presentacion.ps1'
$bdWsl = 'cd "/mnt/d/Study/Taller Integrador I/ERP_with_LoRA/ai-service/scripts/mcp_claude" && ~/erp_eval_pg/venv/bin/python preparar_bd.py'

function Escucha([int]$puerto) { [bool](Get-NetTCPConnection -State Listen -LocalPort $puerto -ErrorAction SilentlyContinue) }

function Estado {
    foreach ($s in @(@{n = 'XiYanSQL (Modelo R)'; p = 8011 }, @{n = 'FastAPI (Modelo R)'; p = 8002 }, @{n = 'BD congelada (evaluación)'; p = 5466 })) {
        Write-Host ("{0,-28} {1,5}  {2}" -f $s.n, $s.p, $(if (Escucha $s.p) { 'en marcha' } else { 'detenido' }))
    }
    if (Escucha 8002) {
        try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 'http://127.0.0.1:8002/v1/health'; Write-Host "FastAPI /v1/health: $($r.StatusCode)" }
        catch { Write-Host 'FastAPI /v1/health: sin respuesta' -ForegroundColor Yellow }
    }
    $env:PYTHONPATH = 'src'; $env:PYTHONIOENCODING = 'utf-8'; $env:MCP_CLAUDE_MODE = 'operativo'; $env:MCP_CLAUDE_EXCEPCION_DEMO = 'xiyansql_readonly'
    Write-Host 'ERP Claude (operativo, Neon):' -NoNewline
    $ErrorActionPreference = 'Continue'
    & .\.venv-mcp-claude\Scripts\python.exe -m ai_service.mcp_claude --verificar 2>$null
    $ErrorActionPreference = 'Stop'
    Remove-Item Env:MCP_CLAUDE_MODE, Env:MCP_CLAUDE_EXCEPCION_DEMO
}

switch ($Paso) {
    'estado' { Estado }
    'iniciar' {
        if ((Escucha 8002) -and (Escucha 8011)) { Write-Host 'Modelo R ya está en marcha.' }
        else { & $p servicios -Perfil final }
        Estado
        Write-Host 'Claude Code (raiz del repo):  $env:MCP_TIMEOUT = ''120000''; claude   -> /mcp: erp-modelo-r y erp-claude (Neon)' -ForegroundColor Green
    }
    'evaluacion' {
        if (-not (Escucha 5466)) { wsl -e bash -c "$bdWsl iniciar" }
        Estado
    }
    'remoto' {
        if (-not (Escucha 5466)) { wsl -e bash -c "$bdWsl iniciar" }
        $sync = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'sincronizar_vivo\.py' }
        if (-not $sync) {   # copia restringida de Neon (solo columnas autorizadas), cada 60 s, en su ventana visible
            Start-Process powershell -ArgumentList '-NoExit', '-Command', "`$host.UI.RawUI.WindowTitle='ERP Claude - sincronizacion Neon'; Set-Location '$servicio'; `$env:PYTHONIOENCODING='utf-8'; .\.venv-mcp-claude\Scripts\python.exe scripts\mcp_claude\sincronizar_vivo.py --intervalo 60"
            Write-Host 'Sincronizacion iniciada (primera copia ~20 s).'; Start-Sleep -Seconds 25
        }
        & (Join-Path $PSScriptRoot 'iniciar_mcp_claude.ps1') -Perfil $(if ($Publico) { 'publico' } else { 'local' })
    }
    'detener-remoto' { & (Join-Path $PSScriptRoot 'detener_mcp_claude.ps1') }
    'detener' {
        Write-Host '1. Cierra Claude Desktop (stdio). Remoto: sustentacion.ps1 detener-remoto, presentacion.ps1 apagar y cierra la ventana de sincronizacion.'
        Write-Host '2. En las ventanas "FastAPI" y "XiYanSQL" que abrió iniciar, pulsa Ctrl+C.'
        if (Escucha 5466) { Write-Host ("3. BD congelada:  wsl -e bash -c '{0} detener'" -f $bdWsl) }
    }
}
