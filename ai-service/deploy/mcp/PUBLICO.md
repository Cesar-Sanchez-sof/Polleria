# Perfil público del servidor MCP (preparado en MCP-08.3, deshabilitado)

**Estado:** el código y los scripts están listos, pero **no hay ningún túnel ni puerto público**.
- `MCP_PUBLIC_ENABLED=0` es el valor por defecto.
- Con una audiencia `https://` y la bandera a `0`, el servidor **no arranca**.
- Abrir el túnel es la fase **MCP-08.4** y requiere autorización expresa.

## Qué garantiza el perfil público

Con `MCP_PUBLIC_ENABLED=1` el servidor **sigue escuchando solo en `127.0.0.1:8100`**. El túnel es el único camino desde Internet.

| Control | Comportamiento |
|---|---|
| Audiencia OAuth | Una sola, exacta: `https://<host>/mcp`. Sin puerto, sin comodines, sin barra final. `aud` y `iss` se comparan exactos y no se acepta ninguna otra audiencia, tampoco la local. |
| `Host` | Solo el host de la audiencia, exacto. `localhost:8100`, `127.0.0.1:8100` u otro host → **421**, antes de OAuth. |
| `Origin` | Si viene, debe estar en `MCP_ALLOWED_ORIGINS` (solo `https://`). Por defecto la lista está vacía: cualquier `Origin` → **403**. |
| Rutas | Solo `POST /mcp` y `GET /.well-known/oauth-protected-resource/mcp`. `GET`/`DELETE /mcp` → 405; cualquier otra ruta → 404. `/health` solo responde con `Host` loopback, así que nunca a través del túnel. |
| Identidad | Fuente `vista` obligatoria. `modelo_r_temporal` se rechaza dos veces: al cargar OAuth y en el perfil público. `MCP_IDENTITY_DSN` debe usar `mcp_identity_ro`, el endpoint directo (sin `-pooler`), `sslmode=verify-full` y `channel_binding=require`. |
| Usuarios | Todo usuario de `MCP_IDENTITY_MAP` debe estar en `AI_MCP_ALLOWED_USER_IDS` (`ai-service\.env`); si no, **no arranca**. FastAPI vuelve a aplicar esa lista y P-9 (`iss=polleria-mcp`). |
| Límites sin WAF | Previos a OAuth y globales (no se confía en ninguna cabecera del túnel):<br>• `MCP_PUBLIC_MAX_PER_MINUTE`: por defecto 60 solicitudes/min, rango 10–600;<br>• `MCP_PUBLIC_MAX_INFLIGHT`: por defecto 4 en curso, rango 1–16.<br>Por encima → 429 con `Retry-After: 60`. Además: uvicorn con un máximo de 32 conexiones, cuerpo de 64 KB como máximo y, por usuario, 10 consultas/min y 1 simultánea. |
| Auditoría | Cada `consultar_erp` registra su `id_traza`, también si falla. Nunca la pregunta, la respuesta ni tokens. |

**Defensa adicional:** si el túnel se abriera con el **perfil local** en marcha, todo llegaría con el `Host` público y el servidor respondería **421** a cualquier solicitud de `/mcp`.

## Configuración (en MCP-08.4, no antes)

En `ai-service\.env.mcp`, archivo del operador ignorado por Git:

```
MCP_PUBLIC_ENABLED=1
MCP_OAUTH_RESOURCE=https://<subdominio>.trycloudflare.com/mcp
# opcionales: MCP_PUBLIC_MAX_PER_MINUTE=60   MCP_PUBLIC_MAX_INFLIGHT=4
```

`MCP_OAUTH_ISSUER` y `MCP_IDENTITY_MAP` no cambian. `MCP_IDENTITY_SOURCE` **no** debe aparecer.

Para volver al perfil local:
- `MCP_PUBLIC_ENABLED=0`;
- `MCP_OAUTH_RESOURCE=http://localhost:8100/mcp`.

`scripts\mcp\iniciar_mcp.ps1` fuerza la bandera en su propio proceso: `-Perfil local` → `0`, `-Perfil publico` → `1`.

## `cloudflared` en este equipo

