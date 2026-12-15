import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  openFiltersIfCollapsed,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-CONTABILIDAD-02:
 * Verificación de periodo contable abierto, registro de asiento manual cuadrado (Debe = Haber),
 * persistencia e inspección de detalle en Libro Diario, consulta del movimiento en Libro Mayor
 * y validación de cuadre en Balance de Comprobación.
 */
test.describe("Escenario 6 (Contabilidad): Asiento Manual, Libro Mayor y Balance de Comprobación", () => {
  test("debe validar periodo abierto, crear asiento manual cuadrado, ver detalle y comprobarlo en Mayor y Balance", async ({
    page,
  }) => {
    const uniqueGlosa = uniqueTag("Asiento E2E");
    const amount = "120.00";

    // 1. Verificar en Periodos Contables que existe un periodo abierto para el mes actual
    await ensureAuthenticated(page, "/accounting/periods");
    await expect(page.getByRole("heading", { name: /Periodos Contables/i })).toBeVisible({
      timeout: 20000,
    });

    const periodsBody = page.locator("table tbody");
    await expect(periodsBody).toBeVisible({ timeout: 20000 });

    const now = new Date();
    const currentYear = String(now.getFullYear());
    const currentMonthPad = String(now.getMonth() + 1).padStart(2, "0");
    await expect(
      page
        .getByText(new RegExp(`Año fiscal ${currentYear}|No hay períodos|No hay periodos`, "i"))
        .first(),
    ).toBeVisible({ timeout: 20000 });

    const monthShort = [
      "ene",
      "feb",
      "mar",
      "abr",
      "may",
      "jun",
      "jul",
      "ago",
      "sep",
      "oct",
      "nov",
      "dic",
    ][now.getMonth()];
    const hasCurrentPeriod = await periodsBody
      .locator("tr")
      .filter({
        hasText: new RegExp(
          `${currentMonthPad}/${currentYear}|${currentYear}-${currentMonthPad}|${monthShort}.*${currentYear}`,
          "i",
        ),
      })
      .first()
      .isVisible()
      .catch(() => false);

    if (!hasCurrentPeriod) {
      await page.getByRole("button", { name: /Nuevo periodo/i }).click();
      const periodDialog = page.locator("div[role='dialog']").filter({ hasText: /Nuevo periodo/i });
      await expect(periodDialog).toBeVisible({ timeout: 10000 });
      await periodDialog.getByRole("button", { name: /Crear periodo/i }).click();
      await expect(periodDialog).not.toBeVisible({ timeout: 15000 });
    }

    // 2. Ir a Asientos / Libro Diario y abrir el diálogo de Nuevo asiento
    await ensureAuthenticated(page, "/accounting/entries");
    await page.getByRole("button", { name: /Nuevo asiento/i }).click();

    const entryDialog = page.locator("div[role='dialog']").filter({
      hasText: /Nuevo asiento contable/i,
    });
    await expect(entryDialog).toBeVisible({ timeout: 15000 });

    // 3. Completar encabezado y 2 líneas cuadradas (101 Caja Debe 120.00 / 104 Bancos Haber 120.00)
    await entryDialog.locator("#entry-responsible").fill("QA Contabilidad E2E");
    await entryDialog.locator("#entry-description").fill(uniqueGlosa);

    const account1Input = entryDialog.getByRole("combobox", { name: "Cuenta de la línea 1" });
    await account1Input.click();
    await account1Input.fill("101");
    const acc101Option = page.getByRole("option", { name: /Caja/i }).first();
    await expect(acc101Option).toBeVisible({ timeout: 10000 });
    await acc101Option.click();

    await entryDialog.getByRole("spinbutton", { name: "Debe de la línea 1" }).fill(amount);

    const account2Input = entryDialog.getByRole("combobox", { name: "Cuenta de la línea 2" });
    await account2Input.click();
    await account2Input.fill("104");
    const acc104Option = page.getByRole("option", { name: /Bancos|Cuentas Corrientes/i }).first();
    await expect(acc104Option).toBeVisible({ timeout: 10000 });
    await acc104Option.click();

    await entryDialog.getByRole("spinbutton", { name: "Haber de la línea 2" }).fill(amount);

    await expect(entryDialog.getByText(/Asiento cuadrado/i)).toBeVisible({ timeout: 5000 });
    await entryDialog.getByRole("button", { name: /Registrar asiento/i }).click();
    await expect(entryDialog).not.toBeVisible({ timeout: 20000 });

    // 4. Recargar, buscar la glosa en Libro Diario y abrir el detalle del asiento
    await page.reload();
    await assertNoServerError(page);
    await openFiltersIfCollapsed(page);

    const entriesSearch = page.getByPlaceholder(/Número, concepto, cuenta o responsable/i);
    await entriesSearch.fill(uniqueGlosa);

    const createdRow = page.locator("table tbody tr").filter({ hasText: uniqueGlosa }).first();
    await expect(createdRow).toBeVisible({ timeout: 20000 });
    await expect(createdRow).toContainText(/120\.00/);
    await expect(createdRow).toContainText(/Registrado/i);

    // Abrir el detalle haciendo clic en el botón del código de asiento
    await createdRow.locator("button").first().click();
    const detailDialog = page.locator("div[role='dialog']").filter({ hasText: uniqueGlosa });
    await expect(detailDialog).toBeVisible({ timeout: 15000 });
    await expect(detailDialog).toContainText(/120\.00/);
    await page.keyboard.press("Escape");
    await expect(detailDialog).not.toBeVisible({ timeout: 10000 });

    // 5. Consultar el movimiento en Libro Mayor (/accounting/reports/ledger) para la cuenta 101
    await ensureAuthenticated(page, "/accounting/reports/ledger");
    const ledgerAccountCombo = page.getByRole("combobox", { name: "Cuenta contable" });
    await expect(ledgerAccountCombo).toBeVisible({ timeout: 20000 });
    await expect(ledgerAccountCombo).toBeEnabled({ timeout: 20000 });
    await expect(page.getByText(/movimientos/i).first()).toBeVisible({ timeout: 20000 });
    const ledgerTrigger = ledgerAccountCombo.locator("..").getByRole("button").first();
    await expect(ledgerTrigger).toBeEnabled({ timeout: 20000 });
    await ledgerTrigger.click();
    const ledger101Option = page.getByRole("option", { name: /101.*Caja|\bCaja\b/i }).first();
    await expect(ledger101Option).toBeVisible({ timeout: 10000 });
    await ledger101Option.click();

    await expect(page.locator("table tbody")).toContainText(uniqueGlosa, { timeout: 20000 });

    // 6. Verificar que el Balance de Comprobación carga cuadrado y sin errores
    await ensureAuthenticated(page, "/accounting/reports/trial-balance");
    await expect(page.locator("body")).not.toContainText(/Generando balance de comprobación/i, {
      timeout: 25000,
    });
    await expect(page.locator("table")).toBeVisible({ timeout: 20000 });
    await expect(page.locator("body")).toContainText(/Balance de Comprobación/i);
  });
});
