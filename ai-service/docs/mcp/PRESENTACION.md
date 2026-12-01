# Presentación final: ERP + MCP desde este PC (Opción A)

Todo se ejecuta en este PC (Windows + WSL) y solo durante la exposición:

```
Vercel (Next.js) ──ngrok (dominio fijo)──► FastAPI 127.0.0.1:8002 ──► XiYanSQL 127.0.0.1:8011 (WSL)
Cliente MCP ──HTTPS mcp.modelorerp.dev (túnel con nombre)──► MCP 127.0.0.1:8100 ──► FastAPI 127.0.0.1:8002
                         Neon (permisos actuales) · WorkOS Staging (OAuth)
```

- **Script coordinador:** `scripts\presentacion\presentacion.ps1`. Se ejecuta desde `ai-service\`, directamente en la terminal y sin canalizar su salida.
- **Qué no hace nunca:** duplicar un servicio en marcha, detener procesos sin verificar su PID ni publicar el MCP sin que escribas la URL exacta que registraste en WorkOS.
- **Capturas:** las tomas tú. Cada servicio corre en su propia ventana visible y ninguna se cierra sola.

## Antes del día (una vez)

1. **ngrok.** Prueba tu comando habitual:
   ```powershell
   ngrok http 127.0.0.1:8002 --url=https://charlott-unflagitious-unselfishly.ngrok-free.dev --host-header=rewrite
   ```
   Con FastAPI en marcha, `presentacion.ps1 estado` debe mostrar `/v1/health 200`.
   - `400` significa que ngrok no reescribe el `Host`. FastAPI solo acepta `127.0.0.1`, y la ayuda de ngrok 3.39 ya no lista `--host-header`.
2. **Vercel.** Comprueba que `AI_SERVICE_URL` sigue siendo el dominio de ngrok y que el chatbot de evaluación está habilitado para el usuario 1.
3. **Ensayo completo** de los pasos B a E con una URL de prueba. Retira después su indicador en WorkOS.
4. **Pendiente de seguridad recomendado:** en WorkOS Staging, reducir la sesión máxima de 365 a 7 días. **No** limita las autorizaciones MCP; para eso hay que revocarlas (paso F).

## Día de la presentación

Todos los comandos se ejecutan en `D:\Study\Taller Integrador I\ERP_with_LoRA\ai-service`. Abreviatura: `$p = ".\scripts\presentacion\presentacion.ps1"`.

**A. Estado y Neon (solo lectura)**
```powershell
& $p estado
$env:PYTHONPATH = "src"; .\.venv-mcp\Scripts\python.exe -m ai_service.mcp_server.identidad_neon verificar
```
- Esperado: `15 OK` y **2 FALLO conocidos**. Son `payroll_parameter` y `payroll_parameter_id_seq`, de la migración `add_payroll` de otro módulo, ilegibles para Modelo R y el MCP.
- **Cualquier otro FALLO: no publiques el MCP.**

**B. Servicios del ERP** (XiYanSQL, después FastAPI con `-Modo optimizado -UsuarioEvaluador '1,90001,90002' -ExplainEffort low -Perfil <perfil>` y ngrok, cada uno en su ventana):
```powershell
& $p servicios -ConNgrok                                   # perfil 'estable' (comportamiento anterior)
& $p servicios -ConNgrok -Perfil final                     # configuración final recomendada de Modelo R
& $p servicios -ConNgrok -Perfil final -Componentes contable,interprete   # activación progresiva (orden: contable, interprete, integral, compuestas, robustez, definiciones)
```
- Perfiles y componentes: `scripts\perf\perfiles_modelo_r.json`. Ambos perfiles borran del proceso las banderas heredadas (experimentos, reproducción de evaluación y trazas a archivo).
- Esperado: FastAPI `/v1/health: 200` y ngrok `/v1/health: 200`.
- Si ya arrancaste ngrok tú mismo, omite `-ConNgrok`.
- **Comprueba el chatbot:** entra en el ERP de Vercel con el usuario 1 y haz una pregunta. La ventana de FastAPI mostrará `[PERF] … canal=proxy`.

**C. Túnel del MCP** (con el MCP detenido). Por defecto se usa el **túnel con nombre** `modelo-r-mcp` con la URL fija `https://mcp.modelorerp.dev`:
```powershell
& $p tunel            # túnel con nombre: cloudflared tunnel run --token-file (sin servicio de Windows)
& $p tunel -Rapido    # plan B: Quick Tunnel con URL aleatoria (exige registrar esa URL en WorkOS)
```
- Esperado: `Túnel sin servicio detrás … 502` y la URL en amarillo.
- **Requisitos del túnel con nombre:**
  - el token se guarda una sola vez con `& $p token` (entrada oculta, archivo `%LOCALAPPDATA%\erp-mcp\cloudflared-modelo-r.token` solo accesible por tu usuario);
  - `TUNNEL_TOKEN` no debe estar definida;
  - la ruta *Published application* `mcp.modelorerp.dev → http://127.0.0.1:8100` debe tener **vacío** el «HTTP Host Header», para que llegue el `Host` público que exige el MCP.
- `--loglevel` siempre es `info`. Con `debug`, cloudflared registraría el `Authorization: Bearer` de los clientes.

**D. WorkOS (manual)**
1. Ve a Staging → Connect → Configuration → MCP Auth → **Edit MCP resources**.
2. Comprueba que existe **exactamente** `https://mcp.modelorerp.dev/mcp`. Con la URL fija se registra una sola vez; con `-Rapido`, añade `https://<subdominio>.trycloudflare.com/mcp` en cada sesión.
3. **No** la marques como predeterminada y no toques `http://localhost:8100/mcp`.

