# `E2E-TABLEROS-02` — Ciclo de Vida Completo de Enlaces Compartidos (`/share/[uuid]`)

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-TABLEROS-02` |
| **Módulo** | Tableros BI (`/dashboards/config/secciones`, `/dashboards/config/tableros`, `/dashboards/config/enlaces`, `/share/[uuid]`) |
| **Archivo de prueba** | [`dashboards-share-lifecycle.spec.ts`](../../dashboards-share-lifecycle.spec.ts) |
| **Describe Playwright** | `Escenario 10 (Tableros BI): Ciclo de Vida de Enlaces Compartidos (/share/[uuid])` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`selectAdaptiveOption`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el ciclo completo de emisión, consumo y revocación de **enlaces compartidos por UUID** en Tableros BI: creación autocontenida de un tablero publicado, generación de un enlace compartido en `/dashboards/config/enlaces`, copia real del URL mediante la API del portapapeles del navegador, renderizado público/compartido en `/share/[uuid]`, desactivación del switch `Activo` y comprobación inmediata del bloqueo en `/share/[uuid]` (`Enlace no disponible`).

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* La prueba no depende de tableros creados por `E2E-TABLEROS-01`: genera su propia sección y tablero publicado al inicio para ejecutarse en cualquier orden.
* Permisos de portapapeles otorgados al contexto del navegador en Playwright (`clipboard-read`, `clipboard-write`).

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/dashboards/config/secciones` | Alta de sección propia | `Nueva Sección`, `Guardar Sección` |
| `/dashboards/config/tableros` | Alta de tablero publicado propio | `Nuevo Tablero`, switch `Publicado`, `Crear Tablero`, buscador `Buscar tablero por nombre` |
| `/dashboards/config/enlaces` | Generación, copia y revocación del enlace | `Crear Enlace`, placeholder `Compartido con Dirección`, `Generar Enlace`, buscador `Buscar enlace por nombre`, `Copiar URL al portapapeles`, `button[title='Enlace activo']` / `button[title='Enlace desactivado']` |
| `/share/[uuid]` | Validación de acceso activo y bloqueo posterior | Nombre del tablero (activo) / heading `Enlace no disponible` (revocado) |

---

## 4. Flujo detallado paso a paso

1. **Preparación autocontenida del tablero publicado:**
   * En `/dashboards/config/secciones`, crea `sectionName` (`uniqueTag("Sección Share E2E")`).
   * En `/dashboards/config/tableros`, crea `dashboardName` (`uniqueTag("Tablero Share E2E")`) asociado a `sectionName`, activa el switch `Publicado`, guarda (`Crear Tablero`) y confirma su presencia filtrando por `Buscar tablero por nombre`.
2. **Creación del enlace compartido (`/dashboards/config/enlaces`):**
   * Pulsa `Crear Enlace`, completa la etiqueta `shareLabel` (`uniqueTag("Enlace Dirección E2E")`), selecciona `dashboardName` mediante `selectAdaptiveOption` y pulsa `Generar Enlace`.
   * Filtra en `Buscar enlace por nombre` con `shareLabel` y valida que la fila muestra tanto `shareLabel` como `dashboardName`.
3. **Copia de URL y verificación de acceso activo (`/share/[uuid]`):**
   * Otorga permisos `clipboard-read` y `clipboard-write` al `BrowserContext`.
   * Pulsa `Copiar URL al portapapeles` en la fila del enlace y lee `navigator.clipboard.readText()`, validando el patrón `/share/[0-9a-f-]+`.
   * Navega a `shareUrl`, ejecuta `assertNoServerError` y comprueba que NO aparece `Enlace no disponible` y sí se renderiza `dashboardName`.
4. **Revocación del enlace y validación de bloqueo:**
   * Regresa a `/dashboards/config/enlaces`, filtra por `shareLabel` y hace clic sobre `button[title='Enlace activo']`.
   * Verifica que el control cambia a `button[title='Enlace desactivado']`.
   * Vuelve a visitar `shareUrl` (`/share/[uuid]`) y confirma que se muestra el encabezado `Enlace no disponible` junto con el mensaje `no existe, ha expirado o ha sido revocado`.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Generación válida de UUID compartido, integración correcta con portapapeles, carga limpia del tablero compartido cuando `isActive = true` e invalidación inmediata del acceso cuando `isActive = false`.
* **Idempotencia:** Totalmente independiente del orden de ejecución gracias a sus propios datos únicos (`uniqueTag`) y filtrado por buscador en tablas paginadas.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/dashboards-share-lifecycle.spec.ts
npx playwright test test/functional/dashboards-share-lifecycle.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/dashboards-share-lifecycle.spec.ts
```
