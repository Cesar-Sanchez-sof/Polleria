import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  openFiltersIfCollapsed,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-RRHH-02:
 * Solicitud y aprobación de permiso personal en Vacaciones y Permisos,
 * cálculo/recálculo de la Planilla de Sueldos del mes en curso, inspección de boleta de pago,
 * aprobación con contabilización e impacto verificado en Contabilidad (Libro Diario).
 */
test.describe("Escenario 8 (Recursos Humanos): Permisos, Planilla, Boleta y Asiento Contable", () => {
  test("debe registrar y aprobar permiso, recalcular planilla actual, revisar boleta, aprobar y validar asiento", async ({
    page,
  }) => {
    const leaveReason = uniqueTag("Permiso E2E");
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
    const candidateDays = [21, 22, 23, 24, 25, 26, 27, 28, 19, 18, 17, 16, 15].map(
      (d) => `${currentMonth}-${String(d).padStart(2, "0")}`,
    );

    // 1. Ir a Vacaciones y permisos y registrar una solicitud pendiente
    await ensureAuthenticated(page, "/hr/leaves");
    await page.getByRole("button", { name: /Registrar solicitud/i }).click();

    const leaveDialog = page.locator("div[role='dialog']").filter({
      hasText: /Registrar vacaciones, licencia o permiso/i,
    });
    await expect(leaveDialog).toBeVisible({ timeout: 15000 });

    // Esperar a que EmployeePicker cargue empleados (> 1 opción en el select subyacente)
    await expect
      .poll(async () => leaveDialog.locator("select").first().locator("option").count(), {
        timeout: 15000,
      })
      .toBeGreaterThan(2);

    const employeeInput = leaveDialog.locator("input#employee");
    const employeeCombo = leaveDialog.locator("button#employee");
    if (await employeeInput.isVisible().catch(() => false)) {
      await employeeInput.click();
      await employeeInput.fill("Carmen");
      const employeeOption = page
        .getByRole("option", { name: /Carmen Torres|Rosa Quispe|Mariela Vega|Pedro Castillo/i })
        .first();
      await expect(employeeOption).toBeVisible({ timeout: 15000 });
      await employeeOption.click();
      await expect(employeeInput).toHaveValue(
        /Carmen Torres|Rosa Quispe|Mariela Vega|Pedro Castillo/i,
      );
    } else if (await employeeCombo.isVisible().catch(() => false)) {
      await employeeCombo.click();
      const employeeOption = page
        .getByRole("option", { name: /Carmen Torres|Rosa Quispe|Mariela Vega|Pedro Castillo/i })
        .first();
      await expect(employeeOption).toBeVisible({ timeout: 15000 });
      await employeeOption.click();
      await expect(employeeCombo).not.toContainText(
        /Selecciona un trabajador|Administrador del Sistema/i,
      );
    } else {
      const nativeEmp = leaveDialog.locator("select#employee");
      const targetVal = await nativeEmp.evaluate((sel) => {
        const select = sel as HTMLSelectElement;
        const opt = Array.from(select.options).find((o) =>
          /Carmen Torres|Rosa Quispe|Mariela Vega|Pedro Castillo/i.test(o.text),
        );
        return opt?.value || "";
      });
      expect(targetVal).not.toBe("");
      await nativeEmp.selectOption(targetVal);
    }

    const typeInput = leaveDialog.locator("input#l-type");
    const typeCombo = leaveDialog.locator("button#l-type");
    if (await typeInput.isVisible().catch(() => false)) {
      // El listado del combo se re-renderiza al filtrar: reintentar hasta lograr el click.
      await expect(async () => {
        await typeInput.click();
        await typeInput.fill("Permiso personal");
        await page
          .getByRole("option", { name: /Permiso personal/i })
          .first()
          .click({ timeout: 5000 });
      }).toPass({ timeout: 30000 });
    } else if (await typeCombo.isVisible().catch(() => false)) {
      await typeCombo.click();
      const permisoOption = page.getByRole("option", { name: /Permiso personal/i }).first();
      await expect(permisoOption).toBeVisible({ timeout: 10000 });
      await permisoOption.click();
    } else {
      await leaveDialog.locator("select#l-type").selectOption("PermisoPersonal");
    }

    await leaveDialog.locator("#l-reason").fill(leaveReason);

    const autoApproveCheck = leaveDialog.locator("input[type='checkbox']").first();
    if (await autoApproveCheck.isVisible().catch(() => false)) {
      if (await autoApproveCheck.isChecked()) {
        await autoApproveCheck.uncheck();
      }
    }

    // Probar fechas del mes hasta encontrar una libre sin cruce de permisos previos
    let registered = false;
    for (const leaveDate of candidateDays) {
      await leaveDialog.locator("#l-start").fill(leaveDate);
      await leaveDialog.locator("#l-end").fill(leaveDate);
      await leaveDialog.getByRole("button", { name: /^Registrar$/i }).click();

      const outcome = await Promise.race([
        leaveDialog.waitFor({ state: "hidden", timeout: 15000 }).then(() => "closed" as const),
        leaveDialog
          .locator("[role='alert']")
          .filter({ hasText: /\S+/ })
          .waitFor({ state: "visible", timeout: 15000 })
          .then(() => "alert" as const),
      ]).catch(() => "timeout" as const);

      if (outcome === "closed") {
        registered = true;
        break;
      }

      const alertText = await leaveDialog
        .locator("[role='alert']")
        .innerText()
        .catch(() => "");
      if (!/Se cruza con|fin del contrato/i.test(alertText)) {
        break;
      }
    }
    expect(registered).toBe(true);

    // 2. Confirmar que aparece en Por revisar y aprobarla
    const leaveRow = page.locator("table tbody tr").filter({ hasText: leaveReason }).first();
    await expect(leaveRow).toBeVisible({ timeout: 20000 });
    await leaveRow.getByRole("button", { name: /^Aprobar$/i }).click();

    const reviewDialog = page
      .locator("div[role='dialog']")
      .filter({ hasText: /Aprobar solicitud/i });
    await expect(reviewDialog).toBeVisible({ timeout: 10000 });
    await reviewDialog.locator("#r-note").fill("Aprobado en prueba E2E");
    await reviewDialog.getByRole("button", { name: /^Aprobar$/i }).click();
    await expect(reviewDialog).not.toBeVisible({ timeout: 30000 });

    // Cambiar filtro a Aprobadas y verificar que figura aprobada
    await openFiltersIfCollapsed(page);
    await page.getByRole("tab", { name: /Aprobadas/i }).click();
    await expect(page.locator("table tbody")).toContainText(leaveReason, { timeout: 15000 });

    // 3. Ir a Planilla de Sueldos y seleccionar el mes actual (ej. 2026-12)
    await ensureAuthenticated(page, "/hr/payroll");
    await openFiltersIfCollapsed(page);
    const monthInput = page.getByLabel("Mes de la planilla");
    await expect(monthInput).toBeVisible({ timeout: 15000 });
    await monthInput.fill(currentMonth);

    await expect(page.locator("table tbody tr").first()).toBeVisible({ timeout: 20000 });

    // Si está en borrador, recalcular para reflejar novedades
    const recalcBtn = page.getByRole("button", { name: /Recalcular|Calcular planilla/i });
    if (await recalcBtn.isVisible().catch(() => false)) {
      await recalcBtn.click();
      await expect(page.locator("table tbody tr").first()).toBeVisible({ timeout: 20000 });
    }

    // 4. Abrir la Boleta de Pago de un trabajador y verificar sus secciones
    const firstPayrollRow = page.locator("table tbody tr").first();
    await firstPayrollRow.getByRole("button", { name: /Ver boleta/i }).click();

    const payslipDialog = page.locator("div[role='dialog']").filter({ hasText: /Boleta de pago/i });
    await expect(payslipDialog).toBeVisible({ timeout: 15000 });
    await expect(payslipDialog).toContainText(/Jornada del mes/i);
    await expect(payslipDialog).toContainText(/Ingresos/i);
    await page.keyboard.press("Escape");
    await expect(payslipDialog).not.toBeVisible({ timeout: 10000 });

    // 5. Aprobar y contabilizar la planilla si aún estaba en Borrador
    const approvePayrollBtn = page.getByRole("button", { name: /Aprobar y contabilizar/i });
    // La planilla puede venir ya aprobada de una corrida previa (BD persistente) o cambiar de
    // estado al refrescarse: esperar a que aparezca el botón o el impacto contable y actuar según el caso.
    const postedImpact = page.getByText(/Impacto contable/i).first();
    await expect(approvePayrollBtn.or(postedImpact).first()).toBeVisible({ timeout: 30000 });
    await expect(async () => {
      if (await approvePayrollBtn.isVisible().catch(() => false)) {
        await approvePayrollBtn.click({ timeout: 5000 });
      }
      await expect(page.locator("body")).toContainText(/Impacto contable|Aprobada|Pagada/i, {
        timeout: 5000,
      });
    }).toPass({ timeout: 60000 });

    // 6. Verificar en Contabilidad -> Libro Diario el asiento contable de planilla
    await ensureAuthenticated(page, "/accounting/entries");
    await openFiltersIfCollapsed(page);
    const entriesSearch = page.getByPlaceholder(/Número, concepto, cuenta o responsable/i);
    await entriesSearch.fill("Planilla");
    await expect(page.locator("table tbody tr").first()).toBeVisible({ timeout: 20000 });
    await assertNoServerError(page);
  });
});
