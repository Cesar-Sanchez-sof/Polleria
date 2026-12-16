# Servidor MCP del ERP (Modelo R v1.7)

Servidor MCP `erp-modelo-r` que da acceso de solo lectura a Modelo R v1.7 llamando a FastAPI (`POST /v1/queries`) en `127.0.0.1` con los mismos controles que el proxy del ERP: token interno, P-9, validador SQL, permisos por módulo y auditoría. No duplica el motor de consultas.

Estado actual:
- **Funciona en local** por stdio y por Streamable HTTP con OAuth (WorkOS) y la identidad `vista` (MCP-08.2).
- **Perfil público preparado pero deshabilitado** (`MCP_PUBLIC_ENABLED=0`, MCP-08.3). Ver [PUBLICO.md](../../deploy/mcp/PUBLICO.md).
- MCP-08 completada: demostración pública por HTTPS validada y apagada. El piloto solo funciona mientras la PC esté encendida.
- **Presentación final:** procedimiento y script coordinador en [PRESENTACION.md](PRESENTACION.md).
- **Servidor hermano «ERP Claude»:** en lugar de llamar a Modelo R, el propio Claude escribe el SQL y el servidor lo valida y ejecuta en solo lectura. Ver [../mcp_claude/README.md](../mcp_claude/README.md).
- **Visión general y puesta en marcha de toda la parte de IA:** [../FUNCIONAMIENTO_Y_PUESTA_EN_MARCHA.md](../FUNCIONAMIENTO_Y_PUESTA_EN_MARCHA.md).

## Herramientas

| Herramienta | Entrada | Uso |
|---|---|---|
| `estado_mcp` | — | Estado del servidor; no consulta el ERP |
| `estado_erp` | — | Comprueba que FastAPI responde (`/v1/health`) |
| `consultar_erp` | `pregunta` (1–1000 caracteres) | Pregunta a Modelo R; devuelve `estado`, `texto`, `cifras` e `id_traza` |

Las herramientas no aceptan usuario, rol ni módulos, y rechazan cualquier argumento extra.

## Instalación (solo `.venv-mcp`; el `.venv` de Modelo R no se toca)

```powershell
cd ai-service
py -3.11 -m venv .venv-mcp
.venv-mcp\Scripts\python.exe -m pip install -r requirements\mcp-lock.txt -c requirements\mcp-constraints.txt
.venv-mcp\Scripts\python.exe -m pip install -r requirements\mcp-dev.txt -c requirements\mcp-constraints.txt   # pruebas
```

## Ejecución local (stdio)

Requisitos:
- XiYanSQL debe estar en marcha en WSL2.
- FastAPI debe estar en marcha con `scripts\perf\iniciar_ai_service.ps1 -Modo optimizado -UsuarioEvaluador <id> -ExplainEffort low`.
  - `-ExplainEffort low` es **obligatorio** con el modelo actual (`gpt-6-luna`). Rechaza el valor por defecto `minimal` con HTTP 400, y entonces FastAPI devuelve 503 y el MCP muestra "El ERP no está disponible".

**Credenciales propias del MCP.** Están en `ai-service\.env` y nunca son las del proxy:
- `AI_MCP_INTERNAL_TOKEN` y `AI_MCP_IDENTITY_KEY` las usa el MCP y FastAPI las verifica.
- `AI_MCP_ALLOWED_USER_IDS` solo la usa FastAPI.

FastAPI identifica el canal `mcp` por el token. Solo acepta P-9 con `iss=polleria-mcp` y únicamente para los usuarios de esa lista. Los agentes Gemini y Groq no aceptan este canal. Sin las tres variables, el canal queda desactivado y el chatbot web no cambia. La traza de FastAPI registra `"canal": "mcp"` o `"canal": "proxy"`.

**Límites de `consultar_erp`, por proceso:**
- 1 consulta simultánea (`MCP_MAX_CONCURRENT`).
- 10 consultas por minuto (`MCP_MAX_PER_MINUTE`).

Antes de publicar el servicio hay que validarlos de nuevo junto con los límites por usuario autenticado.

El usuario evaluador lo fija el operador en `ai-service\.env.mcp`, archivo ignorado por Git, con una línea `MCP_DEV_USER_ID=<id>`. Debe ser el mismo id de `-UsuarioEvaluador`. Una variable de entorno con ese nombre tiene prioridad sobre el archivo.

```powershell
$env:PYTHONPATH = "src"
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.verificar      # comprobación por stdio
$ai = (Get-Location).Path
npx -y @modelcontextprotocol/inspector@2.11.0 -e "PYTHONPATH=$ai\src" --cwd "$ai" -- "$ai\.venv-mcp\Scripts\python.exe" -m ai_service.mcp_server
```

Si `estado_mcp` devuelve `erp_configurado: false`, revisa su campo `configuracion_pendiente`. Indica qué variable falla y dónde se buscó, solo con nombres y booleanos.

Variables opcionales:
- `MCP_BACKEND_URL`: por defecto `http://127.0.0.1:8002`; solo admite `127.0.0.1`.
- `MCP_DEV_MODULES`: subconjunto de módulos.
- `MCP_TIMEOUT_S`: 1–60 s; por defecto 55.

