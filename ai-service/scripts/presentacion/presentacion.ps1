# Presentación final: arranque y apagado coordinados del ERP (ngrok → FastAPI) y del MCP público (túnel de Cloudflare).
# Reutiliza scripts\perf\iniciar_xiyan.ps1, scripts\perf\iniciar_ai_service.ps1, scripts\mcp\iniciar_mcp.ps1 y
# scripts\mcp\detener_mcp.ps1. Ejecutar desde ai-service\, directamente en la terminal (sin "| ...").
#
#   .\scripts\presentacion\presentacion.ps1 estado                  # solo lectura: qué está en marcha
#   .\scripts\presentacion\presentacion.ps1 token [-Reemplazar]     # guarda el token del túnel con nombre (sin mostrarlo)
#   .\scripts\presentacion\presentacion.ps1 servicios [-ConNgrok]   # XiYanSQL, FastAPI (y ngrok) en ventanas visibles
#       [-Perfil estable|final] [-Componentes contable,interprete,...]  # perfil de Modelo R (por defecto 'estable')
#   .\scripts\presentacion\presentacion.ps1 tunel [-Rapido]         # túnel con nombre (URL fija) o Quick Tunnel; MCP DETENIDO
#   .\scripts\presentacion\presentacion.ps1 tunel -Recuperar        # registra el túnel con nombre ya abierto por 'tunel'
#   .\scripts\presentacion\presentacion.ps1 configurar -Url <url>   # con la URL registrada en WorkOS: .env.mcp + verificación
#   .\scripts\presentacion\presentacion.ps1 publicar -Url <url>     # arranca el MCP público (pide confirmar WorkOS)
#   .\scripts\presentacion\presentacion.ps1 apagar [-CerrarTunel]   # MCP y túnel; restaura .env.mcp (no toca ERP ni ngrok)
#
# Nunca arranca un servicio cuyo puerto ya escucha, solo detiene procesos con PID, línea de órdenes y hora de creación
# verificados, no muestra credenciales y no modifica Neon, WorkOS, Vercel ni ngrok. El token del túnel con nombre solo
# vive en $tokenTunel (fuera del repositorio, permisos solo del usuario) y cloudflared lo lee con --token-file: nunca
# aparece en argumentos, variables de entorno ni registros.
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('estado', 'token', 'servicios', 'tunel', 'configurar', 'publicar', 'apagar')][string]$Paso,
    [string]$Url,
    [switch]$ConNgrok,
    [switch]$CerrarTunel,
    [switch]$Rapido,
    [switch]$Recuperar,
    [switch]$Reemplazar,
    [ValidateSet('estable', 'final')][string]$Perfil = 'estable',   # perfiles: scripts\perf\perfiles_modelo_r.json
    [ValidatePattern('^$|^[a-z]+(,[a-z]+)*$')][string]$Componentes = ''
)
$ErrorActionPreference = 'Stop'
$servicio = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $servicio
$env:PYTHONPATH = 'src'
$env:PYTHONIOENCODING = 'utf-8'
$NGROK_URL = 'https://charlott-unflagitious-unselfishly.ngrok-free.dev'   # dominio fijo del proyecto (Vercel: AI_SERVICE_URL)
$CLOUDFLARED = 'C:\Program Files (x86)\cloudflared\cloudflared.exe'
$MCP_URL = 'https://mcp.modelorerp.dev'   # túnel con nombre modelo-r-mcp (Published application → http://127.0.0.1:8100)
$dir = Join-Path $env:LOCALAPPDATA 'erp-mcp'
$tokenTunel = Join-Path $dir 'cloudflared-modelo-r.token'
$tunelEstado = Join-Path $dir 'tunel.json'
$respaldo = Join-Path $dir 'respaldo-env-mcp-presentacion.txt'
$pyMcp = Join-Path $servicio '.venv-mcp\Scripts\python.exe'
New-Item -ItemType Directory -Force (Join-Path $dir 'logs') | Out-Null