- **Versión:** 2026.10.0, firmada por Cloudflare, en `C:\Program Files (x86)\cloudflared\cloudflared.exe`. winget ofrece la 2026.10.7; la actualización es opcional y requiere aprobación.
- **Estado actual:** sin servicio de Windows, sin procesos en marcha y sin `%USERPROFILE%\.cloudflared`. Si existiera un `config.yml` en ese directorio, Quick Tunnel no funcionaría.
- **Lo que expone el túnel:** solo el origen `--url http://127.0.0.1:8100`. FastAPI (`:8002`), XiYanSQL (`:8011`) e Inspector (`:6274`) no son accesibles por el túnel.
- **Sin WAF ni filtrado:** Quick Tunnel no ofrece WAF, filtrado de rutas ni reglas propias. La única barrera es el servidor: `Host`, `Origin`, lista de rutas, límites y OAuth.
- **Métricas:** `cloudflared` abre un servidor de métricas local. Se fija en `127.0.0.1:20241`, nunca en `0.0.0.0`.
- **Registros:** no uses `--loglevel debug`, que registraría detalles de cada solicitud. Usa `info`.

## Primera activación controlada (MCP-08.4): procedimiento exacto

Todas las órdenes se ejecutan en PowerShell, en `D:\Study\Taller Integrador I\ERP_with_LoRA\ai-service`. **Cada fase necesita tu autorización.** La exposición real empieza en el paso 7.

**0. Requisitos.**
- XiYanSQL y FastAPI en marcha. FastAPI con `-ExplainEffort low`.
- La sesión de Inspector, si se usa, en `http://127.0.0.1:6274`.

**1. Detener solo el MCP local, con verificación de PID.**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\mcp\detener_mcp.ps1 -SoloVerificar   # revisar qué PID detendría
powershell -ExecutionPolicy Bypass -File scripts\mcp\detener_mcp.ps1
```
- *Esperado:* `puerto 8100 libre`.
- FastAPI, XiYanSQL, Inspector y el chatbot web no se tocan.

**2. Abrir Quick Tunnel con el MCP detenido.** En una terminal **propia**, en primer plano, para cerrarlo con `Ctrl+C`:
```powershell
& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:8100 --no-autoupdate --metrics 127.0.0.1:20241 --loglevel info --pidfile "$env:LOCALAPPDATA\erp-mcp\cloudflared.pid"
```
Con el MCP detenido, el túnel solo devuelve errores de origen y no sirve nada.

**3. Obtener la URL.** Anota `https://<subdominio>.trycloudflare.com` del recuadro que muestra `cloudflared`, y comprueba que el túnel no sirve nada:
```powershell
$env:PYTHONPATH = "src"
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.verificar_publico --url https://<subdominio>.trycloudflare.com/mcp --comprobar-tunel
```
*Esperado:* `MCP detenido … libre` y `Túnel sin servicio detrás … 502/530`.

**4. Registrar la audiencia exacta en WorkOS.** Es un paso manual (ver "WorkOS" más abajo):
- añade `https://<subdominio>.trycloudflare.com/mcp`;
- **no** la marques como predeterminada;
- **no** toques el indicador local.

**5. Configurar el perfil público.** En `.env.mcp`, añade:
```
MCP_PUBLIC_ENABLED=1
```
y sustituye `MCP_OAUTH_RESOURCE` por la URL `https://<subdominio>.trycloudflare.com/mcp`. Guarda el valor local para restaurarlo.

**6. Verificar `Host`, `Origin`, metadatos OAuth y rutas sin exponer nada.** La aplicación real se sondea en proceso; no abre el puerto 8100:
```powershell
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.verificar_publico
.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.verificar_publico --comprobar-tunel
```
- *Esperado:* `25/25` en la primera orden y `6/6` en la segunda (el MCP sigue detenido).
- Si algo falla, **detente**.

**7. ⛔ Aprobación explícita.** Hasta aquí no se ha publicado nada. Solo con tu aprobación:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\mcp\iniciar_mcp.ps1 -Perfil publico
```
- *Esperado:* `PERFIL PUBLICO: Host exacto <subdominio>.trycloudflare.com` en el registro.
- Primera comprobación externa: un `POST /mcp` sin token debe responder **401** con `resource_metadata="https://<subdominio>.trycloudflare.com/…"`.
- Si responde **421**, el túnel no conserva el `Host` público: detén el MCP de inmediato. No lo resuelvas con comodines ni con `--http-host-header`.

**8. Demostración externa y apagado completo.**
1. **Demostración:** cliente MCP con URL `https://<subdominio>.trycloudflare.com/mcp`, inicio de sesión OAuth, `consultar_erp`. Compara el `id_traza` con el evento `consulta_asistente` de FastAPI (`"canal": "mcp"`).
2. **Detener el MCP público:** `scripts\mcp\detener_mcp.ps1`, que verifica los PID.
3. **Cerrar el túnel:** `Ctrl+C` en su terminal. Comprueba que `Get-Process cloudflared -ErrorAction SilentlyContinue` no devuelve nada.
4. **Restaurar `.env.mcp`:** `MCP_PUBLIC_ENABLED=0` (o eliminar la línea) y `MCP_OAUTH_RESOURCE=http://localhost:8100/mcp`.
5. **Revocar en WorkOS** las autorizaciones de esa demostración (ver abajo).
6. Opcional: volver al perfil local con `scripts\mcp\iniciar_mcp.ps1`.

