# `E2E-TABLEROS-01` — Secciones, Tablero Publicado con Permisos, Constructor de Widgets y Persistencia

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-TABLEROS-01` |
| **Módulo** | Tableros BI (`/dashboards`, `/dashboards/config/secciones`, `/dashboards/config/tableros`, `/dashboards/[id]`, `/dashboards/[id]/edit`) |
| **Archivo de prueba** | [`dashboards-create-editor.spec.ts`](../../dashboards-create-editor.spec.ts) |
| **Describe Playwright** | `Escenario 9 (Tableros BI): Secciones, Tableros, Constructor de Widgets y Persistencia` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`selectAdaptiveOption`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar de extremo a extremo la configuración administrativa y el editor visual de **Tableros BI**: creación de una sección organizativa, alta de un tablero publicado con asignación explícita de permisos (`Ver` y `Editar`) al rol `ADMIN`, diseño de widgets en el lienzo interactivo (widget de texto con banner + visual analítico conectado a dataset, dimensión y medida reales), guardado y persistencia tras recarga completa, y visibilidad final en la barra lateral de navegación de Tableros BI.

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado con rol `ADMIN`.
* Catálogo semántico de BI operativo (`Ventas y Facturación`, etc.) para poblar los campos del `Panel de Propiedades`.
* El módulo BI no requiere seed previo para las tablas de secciones o tableros: la prueba crea sus propios recursos.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/dashboards/config/secciones` | Alta y verificación de sección | `Nueva Sección`, `Guardar Sección`, buscador `Buscar sección por nombre` |
| `/dashboards/config/tableros` | Creación de tablero, permisos y publicación | `Nuevo Tablero`, placeholder `KPIs de Ventas Diarias`, `selectAdaptiveOption`, `Asignar Roles` (`Buscar rol` → `ADMIN` → checkbox `Editar` → `Guardar Selección`), switch `Publicado`, `Crear Tablero`, buscador `Buscar tablero por nombre`, link `Ver` |
| `/dashboards/[id]` | Vista de lectura y verificación tras guardar | Heading del tablero, insignia `Publicado`, links `Editar diseño` / `Configurar Widgets` |
| `/dashboards/[id]/edit` | Constructor visual del tablero | Botón `Insertar Texto`, `#dashboard-canvas-grid [data-widget-id]`, textarea `Escribe tu texto o título aquí`, botón `Añadir visual`, `Panel de Propiedades`, `button[title='Asignar al pozo de dimensión']`, `button[title='Agregar a valores']`, `Guardar Diseño` |
| `/dashboards` | Presencia en navegación lateral BI | Aside `Vistas y Tableros` |

---

## 4. Flujo detallado paso a paso

1. **Creación de sección (`/dashboards/config/secciones`):**
   * Genera identificadores únicos (`sectionName`, `dashboardName`, `bannerText`).
   * Pulsa `Nueva Sección`, llena el nombre y guarda (`Guardar Sección`).
   * Filtra en `Buscar sección por nombre` (evita omisión por paginación de 10 filas cuando hay múltiples corridas) y confirma que la sección aparece en la tabla.
2. **Creación de tablero publicado con permisos `ADMIN` (`/dashboards/config/tableros`):**
   * Pulsa `Nuevo Tablero`, llena el nombre y vincula `sectionName` con `selectAdaptiveOption`.
   * Abre `Asignar Roles` (`Grupos de acceso (Roles)`), filtra `ADMIN` en `Buscar rol`, marca el checkbox `Editar` (que habilita también `Ver`) y confirma con `Guardar Selección`.
   * Activa el switch `Publicado` si está desactivado (`!class.includes("bg-primary")`) y pulsa `Crear Tablero`.
   * Filtra en `Buscar tablero por nombre`, valida la fila con `dashboardName` y `sectionName`, y navega al detalle mediante `Ver`.
3. **Acceso al constructor (`/dashboards/[id]` → `/dashboards/[id]/edit`):**
   * Verifica encabezado `dashboardName` y estado `Publicado`.
   * Ingresa al modo edición (`Editar diseño` o `Configurar Widgets`).
4. **Diseño de widgets y guardado:**
   * Pulsa `Insertar Texto`, hace clic sobre la tarjeta recién agregada en `#dashboard-canvas-grid [data-widget-id]` para asegurar foco en `Panel de Propiedades`, y escribe `bannerText` en `Escribe tu texto o título aquí`.
   * Pulsa `Añadir visual`, espera a que cargue el selector de datasets en `Panel de Propiedades`, selecciona el dataset de `Ventas`/`Pedidos`/`Ingresos`/`Compras` con `selectAdaptiveOption`, y asigna la primera dimensión (`Asignar al pozo de dimensión`) y la primera medida (`Agregar a valores`).
   * Pulsa `Guardar Diseño` y espera la redirección automática a `/dashboards/[id]`.
5. **Verificación de persistencia y barra lateral BI:**
   * Comprueba que `bannerText` se renderiza en `/dashboards/[id]`, ejecuta `page.reload({ waitUntil: "domcontentloaded" })` y re-valida que `bannerText` persiste y no aparece el estado vacío `Lienzo de widgets listo`.
   * Navega a `/dashboards`, verifica que `Vistas y Tableros` lista tanto `sectionName` como `dashboardName` y ejecuta `assertNoServerError`.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Creación completa de sección y tablero publicado con permisos `ADMIN`, edición combinada de widget de texto + visual conectado a dataset semántico, validación Zod y guardado persistente tras recarga, y sincronización en el menú lateral BI.
* **Idempotencia:** Utiliza nombres únicos (`uniqueTag`) y filtrado explícito en tablas paginadas para operar de forma estable sin importar cuántos tableros/secciones existan previamente en `.env.test`.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/dashboards-create-editor.spec.ts
npx playwright test test/functional/dashboards-create-editor.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/dashboards-create-editor.spec.ts
```