## Ejecución local (Streamable HTTP)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\mcp\iniciar_mcp.ps1     # perfil local; registra los PID
powershell -ExecutionPolicy Bypass -File scripts\mcp\detener_mcp.ps1     # verifica los PID y detiene solo el MCP
# alternativa en primer plano (Ctrl+C para detener):
$env:PYTHONPATH = "src"
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server --transport http      # http://127.0.0.1:8100/mcp
```

**Scripts:**
- `iniciar_mcp.ps1` no arranca si el puerto 8100 está ocupado o ya hay un servidor registrado. Guarda el registro en `%LOCALAPPDATA%\erp-mcp\logs\` y los PID en `%LOCALAPPDATA%\erp-mcp\mcp.pid.json`.
- `detener_mcp.ps1` solo detiene si cada PID existe, ejecuta `-m ai_service.mcp_server`, conserva su hora de creación y es quien escucha en el puerto. Con `-SoloVerificar` muestra qué detendría sin detener nada.
- Ejecútalos directamente en la terminal, sin canalizar su salida (`| ...`): el proceso hijo heredaría la tubería y la orden no terminaría.

**MCP Inspector (HTTP con OAuth):**
- Abre la interfaz en **`http://127.0.0.1:6274`**, no en `localhost:6274`. Su cliente DCR en WorkOS solo tiene registrada la redirección `http://127.0.0.1:6274/oauth/callback`; con `localhost`, WorkOS responde "URI de redirección no válida".
- La URL del servidor sigue siendo `http://localhost:8100/mcp`, que es la audiencia OAuth.

Comportamiento del modo HTTP:
- Solo escucha en `127.0.0.1`. Responde en JSON, sin SSE y sin estado. El cuerpo admite como máximo 64 KB.
- Lista blanca de rutas: solo `POST /mcp` (y los metadatos OAuth cuando se configure). Otros métodos en `/mcp` → 405; cualquier otra ruta → 404. `/health` solo responde con `Host` local.
- Protección contra DNS rebinding activa: `Host` ajeno → 421; `Origin` presente y fuera de la lista → 403.
- `MCP_ALLOWED_ORIGINS` es una lista exacta y opcional; no admite comodines.
- **Mientras no haya OAuth, `consultar_erp` y `estado_erp` están desactivadas en HTTP.**

### OAuth (WorkOS AuthKit, staging) e identidad ERP

En `ai-service\.env.mcp` (no secretos):
- `MCP_OAUTH_ISSUER=https://trim-milestone-54-staging.authkit.app`
- `MCP_OAUTH_RESOURCE=http://localhost:8100/mcp`: **única** audiencia aceptada en local. Una audiencia `https://<host>/mcp` solo arranca con `MCP_PUBLIC_ENABLED=1` (ver [PUBLICO.md](../../deploy/mcp/PUBLICO.md)).
- `MCP_IDENTITY_MAP=<sub>=<id_usuario_erp>`: mapa `(iss, sub) → usuario`, como máximo 5 entradas. **El email no concede acceso.**

En `ai-service\.env` (secreto): `MCP_IDENTITY_DSN`, la conexión del rol `mcp_identity_ro`, que solo puede leer `public.mcp_identity_v` (ver [mcp_identity.sql](../../deploy/mcp/mcp_identity.sql)).

Controles:
- Todo `/mcp` exige `Bearer`. Sin token responde 401 con `WWW-Authenticate` y `resource_metadata`; los metadatos RFC 9728 están en `/.well-known/oauth-protected-resource/mcp`.
- El token se valida contra el JWKS del emisor: solo `RS256`, `iss` exacto, `aud` exacto (nunca el `aud` genérico del entorno ni varias audiencias), `exp`, `iat` y `sub`.
- Solo se aceptan sesiones de usuario: `sid` presente, sin `act` y `sub` distinto del cliente. Se rechazan los tokens de aplicación, M2M y agente.
- En cada consulta, sin caché, se comprueba en Neon que el usuario está activo, no bloqueado, con rol activo y `ADMIN`. Los módulos se derivan de sus permisos reales.
- FastAPI sigue aplicando `AI_MCP_ALLOWED_USER_IDS`, la lista de evaluadores y P-9 (`iss=polleria-mcp`). El token OAuth **nunca** se reenvía a FastAPI.
- Si falla Neon, el JWKS o la configuración, se deniega el acceso. Con OAuth parcial, el servidor no arranca.
- Límites: 10 consultas por minuto **por usuario** y 1 simultánea.

**Fuente de identidad temporal, solo para las pruebas locales de MCP-07:** `MCP_IDENTITY_SOURCE=modelo_r_temporal`.
- Reutiliza `DATABASE_URL_READONLY` de Modelo R, leída solo de `ai-service\.env`, con una consulta fija y parametrizada.
- Solo lee estado, rol y códigos de permiso de los ids del mapa; **nunca** `password`, `email`, `username` ni `failed_attempts`.
- El servidor **no arranca** con esta fuente si la audiencia es pública, si escucha fuera de loopback o si también está definido `MCP_IDENTITY_DSN`.
- **Prohibida en MCP-08** (túnel o exposición pública).