function Escucha([int]$puerto) { Get-NetTCPConnection -State Listen -LocalPort $puerto -ErrorAction SilentlyContinue | Select-Object -First 1 }
function Ventana([string]$titulo, [string]$orden) {
    $cmd = "`$Host.UI.RawUI.WindowTitle = '$titulo'; Set-Location '$servicio'; $orden"
    Start-Process powershell -ArgumentList '-NoExit', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $cmd -PassThru
}
function Http([string]$uri, [hashtable]$cabeceras = @{}) {
    try { return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 15 -Uri $uri -Headers $cabeceras).StatusCode }
    catch { if ($_.Exception.Response) { return [int]$_.Exception.Response.StatusCode } return 0 }
}
function Esperar([scriptblock]$condicion, [int]$segundos) {
    $limite = (Get-Date).AddSeconds($segundos)
    while ((Get-Date) -lt $limite) { if (& $condicion) { return $true }; Start-Sleep -Seconds 2 }
    return $false
}
function NormalizarUrl([string]$u) { if (-not $u) { return $null }; return ($u.TrimEnd('/') -replace '/mcp$', '') }
function Tunel {
    # El cloudflared registrado por 'tunel', verificado por PID, hora de creación y línea de órdenes; si no, $null.
    # Quick Tunnel: origen exacto. Con nombre: --token-file con el archivo esperado y nunca --token en claro.
    if (-not (Test-Path $tunelEstado)) { return $null }
    $t = Get-Content $tunelEstado -Raw | ConvertFrom-Json
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($t.pid)"
    if (-not $p -or $p.Name -ne 'cloudflared.exe' -or $p.CreationDate.ToString('o') -ne $t.desde) { return $null }
    $orden = "$($p.CommandLine)"
    if ($t.tipo -eq 'nombre') {
        if (-not $orden.Contains("--token-file $tokenTunel") -or $orden -match '\s--token[\s=]') { return $null }
    } elseif ($orden -notmatch '--url http://127\.0\.0\.1:8100') { return $null }
    return $t
}
function ProblemaToken {
    # $null si el archivo del token existe y SOLO el usuario actual tiene acceso (sin herencia); si no, el motivo.
    if (-not (Test-Path $tokenTunel)) { return 'no existe (ejecuta el paso token)' }
    $acl = Get-Acl $tokenTunel
    $yo = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $reglas = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
    if (-not $acl.AreAccessRulesProtected) { return 'hereda permisos de la carpeta' }
    if (-not $reglas.Count -or @($reglas | Where-Object { $_.IdentityReference -ne $yo }).Count) { return 'otras cuentas tienen acceso' }
    return $null
}
function IdTunelToken([string]$archivo) {
    # Id del túnel contenido en el token (JSON base64 con a, t, s), sin mostrar ni conservar el secreto; $null si no es válido.
    try {
        $b64 = [IO.File]::ReadAllText($archivo).Trim().Replace('-', '+').Replace('_', '/')
        $b64 += '=' * ((4 - $b64.Length % 4) % 4)
        $j = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64)) | ConvertFrom-Json
        if ($j.a -and $j.s -and "$($j.t)" -match '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$') { return "$($j.t)" }
        return $null
    } catch { return $null }
    finally { $b64 = $null; $j = $null }
}
function Perfil {
    # Perfil efectivo de .env.mcp, sin valores secretos (audiencia, bandera y fuente).
    # En PowerShell 5.1, con 'Stop', cualquier línea de stderr de Python aborta el script.
    $ErrorActionPreference = 'Continue'
    $o =& $pyMcp -c "import os; from ai_service.mcp_server.config import *; h=load_http_settings(os.environ); o=load_oauth_settings(os.environ,h); p=load_public_profile(os.environ,h,o); print(o.resource if o else '-', bool(p.public_host), o.identity_source if o else '-')" 2>$null
    if (-not $o) { return @{ ok = $false } }
    $r = "$o".Trim() -split ' '
    return @{ ok = $true; audiencia = $r[0]; publico = $r[1] -eq 'True'; fuente = $r[2] }
}
function VerificarPublico([string[]]$extra) {
    $ErrorActionPreference = 'Continue'   # los registros esperados (p. ej. token falsificado) van a stderr
    & $pyMcp -m ai_service.mcp_server.verificar_publico @extra 2>$null | ForEach-Object { "$_" } | Write-Host
    return $LASTEXITCODE -eq 0
}

