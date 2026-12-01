# Evidencias del MCP (Modelo R v1.7)

Capturas tomadas manualmente por el estudiante y guardadas en `evidencias/` (no se versionan sin autorización).

| ID | Prueba | Captura | Resultado |
|---|---|---|---|
| MCP-01 | Entorno inicial y Git | `MCP-01-entorno.png` | Tomada |
| MCP-02 | Dry-run, instalación del SDK y aislamiento de `.venv` | `MCP-02a-dryrun.png`, `MCP-02b-instalacion.png`, `MCP-02c-verificacion.png` | Tomadas |
| MCP-03 | Inicio del servidor stdio y verificación del protocolo | `MCP-03a-inicio.png`, `MCP-03b-stdio-verificado.png` | Tomadas |
| MCP-04 | MCP Inspector conectado (0 herramientas en esta fase) | `MCP-04-inspector.png` | Tomada |
| MCP-05 | Fallo de configuración, consulta real a Modelo R (`respondida`, ~20 s) y logs | `MCP-05*.png` (3) | Tomadas; correlación de `id_traza` pendiente de comparar |
| MCP-06 | Rechazos de seguridad en vivo (9/9); pytest MCP 24 y regresión 597 | `MCP-06a-seguridad.png`, `MCP-06b-pytest.png` | Tomadas |
| MCP-07 | Streamable HTTP + OAuth (WorkOS) con consulta real `respondida`; rechazos 14/14 | `MCP-07a-oauth.png`, `MCP-07b-rechazos.png` | Tomadas; correlación exacta de `id_traza` pendiente (prefijo coincidente) |
| MCP-08.1 | Rol `mcp_identity_ro` + vista `mcp_identity_v` en Neon (administrador), autorrotación y verificación | — | Completada: `rotar` 6 OK, `verificar` 17 OK, 0 FALLO; huella de ACL sin diferencias |
| MCP-08.2 | Fuente de identidad `vista` con OAuth real (WorkOS) desde MCP Inspector, solo local | Las que tome el estudiante | Completada (2026-11-03). Ver detalle abajo |
| MCP-08.3 | Perfil público preparado y deshabilitado (`MCP_PUBLIC_ENABLED=0`), scripts con verificación de PID, auditoría de fallos con `id_traza` | — | Completada (2026-11-03): pytest MCP 103 (185 subpruebas), regresión de Modelo R 597, OAuth en vivo 14/14. Sin túnel |
| MCP-08.4 | Quick Tunnel abierto con el MCP detenido (502), audiencia HTTPS registrada en WorkOS, verificación previa en proceso | Tomadas personalmente por el estudiante | Completada: `--comprobar-tunel` 6/6, `verificar_publico` 25/25 |
| MCP-08.5 | Demostración pública: cliente MCP por HTTPS + OAuth, consulta real, pruebas de seguridad públicas y correlación con FastAPI | `MCP-08-demo-final.png` y demás capturas, tomadas personalmente por el estudiante | Completada: `respondida`, `id_traza` `mcp-47dd59df2b773b94` idéntico en MCP y FastAPI (`canal: mcp`), seguridad pública 16/16 |
| MCP-08.6 | Apagado seguro, restauración del perfil local y retirada del recurso temporal en WorkOS | Tomadas personalmente por el estudiante | Completada: apagado confirmado (sin `cloudflared` ni MCP público; URL pública → 530) |
| MCP-08 | Túnel HTTPS, consulta remota y recuperación/apagado | Tomadas personalmente por el estudiante | **Finalizada** (2026-11-03) |

## MCP-08.4 a MCP-08.6: detalle (2026-11-03)

Todas las capturas de esta fase las tomó **personalmente el estudiante**. Ningún agente generó imágenes de evidencia.

- **URL temporal:** `https://doom-nest-assume-input.trycloudflare.com`, con Quick Tunnel 2026.10.0 hacia `http://127.0.0.1:8100`. Ya no está disponible.
- **WorkOS (staging):** indicador público añadido, sin marcarlo como predeterminado. El local `http://localhost:8100/mcp` se mantuvo como predeterminado.
- **Antes de exponer:**
  - túnel con el MCP detenido → 502 (`--comprobar-tunel` 6/6);
  - `verificar_publico` 25/25 en proceso, sin abrir puertos: Host, Origin, metadatos RFC 9728, tokens falsificados, rutas y `/health`.
- **Arranque público** (`iniciar_mcp.ps1 -Perfil publico`):
  - fuente `vista`, audiencia HTTPS exacta, Host exacto y límites de 60/min y 4 en curso;
  - el túnel conservó el Host público: `POST /mcp` sin token → 401 con `resource_metadata` https.
