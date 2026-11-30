# Administración de claves demo del MCP (método B, adicional a WorkOS OAuth). Nunca muestra valores de claves.
# Los cambios de estado surten efecto al instante: NO hace falta reiniciar el MCP, XiYanSQL ni AI Service.
#   .\scripts\mcp\claves_demo.ps1 listar
#   .\scripts\mcp\claves_demo.ps1 activar    -Id docente [-TtlHoras 24]
#   .\scripts\mcp\claves_demo.ps1 desactivar -Id docente
#   .\scripts\mcp\claves_demo.ps1 revocar    -Id docente
#   .\scripts\mcp\claves_demo.ps1 copiar     -Id docente          # al portapapeles, para entregarla en privado
#   .\scripts\mcp\claves_demo.ps1 crear      -Id evaluador2 -Etiqueta "Evaluador 2" -UsuarioErp 90003 [-TtlHoras 24]
#   .\scripts\mcp\claves_demo.ps1 pruebas                         # pruebas en vivo (docente debe estar inactiva)
#   .\scripts\mcp\claves_demo.ps1 oauth                           # WorkOS OAuth sigue habilitado (16/16)
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('listar', 'activar', 'desactivar', 'revocar', 'copiar', 'crear', 'pruebas', 'oauth')][string]$Accion,
    [string]$Id = '',
    [double]$TtlHoras = 0,
    [string]$Etiqueta = '',
    [int]$UsuarioErp = 0,
    [string]$Modulos = 'ventas,productos,inventario,caja'
)
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $servicio
$env:PYTHONPATH = 'src'
$py = Join-Path $servicio '.venv-mcp\Scripts\python.exe'
$cli = @('-m', 'ai_service.mcp_server.claves_demo')
switch ($Accion) {
    'listar' { & $py @cli listar }
    { $_ -in 'activar', 'desactivar', 'revocar', 'copiar' } {
        if (-not $Id) { throw "Falta -Id." }
        if ($Accion -eq 'revocar') {
            $ok = Read-Host "Revocar '$Id' es DEFINITIVO (se borra su valor). Escribe el id para confirmar"
            if ($ok -ne $Id) { Write-Host "Cancelado."; exit 1 }
        }
        $extra = if ($Accion -eq 'activar' -and $TtlHoras -gt 0) { @('--ttl-horas', "$TtlHoras") } else { @() }
        & $py @cli $Accion --id $Id @extra
        & $py @cli listar
    }
    'crear' {
        if (-not $Id -or -not $Etiqueta -or $UsuarioErp -le 0) { throw "crear exige -Id, -Etiqueta y -UsuarioErp (añádelo también a AI_MCP_ALLOWED_USER_IDS y a -UsuarioEvaluador)." }
        $ttl = if ($TtlHoras -gt 0) { $TtlHoras } else { 24 }
        & $py @cli crear --id $Id --etiqueta $Etiqueta --usuario-erp $UsuarioErp --modulos $Modulos --ttl-horas $ttl
    }
    'pruebas' { & $py -m ai_service.mcp_server.pruebas_claves_demo }
    'oauth' {
        & $py -m ai_service.mcp_server.pruebas_oauth 2>$null
        Get-Content (Get-Content "$env:LOCALAPPDATA\erp-mcp\mcp.pid.json" -Raw | ConvertFrom-Json).registro -Encoding UTF8 |
            Select-String 'OAuth: emisor|CLAVES DEMO' | Select-Object -Last 2 | ForEach-Object { $_.Line }
    }
}
exit $LASTEXITCODE