En ningún paso se detienen FastAPI, XiYanSQL ni Next.js.

Cada arranque de Quick Tunnel genera **otra URL**: hay que repetir los pasos 2 a 7 y volver a iniciar sesión.

**Límites de Quick Tunnel:** Cloudflare lo destina a pruebas y desarrollo, sin garantía de disponibilidad. Admite como máximo 200 solicitudes simultáneas y no admite SSE (usamos JSON).

## WorkOS: acciones manuales (no aplicadas)

### 1. Registrar la audiencia HTTPS exacta (paso 4)

1. WorkOS Dashboard → entorno **Staging** → **Connect** → **Configuration** → **MCP Auth** → **Manage** → **MCP resource indicators** → **Edit MCP resources**.
2. Añade **exactamente** `https://<subdominio>.trycloudflare.com/mcp`, sin barra final ni comodín.
3. **No** la marques como predeterminada y **no** modifiques ni elimines `http://localhost:8100/mcp`.
   - El indicador predeterminado solo se aplica a los clientes que omiten `resource`.
   - Los clientes MCP que cumplen la especificación lo envían (RFC 8707) y obtienen `aud` = la URL pública.
4. No uses comodines:
   - no se ha podido confirmar si `trycloudflare.com` está en la Public Suffix List;
   - WorkOS prohíbe comodines sobre sufijos públicos en producción;
   - un comodín aceptaría tokens destinados a túneles ajenos.

### 2. Duración de las autorizaciones MCP: corrección importante

- **La sesión máxima de AuthKit no caduca las autorizaciones MCP.** Reducirla de 365 a 7 días (Applications → aplicación → **Sessions**) solo afecta a las sesiones de AuthKit. La documentación de WorkOS indica que "Maximum session length" e "Inactivity timeout" **no limitan** los refresh tokens de Connect que reciben los clientes MCP registrados por DCR o CIMD.
- Esos refresh tokens **no tienen caducidad máxima ni por inactividad**. Un cliente autorizado puede seguir obteniendo access tokens hasta que se revoque su autorización.
- Revocar sesiones de AuthKit **tampoco** revoca esas autorizaciones.
- Reducir la sesión a 7 días sigue siendo una buena práctica, pero **no es una medida de expiración del piloto MCP**.

**Lo que sí limita el acceso:**
- **Access token de 5 minutos:** tras la revocación, un token ya emitido vale como máximo 5 minutos más 30 s de tolerancia.
- **Comprobación en cada consulta:** el servidor revisa en Neon que el usuario sigue activo, no bloqueado, con rol `ADMIN` y presente en la vista.
- **Mapa `(iss, sub)`:** solo los usuarios del mapa pasan.
- **Doble lista de FastAPI:** `AI_MCP_ALLOWED_USER_IDS` y P-9.
- **Fuera del horario del piloto:** el túnel apagado y el perfil público deshabilitado.

### 3. Revocar la autorización del cliente al terminar el piloto (o cada demostración)

**Opción A (recomendada al cerrar cada demostración):** en Connect → Configuration → MCP Auth → **Edit MCP resources**, elimina el indicador `https://<subdominio>.trycloudflare.com/mcp` de esa sesión.
- Según WorkOS, eliminar un indicador elimina **en cascada** las autorizaciones asociadas y sus refresh tokens.
- No toques el indicador local.

**Opción B (por usuario y cliente), API de WorkOS** con la clave secreta `sk_…` del entorno, que nunca va en el repositorio ni en el chat:
```
GET    https://api.workos.com/user_management/users/{user_id}/authorized_applications
DELETE https://api.workos.com/user_management/users/{user_id}/authorized_applications/{application_id}
```
- `user_id` es el `sub` del usuario piloto.
- `application_id` es el id o el `client_id` del cliente DCR o CIMD (Inspector u otro cliente MCP).
- Borra todas las autorizaciones y refresh tokens de ese usuario con ese cliente; el registro del cliente se conserva.
- WorkOS no documenta una opción equivalente en el panel.

**Opción C (corte inmediato en el servidor, sin WorkOS):**
- quitar al usuario de `MCP_IDENTITY_MAP` y reiniciar el MCP; o
- desactivarlo en el ERP, o quitar su id de `mcp_identity_v`, que tiene efecto inmediato pero requiere al administrador de Neon.

**Después del piloto:**
- revisa en Connect los clientes registrados por DCR y elimina los que no reconozcas;
- mantén el perfil público deshabilitado.