- **Seguridad sobre la URL pública** (`pruebas_oauth`): 16/16 rechazos correctos.
- **Demostración:**
  - MCP Inspector → `erp-modelo-r-publico` por HTTPS con OAuth;
  - `consultar_erp` → `respondida`, "Hay 20 productos en carta y stock";
  - `id_traza` `mcp-47dd59df2b773b94` en la auditoría del MCP (HTTP 200, `respondida`) y en el evento `consulta_asistente` de FastAPI (`canal: mcp`, HTTP 200, `respondida`).
- **Apagado (MCP-08.6):**
  - MCP público detenido con `detener_mcp.ps1` (PID verificados), puerto 8100 libre y túnel → 502;
  - `.env.mcp` restaurado desde el respaldo privado: audiencia `http://localhost:8100/mcp`, perfil público desactivado, fuente `vista`;
  - FastAPI, XiYanSQL y Neon sin cambios; sin cambios fuera de `ai-service`.
- **Apagado confirmado** tras la intervención del estudiante:
  - el estudiante cerró el túnel con `Ctrl+C`; no queda ningún `cloudflared` y el puerto de métricas 20241 está cerrado;
  - no queda ningún proceso del MCP y el puerto 8100 está libre;
  - la URL pública responde **530**: Cloudflare no tiene ningún túnel registrado para ese nombre.
- **WorkOS (acción del estudiante):** se eliminó el indicador `https://doom-nest-assume-input.trycloudflare.com/mcp` y se conservó el local predeterminado `http://localhost:8100/mcp`.
  - Según la documentación MCP de WorkOS, eliminar un indicador elimina en cascada las autorizaciones y refresh tokens asociados.
  - **No se verificó directamente:** el panel no muestra autorizaciones y la API exige la clave privada `sk_`, que no se usó.
  - El cliente DCR de la demostración (`…WSBVZN`) sigue registrado; el local (`…X43S4D`) se conserva.
- **Limpieza:** se borraron el respaldo temporal de `.env.mcp`, `cloudflared.pid` y la referencia al registro del túnel. Se conservan:
  - `neon-roots.pem`;
  - la huella de ACL de referencia (sin modificar);
  - el token de XiYanSQL;
  - los registros de `%LOCALAPPDATA%\erp-mcp\logs`.
- **Cambios externos en Neon** (documentados; no se modificaron la referencia de ACL ni los permisos):
  1. `public.payroll_parameter` (tabla nueva);
  2. `public.payroll_parameter_id_seq` (secuencia nueva).

  Los dos proceden de la migración Prisma `20261105100000_add_payroll` de otro módulo, aplicada a las 18:45 hora local.
  - Dueño `neondb_owner`, sin ACL; ilegibles para `PUBLIC`, Modelo R (`xiyansql_readonly`) y `mcp_identity_ro`.
  - `verificar` los informa como 2 diferencias de huella y "35/49 legibles (antes 35/48)": Modelo R sigue leyendo 35 tablas.
  - No afectan a la seguridad del MCP.

## MCP-08.2: detalle (2026-11-03)

- **Configuración:** fuente `vista`; identidad con `mcp_identity_ro` por el endpoint directo (`verify-full`, `channel_binding=require`), distinta de la credencial de Modelo R. Se retiró `MCP_IDENTITY_SOURCE=modelo_r_temporal` de `.env.mcp`.
- **Pruebas:**
  - `identidad_neon verificar`: 17 OK, 0 FALLO;
  - pytest MCP: 80 pasan (133 subpruebas);
  - regresión de Modelo R: 597 pasan, 4 omitidas;
  - `.venv` intacto (mismo hash de `pip freeze`);
  - rechazos OAuth en vivo: 14/14;
  - rechazos del canal MCP→FastAPI: 9/9.
- **Servicios:** todos solo en `127.0.0.1`: MCP en `:8100`, FastAPI en `:8002`, XiYanSQL en `:8011` e Inspector en `:6274`. Sin túnel.
- **Consulta real con OAuth:** `consultar_erp` → `respondida`, "Hay 20 productos registrados."
  - `id_traza` `mcp-5bb0c3ae43a1a8cc`, **idéntico** en la auditoría del MCP (`herramienta_mcp`, HTTP 200, `respondida`) y en el evento `consulta_asistente` de FastAPI (`canal: mcp`, HTTP 200, `respondida`).
  - Con esto queda cerrada la correlación exacta que estaba pendiente en MCP-05 y MCP-07.
- **Incidencias resueltas durante la prueba:**
  1. **Explicación con `reasoning.effort=minimal`:** `gpt-6-luna` responde HTTP 400 `unsupported_value` y FastAPI devolvía 503. Se corrigió arrancando FastAPI con `-ExplainEffort low`, sin cambios de código; tras el reinicio no se repitió el error.
  2. **Inspector abierto en `localhost:6274`:** su cliente DCR (de MCP-07) solo tiene registrado `http://127.0.0.1:6274/oauth/callback`, así que WorkOS rechazaba la URI de redirección. Se resolvió usando Inspector en `http://127.0.0.1:6274`.