**E. Configurar, verificar y publicar el MCP**
```powershell
& $p configurar -Url https://mcp.modelorerp.dev/mcp   # .env.mcp + verificar_publico 25/25 y túnel 6/6
& $p publicar   -Url https://mcp.modelorerp.dev/mcp   # pide escribir la URL registrada en WorkOS
```
`publicar`:
1. arranca el MCP (`vista`, audiencia exacta);
2. comprueba desde fuera: 401 con `resource_metadata` https. Si no, **detiene el MCP**;
3. abre la ventana del registro del MCP;
4. ejecuta las pruebas de seguridad públicas (esperado **16/16**).

**Demostración:**
1. Abre Inspector en `http://127.0.0.1:6274` (no en `localhost`): `npx -y @modelcontextprotocol/inspector@2.11.0`.
2. Elige Streamable HTTP con URL `https://<subdominio>.trycloudflare.com/mcp` y pulsa Connect para iniciar sesión con OAuth.
3. Ejecuta `consultar_erp`. El `id_traza` debe aparecer igual en la ventana del MCP y en la de FastAPI (`canal=mcp`).

**F. Apagado**
```powershell
& $p apagar -CerrarTunel     # detiene MCP y túnel (PID verificados) y restaura .env.mcp al perfil local
```
Después:
1. En WorkOS:
   - **URL fija:** el recurso `https://mcp.modelorerp.dev/mcp` puede conservarse, pero sus autorizaciones (refresh tokens) no caducan. Revócalas, o elimina el recurso si no vas a publicar pronto.
   - **Quick Tunnel:** **elimina el indicador** `https://<subdominio>.trycloudflare.com/mcp`. Según WorkOS, elimina en cascada sus autorizaciones.
2. Si quieres certeza, revoca también el cliente DCR de esa sesión (ver [PUBLICO.md](../../deploy/mcp/PUBLICO.md)).
3. Cierra FastAPI, XiYanSQL y ngrok con `Ctrl+C` en sus ventanas.

## Recuperación durante la exposición

| Fallo | Acción (sin tocar lo demás) |
|---|---|
| El túnel cae | **Con nombre:** `scripts\mcp\detener_mcp.ps1`, cierra la ventana del túnel, `& $p tunel` y `& $p publicar -Url https://mcp.modelorerp.dev/mcp` (misma URL: no hace falta tocar WorkOS ni `configurar`). **Quick Tunnel:** `& $p apagar -CerrarTunel`, `& $p tunel -Rapido`, registra la URL nueva en WorkOS, `configurar` y `publicar`, y vuelve a iniciar sesión en Inspector. |
| `estado`: «1 cloudflared sin registrar» tras `tunel` | `& $p tunel -Recuperar`. Adopta el proceso **sin abrir otro** solo si su orden es exactamente la de `tunel` (`--token-file` protegido), el `tunnelID` del registro coincide con el del token y la regla de entrada es `mcp.modelorerp.dev → 127.0.0.1:8100`. Si no, ciérralo con `Ctrl+C` en su ventana y repite `& $p tunel`. |
| Cloudflare responde 403 con una página HTML | Alguna protección de la zona `modelorerp.dev` (p. ej. Bot Fight Mode) bloquea clientes que no son navegadores. Revísala en el panel de Cloudflare; el MCP no cambia. |
| El MCP no responde | `scripts\mcp\detener_mcp.ps1` y `& $p publicar -Url …` (misma URL; no requiere WorkOS). |
| "El ERP no está disponible" en el MCP | Mira la ventana de FastAPI. Si es la etapa `explicacion`, confirma `explicar=low` en su arranque. Si FastAPI cayó: `Ctrl+C` en su ventana y `& $p servicios`. |
| XiYanSQL cae (GPU/WSL) | Cierra su ventana y `& $p servicios`. Si falta VRAM, cierra otras aplicaciones que usen la GPU. |
| El chatbot web falla y ngrok da 400 | ngrok no reescribe el `Host`: reinícialo con tu comando probado. |
| Error OAuth "URI de redirección no válida" | Inspector abierto en `localhost`: usa `http://127.0.0.1:6274`. |
| Demasiadas consultas | Límite de 10 por minuto por usuario: espera un minuto. |

**Plan B si Internet o el túnel fallan:** demostración local del MCP, perfil local con `scripts\mcp\iniciar_mcp.ps1` e Inspector en `http://localhost:8100/mcp`. Sigue usando OAuth, la identidad `vista` y la correlación de `id_traza`.

## Staging frente a Production

| | Presentación (ahora) | Producción formal |
|---|---|---|
| OAuth | WorkOS **Staging** | WorkOS **Production** (activarlo puede requerir datos de facturación; sin verificar) |
| URL del MCP | **Fija**: `https://mcp.modelorerp.dev/mcp` (túnel con nombre `modelo-r-mcp`, arrancado a mano). Plan B: Quick Tunnel | La misma URL estable, con el túnel como servicio y supervisión |
| Identidad | `MCP_IDENTITY_MAP` con el `sub` de Staging | Otro emisor y otros `sub`: actualizar `MCP_OAUTH_ISSUER` y `MCP_IDENTITY_MAP` (solo configuración, sin código) |
| Disponibilidad | Solo mientras el PC está encendido | La misma limitación mientras siga en este PC |

**Staging es válido para la presentación**: es una demostración temporal con usuarios controlados. **Production es obligatorio** si hay usuarios reales, el servicio debe ser estable o la evaluación exige "producción formal". En ese caso hace falta un dominio y activar WorkOS Production, y no se contrata nada sin autorización.