**Resuelto en MCP-08.1:** el MCP ya no usa `xiyansql_readonly`, que puede leer `app_user.password` (hash), `email` y `username`. Usa el rol exclusivo `mcp_identity_ro`, que solo lee `mcp_identity_v`. Fuente `vista`, activa desde MCP-08.2.

### Identidad para MCP-08 (`mcp_identity_ro`)

El paquete para el administrador está en `deploy/mcp/`:
- [ADMIN_NEON.md](../../deploy/mcp/ADMIN_NEON.md), la guía de una sola sesión;
- [mcp_identity.sql](../../deploy/mcp/mcp_identity.sql), un único bloque `DO` atómico.

```powershell
$env:PYTHONPATH = "src"
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon ensayo        # antes del admin; solo lectura
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon temporal      # contraseña temporal para el admin
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon rotar         # tras el admin: autorrotación
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon contingencia  # solo si 'rotar' falla
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon verificar     # permisos efectivos y huella de ACL
```

- **Endpoint y TLS:** el rol usa el **endpoint directo**, nunca el pooler, con `sslmode=verify-full` y `channel_binding=require`.
  - En Windows, libpq no encuentra las raíces del sistema (`sslrootcert=system`). Se usa un PEM exportado del almacén de Windows, en `%LOCALAPPDATA%\erp-mcp\neon-roots.pem`, fuera del repositorio. Si se borra, la identidad falla cerrada.
  - Neon termina TLS en su proxy (`pg_stat_ssl` muestra `ssl=false`), así que TLS se comprueba en el cliente.
- **Rotación:** `rotar` usa `BEGIN READ WRITE` explícito porque el rol tiene `default_transaction_read_only=on`. Si Neon rechaza el cambio, no escribe nada y se pasa a `contingencia` en la misma sesión.
- **Huella de ACL:** `ensayo` guarda en `%TEMP%\mcp_neon_huella.json` una huella de las ACL preexistentes, sin la vista ni el rol nuevos. `verificar` comprueba que no cambiaron.
- **Activar la fuente `vista`:** solo cuando `verificar` dé todo `OK`, borra la línea `MCP_IDENTITY_SOURCE=modelo_r_temporal` de `.env.mcp`.

**Quick Tunnel (alternativa sin dominio, solo para pruebas):**
- Cloudflare lo destina a pruebas y desarrollo.
- El host `*.trycloudflare.com` cambia en cada arranque. En cada sesión hay que actualizar `MCP_OAUTH_RESOURCE`, el indicador de WorkOS y la URL de los clientes, y volver a autenticarse.
- No admite SSE (usamos JSON). Limita a 200 solicitudes simultáneas y no garantiza disponibilidad.
- No hay reglas de ruta del túnel ni WAF propio: la lista blanca de rutas del servidor es la barrera.
- No se usarán indicadores comodín.

Revocación y vida útil:
- El access token dura 5 minutos. Un JWT emitido sigue siendo válido hasta su `exp` (ventana máxima: 5 min + 30 s de tolerancia).
- **Los refresh tokens de los clientes MCP (DCR/CIMD) no caducan.** Según WorkOS, ni la sesión máxima de AuthKit ni la revocación de sesiones los limitan. La autorización termina al revocarla: hay que eliminar el indicador de recurso de esa URL o usar la API `authorized_applications`. Ver [PUBLICO.md](../../deploy/mcp/PUBLICO.md).
- Efecto inmediato en el MCP, comprobado en cada consulta: desactivar o bloquear al usuario en el ERP, o quitar su id de la vista.
- Quitar una entrada de `MCP_IDENTITY_MAP` **requiere reiniciar el servidor MCP**.
- Reducir la sesión máxima de AuthKit de 365 a 7 días es una buena práctica, pero **no** caduca las autorizaciones MCP.

## Pruebas

```powershell
.venv-mcp\Scripts\python.exe -m pytest tests\11_mcp\test_mcp_server.py tests\complementarias\mcp\test_mcp_http.py tests\11_mcp\test_mcp_auth.py tests\complementarias\mcp\test_mcp_identidad_neon.py tests\11_mcp\test_mcp_public.py -q   # MCP (sin red)
.venv\Scripts\python.exe -m pytest tests -q                          # regresión + canal MCP de FastAPI (test_mcp_channel.py)
```

## Trazabilidad

Cada llamada deja una línea JSON en stderr (`ai_service.mcp.audit`) con código HTTP, estado y ms. No registra la pregunta, la respuesta ni secretos.
- En `consultar_erp` incluye **siempre** el `id_traza` (`mcp-…`), también cuando la consulta falla: identidad denegada, límite, pregunta vacía o error de FastAPI.
- El mismo `id_traza` aparece en el evento `consulta_asistente` de FastAPI (`"canal": "mcp"`) y en su bloque `[PERF]`.