switch ($Paso) {
    'estado' {
        $x = Escucha 8011; $f = Escucha 8002; $m = Escucha 8100; $t = Tunel; $p = Perfil
        $ngrok = @(Get-Process ngrok -ErrorAction SilentlyContinue)
        Write-Host "[ESTADO] XiYanSQL  :8011  $(if ($x) { "en marcha (pid $($x.OwningProcess))" } else { 'detenido' })"
        Write-Host "[ESTADO] FastAPI   :8002  $(if ($f) { "en marcha (pid $($f.OwningProcess)) | /v1/health $(Http 'http://127.0.0.1:8002/v1/health')" } else { 'detenido' })"
        Write-Host "[ESTADO] ngrok           $(if ($ngrok) { "en marcha | $NGROK_URL/v1/health $(Http "$NGROK_URL/v1/health" @{ 'ngrok-skip-browser-warning' = '1' }) (400 = no reescribe Host)" } else { 'detenido' })"
        Write-Host "[ESTADO] MCP       :8100  $(if ($m) { "en marcha (pid $($m.OwningProcess))" } else { 'detenido' })"
        Write-Host "[ESTADO] Túnel MCP       $(if ($t) { "abierto ($(if ($t.tipo -eq 'nombre') { 'con nombre' } else { 'Quick Tunnel' })): $($t.url) (pid $($t.pid))" } else { "$(@(Get-Process cloudflared -ErrorAction SilentlyContinue).Count) cloudflared sin registrar" })"
        $tk = ProblemaToken
        Write-Host "[ESTADO] token túnel     $(if ($tk) { $tk } else { 'guardado, solo accesible por este usuario' })"
        Write-Host "[ESTADO] .env.mcp        $(if ($p.ok) { "audiencia $($p.audiencia) | perfil público $($p.publico) | fuente $($p.fuente)" } else { 'configuración inválida (ver verificar_publico)' })"
        Write-Host "[ESTADO] respaldo local  $(if (Test-Path $respaldo) { 'presente (se restaura con apagar)' } else { 'no hay' })"
    }
    'token' {
        # Guarda el token del túnel con nombre sin mostrarlo: entrada oculta, archivo con permisos solo del usuario
        # (sin herencia) ANTES de escribirlo, validación de formato y portapapeles vaciado.
        if ((Test-Path $tokenTunel) -and -not $Reemplazar) { throw "Ya existe $tokenTunel. Para sustituirlo: token -Reemplazar." }
        if (@(Get-Process cloudflared -ErrorAction SilentlyContinue).Count) { throw "Cierra cloudflared antes de cambiar el token." }
        Write-Host "[TOKEN] Pega el comando de Cloudflare ('cloudflared.exe service install ...') o solo el token y pulsa Enter."
        Write-Host "[TOKEN] No se mostrará en pantalla ni se guardará en el historial. Este paso NO instala ningún servicio."
        $seguro = Read-Host 'Token' -AsSecureString
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($seguro)
        try { $texto = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr); $seguro.Dispose() }
        $m = [regex]::Match($texto, 'eyJ[A-Za-z0-9+/_=-]{40,}'); $texto = $null
        if (-not $m.Success) { throw "No se reconoce un token de túnel en lo pegado. No se ha guardado nada." }
        $nuevo = "$tokenTunel.nuevo"
        if (Test-Path $nuevo) { Remove-Item $nuevo -Force }
        New-Item -ItemType File -Path $nuevo | Out-Null
        $yo = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        & icacls $nuevo /inheritance:r /grant:r "*${yo}:(F)" | Out-Null
        if ($LASTEXITCODE -ne 0) { Remove-Item $nuevo -Force; throw "No se pudieron restringir los permisos. No se ha guardado nada." }
        [IO.File]::WriteAllText($nuevo, $m.Value, (New-Object Text.UTF8Encoding($false))); $m = $null
        $id = IdTunelToken $nuevo
        if (-not $id) { Remove-Item $nuevo -Force; throw "Lo pegado no es un token de túnel válido. No se ha guardado nada." }
        Move-Item $nuevo $tokenTunel -Force   # mismo volumen: conserva los permisos restringidos
        $problema = ProblemaToken
        if ($problema) { throw "Token guardado pero con permisos incorrectos ($problema): revísalo antes de usarlo." }
        try { Set-Clipboard -Value ' ' } catch { }
        Write-Host "[TOKEN] Guardado en $tokenTunel (túnel $($id.Substring(0, 8))…; solo accesible por $env:USERNAME)."
        Write-Host "[TOKEN] Portapapeles vaciado. Si usas el historial del portapapeles (Win+V), borra también allí la entrada."
    }
    'servicios' {
        if (Escucha 8011) { Write-Host "[SERVICIOS] XiYanSQL ya escucha en :8011: no se arranca otro." }
        else {
            Ventana 'Presentacion - XiYanSQL (WSL)' "& '.\scripts\perf\iniciar_xiyan.ps1' -Warmup -QueueWait 10" | Out-Null
            Write-Host "[SERVICIOS] XiYanSQL arrancando en su ventana (carga del modelo ~30-60 s)..."
            if (-not (Esperar { [bool](Escucha 8011) } 240)) { Write-Host "[SERVICIOS] XiYanSQL no escucha tras 240 s: revisa su ventana."; exit 2 }
        }
        if (Escucha 8002) { Write-Host "[SERVICIOS] FastAPI ya escucha en :8002: no se arranca otro." }
        else {
            Ventana 'Presentacion - FastAPI (Modelo R)' "& '.\scripts\perf\iniciar_ai_service.ps1' -Modo optimizado -UsuarioEvaluador '1,90001,90002' -ExplainEffort low -Adaptador v17 -Perfil $Perfil$(if ($Componentes) { " -Componentes $Componentes" })" | Out-Null
            Write-Host "[SERVICIOS] Perfil de Modelo R: $Perfil$(if ($Componentes) { " ($Componentes)" })"
            Write-Host "[SERVICIOS] FastAPI arrancando en su ventana..."
            if (-not (Esperar { (Http 'http://127.0.0.1:8002/v1/health') -eq 200 } 180)) { Write-Host "[SERVICIOS] FastAPI no responde tras 180 s: revisa su ventana."; exit 2 }
        }
        Write-Host "[SERVICIOS] FastAPI /v1/health: $(Http 'http://127.0.0.1:8002/v1/health')"
        if ($ConNgrok) {
            if (@(Get-Process ngrok -ErrorAction SilentlyContinue).Count) { Write-Host "[SERVICIOS] ngrok ya está en marcha: no se arranca otro." }
            else {
                Ventana 'Presentacion - ngrok (ERP -> FastAPI)' "ngrok http 127.0.0.1:8002 --url=$NGROK_URL --host-header=rewrite" | Out-Null
                Esperar { (Http "$NGROK_URL/v1/health" @{ 'ngrok-skip-browser-warning' = '1' }) -ne 0 } 30 | Out-Null
            }
            $s = Http "$NGROK_URL/v1/health" @{ 'ngrok-skip-browser-warning' = '1' }
            Write-Host "[SERVICIOS] ngrok $NGROK_URL/v1/health: $s $(if ($s -eq 400) { '(ngrok no reescribe Host: revisa el comando de ngrok)' })"
        }
    }
    'tunel' {
        $enMarcha = @(Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'")
        if ($Recuperar -and $Rapido) { throw "-Recuperar solo admite el túnel con nombre." }
        if ($enMarcha.Count -and -not $Recuperar) {
            throw "Ya hay un cloudflared en marcha (pid $($enMarcha.ProcessId -join ', ')): no se abre otro túnel. Si lo abrió 'tunel' con el túnel con nombre: tunel -Recuperar."
        }
        if (Escucha 8100) { throw "El MCP escucha en :8100. El túnel se abre con el MCP DETENIDO (scripts\mcp\detener_mcp.ps1)." }
        if (Test-Path (Join-Path $env:USERPROFILE '.cloudflared\config.yml')) { throw "Existe ~\.cloudflared\config.yml: podría alterar el túnel; retíralo antes." }
        if (-not $Rapido) {
            $problema = ProblemaToken
            if ($problema) { throw "Token del túnel: $problema." }
            $idTunel = IdTunelToken $tokenTunel
            if (-not $idTunel) { throw "El archivo del token no contiene un token de túnel válido (repite: token -Reemplazar)." }
            foreach ($ambito in 'Process', 'User', 'Machine') {
                if ([Environment]::GetEnvironmentVariable('TUNNEL_TOKEN', $ambito)) { throw "TUNNEL_TOKEN está definida ($ambito) y tendría prioridad sobre --token-file: elimínala." }
            }
        }
        if ($Recuperar) {
            # Solo se adopta un proceso cuya orden es EXACTAMENTE la que lanza este paso (ejecutable, opciones, registro
            # en erp-mcp\logs y --token-file con el archivo protegido); el resto de comprobaciones son las de un arranque.
            if ($enMarcha.Count -ne 1) { throw "-Recuperar exige exactamente un cloudflared en marcha (hay $($enMarcha.Count))." }
            $patron = '^"' + [regex]::Escape($CLOUDFLARED) + '" tunnel --no-autoupdate --metrics 127\.0\.0\.1:20241 --loglevel info --logfile (' +
                [regex]::Escape((Join-Path $dir 'logs')) + '\\cloudflared-\d{8}-\d{6}\.log) run --token-file ' + [regex]::Escape($tokenTunel) + '\s*$'
            $m = [regex]::Match("$($enMarcha[0].CommandLine)", $patron)
            if (-not $m.Success) { throw "El cloudflared en marcha (pid $($enMarcha[0].ProcessId)) no lo abrió 'tunel' con el túnel con nombre: no se adopta." }
            $log = $m.Groups[1].Value
        } else {
            $log = Join-Path $dir ("logs\cloudflared-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + ".log")
            # --loglevel info siempre: con debug, cloudflared registra todas las cabeceras (incluido el Bearer del cliente).
            $comunes = "--no-autoupdate --metrics 127.0.0.1:20241 --loglevel info --logfile '$log'"
            if ($Rapido) {
                Ventana 'Presentacion - Quick Tunnel MCP (Ctrl+C para cerrar)' "& '$CLOUDFLARED' tunnel --url http://127.0.0.1:8100 $comunes" | Out-Null
            } else {
                Ventana 'Presentacion - Tunel modelo-r-mcp (Ctrl+C para cerrar)' "Remove-Item Env:TUNNEL_TOKEN_FILE -ErrorAction SilentlyContinue; & '$CLOUDFLARED' tunnel $comunes run --token-file '$tokenTunel'" | Out-Null
            }
        }
        $listo = Esperar { (Test-Path $log) -and (Select-String -Path $log -Pattern 'Registered tunnel connection' -Quiet) } 60
        $u = if ($Rapido) { if (Test-Path $log) { (Select-String -Path $log -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1).Matches.Value } } else { $MCP_URL }
        $proc = @(Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'")
        if (-not $listo -or -not $u -or $proc.Count -ne 1) { throw "El túnel no quedó registrado (revisa su ventana y $log)." }
        if (-not $Rapido) {
            # Con --logfile, cloudflared escribe JSON ("tunnelID":"<id>"); en consola, tunnelID=<id>.
            if (-not (Select-String -Path $log -Pattern ('"tunnelID":"' + $idTunel + '"|tunnelID=' + $idTunel) -Quiet)) {
                throw "cloudflared no informa el túnel del token (revisa su ventana y $log)."
            }
            # Configuración remota del túnel: el hostname público debe apuntar exactamente al MCP local.
            $regla = 'hostname\\"\s*:\s*\\"' + [regex]::Escape(([Uri]$MCP_URL).Host) + '\\",\s*\\"service\\"\s*:\s*\\"http://127\.0\.0\.1:8100\\"'
            if (-not (Select-String -Path $log -Pattern $regla -Quiet)) {
                throw "La configuración remota del túnel no dirige $(([Uri]$MCP_URL).Host) a http://127.0.0.1:8100 (revisa la Published application)."
            }
        }
        @{ url = $u; tipo = $(if ($Rapido) { 'rapido' } else { 'nombre' }); pid = $proc[0].ProcessId; desde = $proc[0].CreationDate.ToString('o'); registro = $log } |
            ConvertTo-Json | Set-Content -Encoding utf8 $tunelEstado
        if (-not (Tunel)) { throw "El proceso de cloudflared no supera la verificación de su línea de órdenes." }
        Write-Host "[TUNEL] abierto con el MCP detenido: $u (pid $($proc[0].ProcessId)$(if (-not $Rapido) { ", túnel $($idTunel.Substring(0, 8))…" }))"
        VerificarPublico @('--url', "$u/mcp", '--comprobar-tunel') | Out-Null
        Write-Host ""
        if ($Rapido) {
            Write-Host "[TUNEL] REGISTRA EN WORKOS (Staging > Connect > Configuration > MCP Auth > Edit MCP resources), sin 'Set as default':"
        } else {
            Write-Host "[TUNEL] URL fija: comprueba que WorkOS (Staging > Connect > Configuration > MCP Auth) tiene este recurso, sin 'Set as default':"
        }
        Write-Host "        $u/mcp" -ForegroundColor Yellow
        Write-Host "[TUNEL] Después: .\scripts\presentacion\presentacion.ps1 configurar -Url $u/mcp"
    }
    'configurar' {
        $t = Tunel; $base = NormalizarUrl $Url
        if (-not $t) { throw "No hay un túnel registrado y verificado: ejecuta primero 'tunel'." }
        if ($base -ne $t.url) { throw "La URL no coincide con la del túnel abierto ($($t.url)/mcp)." }
        if (Escucha 8100) { throw "El MCP escucha en :8100: detenlo antes de configurar el perfil público." }
        $envMcp = Join-Path $servicio '.env.mcp'; $lineas = [IO.File]::ReadAllLines($envMcp)
        if (@($lineas | Where-Object { $_ -match '^\s*MCP_IDENTITY_SOURCE\s*=' }).Count) { throw ".env.mcp define MCP_IDENTITY_SOURCE: el perfil público exige la fuente 'vista'." }
        if (@($lineas | Where-Object { $_ -match '^\s*MCP_OAUTH_RESOURCE\s*=' }).Count -ne 1) { throw ".env.mcp debe tener exactamente una línea MCP_OAUTH_RESOURCE." }
        if (-not (Test-Path $respaldo)) {
            if (-not ($lineas -contains 'MCP_OAUTH_RESOURCE=http://localhost:8100/mcp')) { throw ".env.mcp no está en el perfil local y no hay respaldo: restáuralo antes." }
            Copy-Item $envMcp $respaldo   # respaldo del perfil local; se conserva entre reintentos con otra URL
        }
        $nuevas = @($lineas | Where-Object { $_ -notmatch '^\s*MCP_PUBLIC_ENABLED\s*=' } |
                ForEach-Object { if ($_ -match '^\s*MCP_OAUTH_RESOURCE\s*=') { "MCP_OAUTH_RESOURCE=$base/mcp" } else { $_ } }) + 'MCP_PUBLIC_ENABLED=1'
        [IO.File]::WriteAllLines($envMcp, $nuevas, (New-Object Text.UTF8Encoding($false)))
        Write-Host "[CONFIGURAR] .env.mcp: audiencia $base/mcp y MCP_PUBLIC_ENABLED=1 (respaldo local en $respaldo)"
        $ok = (VerificarPublico @()) -and (VerificarPublico @('--comprobar-tunel'))
        if (-not $ok) { Write-Host "[CONFIGURAR] FALLO en la verificación previa: NO publiques. 'apagar' restaura el perfil local."; exit 2 }
        Write-Host "[CONFIGURAR] Verificación previa correcta (MCP aún detenido). Siguiente: publicar -Url $base/mcp"
    }
    'publicar' {
        $t = Tunel; $base = NormalizarUrl $Url; $p = Perfil
        if (-not $t) { throw "No hay un túnel registrado y verificado." }
        if ($base -ne $t.url -or -not $p.ok -or $p.audiencia -ne "$base/mcp" -or -not $p.publico -or $p.fuente -ne 'vista') {
            throw "La URL, el túnel y .env.mcp no coinciden (ejecuta 'configurar' con la URL del túnel)."
        }
        if (Escucha 8100) { throw "Ya hay un servidor en :8100: no se arranca otro." }
        if ((Http 'http://127.0.0.1:8002/v1/health') -ne 200) { throw "FastAPI no responde en :8002: ejecuta 'servicios'." }
        if (-not (VerificarPublico @())) { throw "verificar_publico no pasa: no se publica." }
        Write-Host ""
        $confirmada = Read-Host "Escribe la URL EXACTA que registraste en WorkOS como recurso (o Enter para cancelar)"
        if ($confirmada.Trim() -ne "$base/mcp") { Write-Host "[PUBLICAR] Cancelado: la URL no coincide. No se ha publicado nada."; exit 1 }
        & (Join-Path $servicio 'scripts\mcp\iniciar_mcp.ps1') -Perfil publico
        if ($LASTEXITCODE -ne 0) { Write-Host "[PUBLICAR] El MCP público no arrancó."; exit 2 }
        $cab = curl.exe -s -o NUL -D - --max-time 20 -X POST "$base/mcp" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d '{}'
        $estado = (($cab | Select-Object -First 1) -split ' ')[1]
        $metadatos = [bool]($cab | Select-String -SimpleMatch "resource_metadata=`"$base/.well-known/oauth-protected-resource/mcp`"")
        if ($estado -ne '401' -or -not $metadatos) {
            Write-Host "[PUBLICAR] Comprobación externa INCORRECTA (HTTP $estado, metadatos https: $metadatos): se detiene el MCP."
            & (Join-Path $servicio 'scripts\mcp\detener_mcp.ps1'); exit 2
        }
        Write-Host "[PUBLICAR] Externa sin token: 401 con resource_metadata https (el túnel conserva el Host)."
        $e = Get-Content (Join-Path $dir 'mcp.pid.json') -Raw | ConvertFrom-Json
        Ventana 'Presentacion - Registro MCP publico (solo lectura)' "Get-Content '$($e.registro)' -Wait -Tail 15 -Encoding UTF8" | Out-Null
        & { $ErrorActionPreference = 'Continue'; & $pyMcp -m ai_service.mcp_server.pruebas_oauth 2>$null | ForEach-Object { "$_" } | Write-Host }
        Write-Host "[PUBLICAR] MCP público en $base/mcp. Conéctate con OAuth desde Inspector (http://127.0.0.1:6274)."
    }
    'apagar' {
        $t = Tunel; $u = $null; $tipo = $null
        if (Test-Path $tunelEstado) { $r = Get-Content $tunelEstado -Raw | ConvertFrom-Json; $u = $r.url; $tipo = $r.tipo }
        if (Test-Path (Join-Path $dir 'mcp.pid.json')) { & (Join-Path $servicio 'scripts\mcp\detener_mcp.ps1') }
        else { Write-Host "[APAGAR] No hay MCP registrado." }
        if ($t -and $CerrarTunel) { Stop-Process -Id $t.pid -Confirm:$false; Write-Host "[APAGAR] Túnel cerrado (pid $($t.pid) verificado)." }
        elseif ($t) { Write-Host "[APAGAR] Cierra el túnel con Ctrl+C en su ventana (o repite con -CerrarTunel)." }
        if (Test-Path $respaldo) {
            $envMcp = Join-Path $servicio '.env.mcp'; Copy-Item $respaldo $envMcp -Force
            if ((Get-FileHash $envMcp).Hash -eq (Get-FileHash $respaldo).Hash) { Remove-Item $respaldo; Write-Host "[APAGAR] .env.mcp restaurado al perfil local y respaldo eliminado." }
            else { Write-Host "[APAGAR] ATENCIÓN: la restauración de .env.mcp no coincide; el respaldo se conserva en $respaldo." }
        }
        $p = Perfil; Write-Host "[APAGAR] .env.mcp: audiencia $($p.audiencia) | perfil público $($p.publico) | fuente $($p.fuente)"
        if ($u -and -not (Tunel)) {
            Remove-Item $tunelEstado
            Write-Host "[APAGAR] URL pública $u/mcp -> $(Http "$u/mcp") (530 o 0 = túnel cerrado)"
        }
        if ($u -and $tipo -eq 'nombre') {
            Write-Host "[APAGAR] WorkOS: el recurso fijo $u/mcp puede conservarse, pero sus autorizaciones (refresh tokens) no caducan:" -ForegroundColor Yellow
            Write-Host "         revócalas o elimina el recurso si no vas a volver a publicar pronto (deploy\mcp\PUBLICO.md)." -ForegroundColor Yellow
        } elseif ($u) { Write-Host "[APAGAR] WorkOS: elimina el indicador $u/mcp (conserva http://localhost:8100/mcp)." -ForegroundColor Yellow }
        Write-Host "[APAGAR] FastAPI, XiYanSQL y ngrok siguen en marcha: ciérralos con Ctrl+C en sus ventanas cuando termines."
    }
}
