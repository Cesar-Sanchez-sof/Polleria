# MCP "ERP Claude"

Servidor MCP de **solo lectura** donde **el propio cliente (Claude) escribe el SQL**. El servidor no usa ningún
modelo propio (ni XiYanSQL/QLoRA ni OpenAI): entrega el conocimiento del ERP, valida el SQL y lo ejecuta con las
mismas barreras que Modelo R. Sirve para comparar a Claude con Modelo R y para hacer consultas desde Claude Desktop.

Código: `ai-service/src/ai_service/mcp_claude/`. Scripts: `ai-service/scripts/mcp_claude/`. Pruebas:
`ai-service/tests/test_mcp_claude.py`.

## Herramientas

| Herramienta | Qué hace | ¿Lee datos? |
|---|---|---|
| `estado_erp` | Conexión, modo activo, solo lectura y privilegios del rol | No |
| `obtener_esquema_erp(tablas?)` | Tablas autorizadas, columnas con tipo y claves foráneas | No |
| `recuperar_conocimiento_erp(pregunta, k=5)` | Reglas contables y de negocio, fórmulas y patrones SQL del corpus RAG v2.1.3 | No |
| `validar_sql(sql)` | Valida un `SELECT` sin ejecutarlo: allowlist de tablas y columnas, operaciones, límites y regla P-4 | No |
| `ejecutar_sql(sql)` | Valida y ejecuta en solo lectura: transacción `READ ONLY`, 5 s y un máximo de 50 filas | Sí |

Barreras reutilizadas sin cambios de Modelo R: allowlist de 25 tablas, `SqlValidator`, filtro P-4 y
`PostgresReadOnlyExecutor`, que revalida antes de ejecutar. Límite de 20 consultas por minuto (`MCP_CLAUDE_MAX_PER_MINUTE`, de 1 a 60) y
de 50 filas (`MCP_CLAUDE_MAX_ROWS`). La auditoría va a `stderr` con la herramienta, el código, el hash del SQL y los
tiempos; nunca guarda filas ni preguntas.

## Arquitectura

```
Claude Desktop ──stdio──► python -m ai_service.mcp_claude ──► SqlValidator ──► PostgresReadOnlyExecutor ──► BD del modo
                                   │
                                   └── conocimiento: allowlist, esquema Prisma, módulos del ERP, corpus RAG v2.1.3
```

| Archivo | Responsabilidad |
|---|---|
| `config.py` | Carga y valida la configuración. Falla de forma segura: si algo no cuadra, el servidor no arranca. |
| `server.py` | Herramientas, conocimiento y comprobación de permisos efectivos del rol (`verify_operational_role`). |
| `__main__.py` | Arranque por stdio y modo `--verificar`. |
| `http.py` | Variante Streamable HTTP para Claude.ai a través del túnel, con OAuth de WorkOS (reutiliza la capa HTTP del MCP Modelo R). |
| `redaction.py` | Limpieza de valores sensibles en las respuestas. |

## Modos (`MCP_CLAUDE_MODE`)

| Modo | Base de datos | Condiciones |
|---|---|---|
| `evaluacion` (por defecto) | `MCP_CLAUDE_DSN`: copia congelada y aislada en `127.0.0.1` (puerto 5466, base `erp_mcp_claude`) | Solo loopback; nunca el puerto 5455 ni un host remoto |
| `operativo` | `MCP_CLAUDE_DSN_OPERATIVO`: Neon real | Rol `ai_readonly` con GRANT por columna, host `*.neon.tech` y TLS obligatorio. Al arrancar se comprueban los permisos efectivos; si no son mínimos, el modo queda cerrado |

**Excepción de demostración.** `MCP_CLAUDE_EXCEPCION_DEMO=xiyansql_readonly` reutiliza la conexión de Modelo R
(`DATABASE_URL_READONLY` de `ai-service/.env`) cuando no se dispone del rol `ai_readonly` en Neon:
- Ese rol lee fuera de la allowlist, así que la barrera efectiva pasan a ser la allowlist, el validador y la revalidación del MCP.
- La advertencia `LEE_FUERA_DE_ALLOWLIST` aparece siempre, en el estado y en cada resultado.
- La variante HTTP **no** admite esta excepción: con ese rol no arranca.

Las variables se leen del entorno o de `ai-service/.env.mcp-claude`, que está ignorado por Git.

## Instalación

