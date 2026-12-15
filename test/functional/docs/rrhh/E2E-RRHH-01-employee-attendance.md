# `E2E-RRHH-01` — Contratación de Personal, Contratos, Asistencia y Ficha en Directorio

| Campo | Detalle |
| :--- | :--- |
| **Identificador** | `E2E-RRHH-01` |
| **Módulo** | Recursos Humanos (`/hr/employees`, `/hr/contracts`, `/hr/attendance`, `/hr/directory`, `/hr/employees/[id]`) |
| **Archivo de prueba** | [`hr-employee-attendance.spec.ts`](../../hr-employee-attendance.spec.ts) |
| **Describe Playwright** | `Escenario 7 (Recursos Humanos): Contratación, Contratos, Asistencia y Directorio` |
| **Helpers utilizados** | [`ensureAuthenticated`](../../helpers/e2e.ts), [`openFiltersIfCollapsed`](../../helpers/e2e.ts), [`uniqueDni`](../../helpers/e2e.ts), [`uniqueTag`](../../helpers/e2e.ts), [`assertNoServerError`](../../helpers/e2e.ts) |

---

## 1. Objetivo y alcance

Validar el ciclo completo de incorporación (*onboarding*) de un trabajador en el módulo de Recursos Humanos: ejecución paso a paso del asistente multi-etapa **Contratar personal** (datos personales, contrato, horario semanal, omisión de cuenta de usuario y confirmación), validación del alta en **Empleados** y **Contratos**, registro/corrección de asistencia del día con cálculo seguro respecto a la hora de Lima (`UTC-5`), comprobación de persistencia tras recarga y consulta tanto en el **Directorio de Personal** como en la **ficha individual** (`/hr/employees/[id]`).

---

## 2. Precondiciones y datos requeridos

* Usuario administrador autenticado.
* Turnos base activos sembrados (`Preparación`, `Atención`, etc.) disponibles en la matriz de horarios del asistente de contratación.

---

## 3. Rutas y controles clave

| Ruta | Propósito en la prueba | Selectores / Controles principales |
| :--- | :--- | :--- |
| `/hr/employees` | Asistente de alta, búsqueda y acceso a ficha | Botón `Contratar personal`, `#p-dni`, botón `Consultar RENIEC`, `#p-first_name` y `#p-paternal_last_name` (solo lectura), `#p-phone`, `#p-email`, combos buscables `#position` y `#area`, `#base_salary`, `Copiar lunes a lun–sáb`, `Confirmar contratación`, link `Ver ficha` |
| `/hr/contracts` | Verificación del contrato vigente generado | `openFiltersIfCollapsed`, buscador por DNI, fila con apellido y `Mozo` |
| `/hr/attendance` | Corrección y persistencia de marcación diaria | Botón `Corregir`, `#c-in`, `#c-out`, `#c-notes`, `Guardar` |
| `/hr/directory` | Visibilidad en directorio institucional | Buscador por DNI, presencia del apellido |
| `/hr/employees/[id]` | Ficha detallada del trabajador | URL `/hr/employees/\d+`, presencia de DNI y apellido |

---

## 4. Flujo detallado paso a paso

1. **Asistente `Contratar personal` (`/hr/employees`):**
   * Genera identificadores únicos: `dni = uniqueDni()` (`8xxxxxxx`), `firstName = "Carlos"` y `lastName = uniqueTag("Quispe")` sanitizado.
   * **Paso 1 (Datos personales):** Llena `#p-dni`. Los nombres y apellidos son de solo lectura (verifica que `#p-first_name` no es editable) y se completan con `Consultar RENIEC`: la prueba intercepta `**/api/document-lookup**` con la respuesta simulada de json.pe (nombre `Carlos`, apellido paterno `lastName`) para ser determinista y no consumir cuota del proveedor. Verifica que `#p-first_name` y `#p-paternal_last_name` quedan completos y bloqueados; luego llena `#p-phone` (`987654321`) y `#p-email` (`${dni}@e2e.pe`) y pulsa `Continuar`.
   * **Paso 2 (Contrato):** Elige `Mozo(a)` en el combo buscable `#position` y `Salón` en `#area` (`pickTypeaheadOption`: escribe para filtrar y pulsa la opción), llena `#base_salary` (`1130`) y pulsa `Continuar`.
   * **Paso 3 (Horario):** Marca el primer turno del lunes en la tabla, pulsa `Copiar lunes a lun–sáb`, verifica que aparece `Jornada de ...` y pulsa `Continuar`.
   * **Paso 4 (Acceso al sistema, opcional):** Si el checkbox de creación de acceso aparece visible y marcado, lo desmarca para evitar colisiones de nombre de usuario y avanza con `Continuar`.
   * **Paso 5 (Confirmación):** Pulsa `Confirmar contratación` y espera el cierre del asistente.
2. **Validación en Empleados (`/hr/employees`) y Contratos (`/hr/contracts`):**
   * Abre filtros con `openFiltersIfCollapsed`, busca por `dni` en `Buscar por nombre, DNI o cargo` y verifica la fila con `dni` y `lastName`.
   * Navega a `/hr/contracts`, abre filtros, busca por `dni` y confirma la fila del contrato con `Mozo`.
3. **Registro/corrección de asistencia del día (`/hr/attendance`):**
   * Localiza la fila de `lastName` y abre el modal `Corregir asistencia` pulsando `Corregir`.
   * Calcula horarios de entrada y salida válidos en zona horaria Lima (`UTC-5`), garantizando que no superen la hora actual del día (`inTime` 90 minutos antes si `totalMins >= 90` o `00:01`; `outTime` 30 minutos antes cuando aplica).
   * Completa `#c-in`, `#c-out` (si aplica) y `#c-notes` (`Registro validado en E2E`) y guarda (`Guardar`).
   * Ejecuta `page.reload({ waitUntil: "domcontentloaded" })` (con una recarga de respaldo si la tabla sigue cargando desde BD remota) y verifica que la fila mantiene `inTime`.
4. **Consulta en Directorio y Ficha (`/hr/directory` → `/hr/employees/[id]`):**
   * En `/hr/directory`, busca por `dni` y confirma la presencia de `lastName`.
   * Regresa a `/hr/employees`, filtra por `dni`, hace clic en `Ver ficha`, espera redirección a `/hr/employees/\d+` y valida que muestra tanto `dni` como `lastName`.

---

## 5. Criterios de aceptación e idempotencia

* **Criterios:** Creación atómica de persona + contrato + horario semanal, sincronización con tabla de asistencia del día, validación de marcación persistida tras recarga y navegación intacta hacia ficha personal.
* **Idempotencia:** Utiliza `uniqueDni()` en el rango `80000000–89999999` (fuera de DNIs semilla), apellido único y omite la creación de usuario de acceso para impedir colisiones entre corridas sucesivas.

---

## 6. Ejecución individual

```powershell
npx playwright test test/functional/hr-employee-attendance.spec.ts
npx playwright test test/functional/hr-employee-attendance.spec.ts --headed
$env:PLAYWRIGHT_VIDEO="on"; npx playwright test test/functional/hr-employee-attendance.spec.ts
```

## Notas de estabilidad

* "Confirmar contratación" crea contrato, horario y turnos de 2 semanas; contra la BD remota puede tardar más de 20 s, por lo que se espera hasta 60 s el cierre del diálogo.
