import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  openFiltersIfCollapsed,
  pickTypeaheadOption,
  uniqueDni,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-RRHH-01:
 * Alta completa de personal con asistente de contratación (datos personales, contrato, horario),
 * verificación en Empleados y Contratos, registro/corrección de asistencia del día
 * y consulta en el Directorio y ficha individual del trabajador.
 */
test.describe("Escenario 7 (Recursos Humanos): Contratación, Contratos, Asistencia y Directorio", () => {
  test("debe contratar personal con horario, validar contrato vigente, registrar asistencia y consultar ficha", async ({
    page,
  }) => {
    const dni = uniqueDni();
    const firstName = "Carlos";
    const lastName = uniqueTag("Quispe").replace(/[^a-zA-Z0-9]/g, "");

    // 1. Ingresar a Empleados y abrir el asistente de contratación
    await ensureAuthenticated(page, "/hr/employees");
    await page.getByRole("button", { name: /Contratar personal/i }).click();

    const hireDialog = page
      .locator("div[role='dialog']")
      .filter({ hasText: /Contratar personal/i });
    await expect(hireDialog).toBeVisible({ timeout: 15000 });

    // Paso 1 del wizard: Datos personales
    await hireDialog.locator("#p-dni").fill(dni);
    // Nombres y apellidos son de solo lectura: se completan con «Consultar RENIEC». Se simula la
    // respuesta del proveedor externo (json.pe) para que la prueba sea determinista y sin cuota.
    await page.route("**/api/document-lookup**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          success: true,
          data: { names: firstName, paternalLastName: lastName, maternalLastName: "Prueba" },
        }),
      }),
    );
    await expect(hireDialog.locator("#p-first_name")).not.toBeEditable();
    await hireDialog.getByRole("button", { name: /Consultar RENIEC/i }).click();
    await expect(hireDialog.locator("#p-first_name")).toHaveValue(firstName, { timeout: 15000 });
    await expect(hireDialog.locator("#p-paternal_last_name")).toHaveValue(lastName);
    await expect(hireDialog.locator("#p-paternal_last_name")).not.toBeEditable();
    await hireDialog.locator("#p-phone").fill("987654321");
    await hireDialog.locator("#p-email").fill(`${dni}@e2e.pe`);
    await hireDialog.getByRole("button", { name: /Continuar/i }).click();

    // Paso 2 del wizard: Contrato
    await expect(hireDialog.locator("#position")).toBeVisible({ timeout: 10000 });
    await pickTypeaheadOption(hireDialog.locator("#position"), "Mozo(a)");
    await pickTypeaheadOption(hireDialog.locator("#area"), "Salón");
    await hireDialog.locator("#base_salary").fill("1130");
    await hireDialog.getByRole("button", { name: /Continuar/i }).click();

    // Paso 3 del wizard: Horario (marcar primer turno el lunes y copiar de lunes a sábado)
    const firstShiftCheck = hireDialog.locator("table tbody input[type='checkbox']").first();
    await expect(firstShiftCheck).toBeVisible({ timeout: 15000 });
    await firstShiftCheck.check();
    await hireDialog.getByRole("button", { name: /Copiar lunes a lun–sáb/i }).click();
    await expect(hireDialog.getByText(/Jornada de/i)).toBeVisible({ timeout: 10000 });
    await hireDialog.getByRole("button", { name: /Continuar/i }).click();

    // Paso 4 del wizard: Acceso al sistema (opcional; desmarcar si aparece para evitar colisión de usuario)
    const accessCheckbox = hireDialog.locator("input[type='checkbox']").first();
    if (await accessCheckbox.isVisible().catch(() => false)) {
      if (await accessCheckbox.isChecked()) {
        await accessCheckbox.uncheck();
      }
      await hireDialog.getByRole("button", { name: /Continuar/i }).click();
    }

    // Paso 5 del wizard: Confirmar contratación
    const confirmHireBtn = hireDialog.getByRole("button", { name: /Confirmar contratación/i });
    await expect(confirmHireBtn).toBeVisible({ timeout: 10000 });
    await confirmHireBtn.click();
    await expect(hireDialog).not.toBeVisible({ timeout: 60000 });

    // 2. Verificar que el nuevo trabajador aparece en Empleados usando los filtros
    await openFiltersIfCollapsed(page);
    await page.getByPlaceholder(/Buscar por nombre, DNI o cargo/i).fill(dni);
    const empRow = page.locator("table tbody tr").filter({ hasText: dni }).first();
    await expect(empRow).toBeVisible({ timeout: 20000 });
    await expect(empRow).toContainText(lastName);

    // 3. Verificar contrato vigente en /hr/contracts
    await ensureAuthenticated(page, "/hr/contracts");
    await openFiltersIfCollapsed(page);
    await page
      .getByPlaceholder(/Buscar/i)
      .first()
      .fill(dni);
    const contractRow = page.locator("table tbody tr").filter({ hasText: lastName }).first();
    await expect(contractRow).toBeVisible({ timeout: 20000 });
    await expect(contractRow).toContainText(/Mozo/i);

    // 4. Registrar/corregir asistencia del día para el empleado recién contratado en /hr/attendance
    await ensureAuthenticated(page, "/hr/attendance");
    const attendanceRow = page.locator("table tbody tr").filter({ hasText: lastName }).first();
    await expect(attendanceRow).toBeVisible({ timeout: 20000 });

    await attendanceRow.getByRole("button", { name: /Corregir/i }).click();
    const corrDialog = page
      .locator("div[role='dialog']")
      .filter({ hasText: /Corregir asistencia/i });
    await expect(corrDialog).toBeVisible({ timeout: 10000 });

    const limaNow = new Date(Date.now() - 5 * 3600_000);
    const totalMins = limaNow.getUTCHours() * 60 + limaNow.getUTCMinutes();
    const fmtHm = (m: number) =>
      `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
    const inTime = totalMins >= 90 ? fmtHm(totalMins - 90) : "00:01";
    const outTime = totalMins >= 90 ? fmtHm(totalMins - 30) : "";

    await corrDialog.locator("#c-in").fill(inTime);
    if (outTime) {
      await corrDialog.locator("#c-out").fill(outTime);
    }
    await corrDialog.locator("#c-notes").fill("Registro validado en E2E");
    await corrDialog.getByRole("button", { name: /^Guardar$/i }).click();
    await expect(corrDialog).not.toBeVisible({ timeout: 15000 });

    await page.reload({ waitUntil: "domcontentloaded" });
    await assertNoServerError(page);
    const reloadedAttRow = page.locator("table tbody tr").filter({ hasText: lastName }).first();
    const loadedFirstTry = await reloadedAttRow
      .waitFor({ state: "visible", timeout: 25000 })
      .then(() => true)
      .catch(() => false);
    if (!loadedFirstTry) {
      await page.reload({ waitUntil: "domcontentloaded" });
    }
    await expect(reloadedAttRow).toBeVisible({ timeout: 25000 });
    await expect(reloadedAttRow).toContainText(inTime);

    // 5. Consultar al trabajador en Directorio de Personal (/hr/directory) y abrir su ficha
    await ensureAuthenticated(page, "/hr/directory");
    await page
      .getByPlaceholder(/Buscar/i)
      .first()
      .fill(dni);
    await expect(page.locator("body")).toContainText(lastName, { timeout: 15000 });

    await ensureAuthenticated(page, "/hr/employees");
    await openFiltersIfCollapsed(page);
    await page.getByPlaceholder(/Buscar por nombre, DNI o cargo/i).fill(dni);
    const empRowForFicha = page.locator("table tbody tr").filter({ hasText: dni }).first();
    await expect(empRowForFicha).toBeVisible({ timeout: 15000 });
    await empRowForFicha.getByRole("link", { name: /Ver ficha/i }).click();

    await page.waitForURL(/\/hr\/employees\/\d+/, {
      timeout: 45000,
      waitUntil: "domcontentloaded",
    });
    await assertNoServerError(page);
    await expect(page.locator("body")).toContainText(dni, { timeout: 15000 });
    await expect(page.locator("body")).toContainText(lastName);
  });
});