```powershell
cd ai-service
py -3.11 -m venv .venv-mcp-claude
.venv-mcp-claude\Scripts\python.exe -m pip install -r requirements\mcp-lock.txt -c requirements\mcp-constraints.txt
.venv-mcp-claude\Scripts\python.exe -m pip install sqlglot
.venv-mcp-claude\Scripts\python.exe -m pip install -r requirements\mcp-dev.txt -c requirements\mcp-constraints.txt   # pruebas
```

## Uso con Claude Desktop (stdio)

Añade el servidor en `%APPDATA%\Claude\claude_desktop_config.json` y adapta las rutas a tu clon:

```json
{
  "mcpServers": {
    "ERP Claude": {
      "command": "<ruta-del-repo>\\ai-service\\.venv-mcp-claude\\Scripts\\python.exe",
      "args": ["-m", "ai_service.mcp_claude"],
      "env": {
        "PYTHONPATH": "<ruta-del-repo>\\ai-service\\src",
        "MCP_CLAUDE_MODE": "operativo",
        "MCP_CLAUDE_EXCEPCION_DEMO": "xiyansql_readonly"
      }
    }
  }
}
```
Claude Desktop lanza y cierra el proceso por su cuenta. Para el modo `evaluacion`, quita las dos últimas variables y
prepara antes la base local (siguiente sección).

## Comprobar la configuración

```powershell
cd ai-service; $env:PYTHONPATH='src'
$env:MCP_CLAUDE_MODE='operativo'; $env:MCP_CLAUDE_EXCEPCION_DEMO='xiyansql_readonly'
.\.venv-mcp-claude\Scripts\python.exe -m ai_service.mcp_claude --verificar
```
Solo lee el catálogo de permisos, no datos de negocio. Salida esperada con la excepción de demostración:
```json
{"modo": "operativo", "habilitado": true, "motivos": [], "excepcion_demo": true, "advertencia": ["LEE_FUERA_DE_ALLOWLIST:143_columnas"]}
```
`"habilitado": false` indica en `motivos` qué falta (configuración, rol o permisos). Código de salida: 0 si está
habilitado, 1 si está bloqueado y 2 si la configuración no es válida.

## Base local del modo evaluación (WSL)

`scripts/mcp_claude/preparar_bd.py` crea una instancia PostgreSQL **aislada** en `127.0.0.1:5466` y no toca Neon:
```bash
~/erp_eval_pg/venv/bin/python ai-service/scripts/mcp_claude/preparar_bd.py iniciar   # instancia propia
~/erp_eval_pg/venv/bin/python ai-service/scripts/mcp_claude/preparar_bd.py cargar    # base erp_mcp_claude + rol ai_readonly
~/erp_eval_pg/venv/bin/python ai-service/scripts/mcp_claude/preparar_bd.py detener
```
- Carga los datos desde `eval/sql/results/modelo_r_comparacion_robust/A/ts/replica_neon.json`. Ese archivo está **ignorado por Git**: existe solo en el PC donde se generó la evaluación.
- La contraseña `mcp_claude_local` es de una instancia local con autenticación `trust` que solo escucha en loopback. No es un secreto.

## Variante remota para Claude.ai (opcional)

Solo con autorización y siguiendo el mismo procedimiento de túnel que [../mcp/PRESENTACION.md](../mcp/PRESENTACION.md):
- `scripts/mcp_claude/sincronizar_vivo.py` mantiene una copia **restringida** de Neon en `erp_mcp_claude_vivo` (5466). Copia solo las tablas y columnas de la allowlist, en una transacción por ciclo.
- `scripts/mcp_claude/iniciar_mcp_claude.ps1` y `detener_mcp_claude.ps1` arrancan y detienen el servidor HTTP en `127.0.0.1:8101`, verificando el PID.
- `scripts/mcp_claude/sustentacion.ps1` coordina la demostración (`estado`, `iniciar`, `detener`, `evaluacion`, `remoto`, `detener-remoto`).

## Pruebas

```powershell
cd ai-service; $env:PYTHONPATH='src;.'
.\.venv-mcp-claude\Scripts\python.exe -m pytest tests\test_mcp_claude.py -q    # 24 aprobadas (2026-12-15)
```
Cubren:
- la configuración por modo y el rechazo de DSN inseguros (otro rol, dueño, sin TLS, host que no es Neon);
- que las 5 herramientas sean de solo lectura y que validar y ejecutar rechacen sin tocar la base;
- el esquema, el conocimiento y la redacción de texto libre;
- la excepción de demostración;
- la variante remota: tablas limitadas a los módulos del usuario, sin acceso sin identidad válida y sin excepción de demostración.
