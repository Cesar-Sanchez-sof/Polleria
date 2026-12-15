# `E2E-AUTH-00` — Autenticación Única Compartida y Base Técnica E2E

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-AUTH-00` |
| **Alcance** | Transversal a los 5 módulos (Ventas, Compras, Contabilidad, RR. HH. y Tableros BI) |
| **Archivos clave** | [`auth.setup.ts`](../../auth.setup.ts), [`helpers/e2e.ts`](../../helpers/e2e.ts), [`playwright.config.ts`](../../../../playwright.config.ts), [`.env.test.example`](../../../../.env.test.example) |
| **Proyecto Playwright** | `setup` (ejecutado como dependencia previa de `chromium`) |
| **Artefacto de sesión** | `test/functional/.auth/admin.json` (ignorado en Git) |

---

## 1. Objetivo y motivación

Evitar que cada una de las **10 pruebas E2E** tenga que navegar a `/login` e iniciar sesión repetidamente contra la base de datos. Con el patrón oficial `setup` + `storageState` de Playwright:

1. Se autentica **una sola vez** al usuario administrador al inicio de la ejecución.
2. Se persisten las cookies/sesión en `test/functional/.auth/admin.json`.
3. Todas las pruebas de los 5 módulos (`chromium`) arrancan con la sesión ya iniciada.
4. Si una prueba se ejecuta de manera aislada o la sesión expirara, el helper `ensureAuthenticated` detecta el redireccionamiento a `/login` o `/security/login` y vuelve a iniciar sesión automáticamente sin romper la prueba.

---

## 2. Cómo se implementó la base técnica

### A. Proyecto `setup` y dependencia en `playwright.config.ts`
* Se configuró [`playwright.config.ts`](../../../../playwright.config.ts) cargando `.env.test` (`override: true`), con `workers: 1`, `fullyParallel: false`, `timeout: 120000`, `navigationTimeout: 40000` y `retries: process.env.CI ? 2 : 1`.
* Se definieron dos proyectos encadenados:
  * **`setup`**: ejecuta `testMatch: /.*\.setup\.ts/` ([`auth.setup.ts`](../../auth.setup.ts)).
  * **`chromium`**: tiene `dependencies: ["setup"]` e inyecta `storageState: "test/functional/.auth/admin.json"` en cada contexto de navegador.
* Grabación de video configurable mediante variable de entorno:
  * Por defecto (`PLAYWRIGHT_VIDEO` no definido): `"retain-on-failure"`.
  * Con `PLAYWRIGHT_VIDEO=on`: `"on"` (genera archivos `.webm` incluso en ejecuciones exitosas).

### B. Script de autenticación única (`auth.setup.ts`)
1. Crea el directorio `test/functional/.auth` si no existe (`fs.mkdirSync(..., { recursive: true })`).
2. Llama a `loginAsAdmin(page)` desde [`helpers/e2e.ts`](../../helpers/e2e.ts).
3. Guarda cookies y almacenamiento del contexto con `page.context().storageState({ path: authFile })`.

### C. Utilidades compartidas en `helpers/e2e.ts`
Todas las specs de los 5 módulos reutilizan funciones comunes para evitar duplicación de lógica:
* `ADMIN_CREDENTIALS`: toma `E2E_USERNAME` / `E2E_PASSWORD` (por defecto `admin` / `Password123!`).
* `loginAsAdmin(page)`: ingresa a `/login`, completa `#usuario` y `#password`, envía el formulario, espera salir de `/login` / `/security/login` y verifica ausencia de errores de credenciales o servidor.
* `ensureAuthenticated(page, targetPath)`: navega a la ruta objetivo asumiendo `storageState` activo; si redirige al login, ejecuta `loginAsAdmin(page)` y vuelve a navegar a `targetPath`.
* `openFiltersIfCollapsed(page)`: localiza el botón `Activar filtros` / `Ocultar filtros` y lo expande solo si `aria-expanded !== "true"`.
* `selectAdaptiveOption(container, matcher)`: soporta tanto `SearchableSelect` (`button[role="combobox"]` cuando hay más de 5 opciones) como `<select>` nativo de `AdaptiveSelect`.
* `uniqueTag(prefix)` y `uniqueDni()`: generan etiquetas únicas y DNIs en rango `80000000–89999999` para mantener idempotencia entre corridas repetidas.
* `assertNoServerError(page)`: comprueba que el cuerpo de la página no muestre `Error interno del servidor`.

### D. Aislamiento de entorno y Git (`.env.test.example` y `.gitignore`)
* [`.env.test.example`](../../../../.env.test.example) documenta la plantilla para `.env.test` (`DATABASE_URL`, `SESSION_SECRET`, `NEXT_PUBLIC_APP_URL="http://localhost:3001"`, `TZ="America/Lima"`).
* `.gitignore` excluye `.env.test`, `test/functional/.auth/`, `test/playwright-results/`, `test-results/` y `test/playwright-latest.json` para no versionar credenciales ni artefactos temporales de ejecución.

---

## 3. Verificación rápida de la autenticación

```powershell
npx playwright test --project=setup
npx playwright test --project=setup --headed
```

## Notas de estabilidad

* En el arranque en frío del servidor dev, Next compila `/login` y la ruta de destino; el setup puede tardar 25–55 s. Por eso `loginAsAdmin` espera hasta 90 s la redirección post-login y el setup fija `setup.setTimeout(180000)`.
* Antes de autenticar, el setup repone el stock de los platos de la carta (`helpers/restock.ts`, omitible con `E2E_RESTOCK=0`) para que los escenarios de Ventas no fallen por platos agotados en la BD persistente.
* El setup también elimina los permisos de RRHH creados por corridas E2E previas (`cleanupE2ELeaves()`), para que el escenario 8 siempre encuentre fechas libres.
