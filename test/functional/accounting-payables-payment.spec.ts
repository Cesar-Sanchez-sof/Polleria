import { test, expect } from "@playwright/test";
import { assertNoServerError, ensureAuthenticated, openFiltersIfCollapsed } from "./helpers/e2e";

/**
 * E2E-CONTABILIDAD-01:
 * Cuentas por Pagar (Cta. 42): consulta de KPIs, filtrado de cartera,
 * apertura de detalle contable del comprobante, registro de amortización parcial,
 * verificación de reducción del saldo tras recarga y validación del asiento en Libro Diario.
 */
test.describe("Escenario 5 (Contabilidad): Amortización de Cuentas por Pagar y Libro Diario", () => {
  test("debe consultar detalle de factura por pagar, registrar abono parcial, actualizar saldo y generar asiento contable", async ({
    page,
  }) => {
    test.setTimeout(240000);
    const paymentAmount = 10;

    // 1. Entrar a Cuentas por Pagar y verificar KPIs de cartera
    await ensureAuthenticated(page, "/accounting/payables");
    await expect(page.getByText(/Deuda Pendiente \(Cta\. 42\)/i)).toBeVisible({ timeout: 60000 });
    await expect(page.getByText(/Total Amortizado/i)).toBeVisible({ timeout: 30000 });

    // 2. Abrir filtros y localizar una factura con saldo pendiente (preferentemente Parcial o Pendiente)
    await openFiltersIfCollapsed(page);
    const partialTab = page.getByRole("tab", { name: /Amortización Parcial/i });
    if (await partialTab.isVisible().catch(() => false)) {
      await partialTab.click();
    }

    const payableRow = page
      .locator("table tbody tr")
      .filter({ has: page.getByRole("button", { name: /^Pagar$/i }) })
      .first();

    if (!(await payableRow.isVisible().catch(() => false))) {
      await page.getByRole("tab", { name: /^Todos/i }).click();
    }

    await expect(payableRow).toBeVisible({ timeout: 45000 });
    const rowText = await payableRow.innerText();
    const voucherMatch = rowText.match(/[FB]\d{3}-\d+/i);
    expect(voucherMatch).not.toBeNull();
    const voucherLabel = voucherMatch![0];

    const balanceMatches = [...rowText.matchAll(/S\/\s*([\d,]+\.\d{2})/g)].map((m) =>
      Number(m[1].replace(/,/g, ""))
    );
    expect(balanceMatches.length).toBeGreaterThanOrEqual(3);
    const previousPending = balanceMatches[2];
    expect(previousPending).toBeGreaterThan(paymentAmount);

    // 3. Abrir el detalle contable del comprobante y desde allí iniciar la amortización
    await payableRow
      .getByRole("button", { name: /Ver detalle del comprobante y asientos/i })
      .click();
    const detailDialog = page.locator("div[role='dialog']").filter({
      hasText: /Detalle contable y estado de cuenta corriente comercial/i,
    });
    await expect(detailDialog).toBeVisible({ timeout: 15000 });
    await expect(detailDialog).toContainText(voucherLabel);

    await detailDialog.getByRole("button", { name: /Amortizar Saldo/i }).click();

    // 4. Registrar amortización parcial de S/ 10.00 en el modal de pago
    const payDialog = page.locator("div[role='dialog']").filter({
      hasText: /Amortizar \/ Cancelar Cuenta por Pagar/i,
    });
    await expect(payDialog).toBeVisible({ timeout: 15000 });

    const paymentTypeTrigger = payDialog.locator("#paymentType");
    await paymentTypeTrigger.click();
    const transferOption = page
      .getByRole("option", { name: /Transferencia|Efectivo/i })
      .first();
    await expect(transferOption).toBeVisible({ timeout: 10000 });
    await transferOption.click();

    const amountInput = payDialog.locator("#amount");
    await amountInput.fill(paymentAmount.toFixed(2));

    const confirmBtn = payDialog.getByRole("button", { name: /Confirmar Pago/i });
    await expect(confirmBtn).toBeEnabled({ timeout: 10000 });
    await confirmBtn.click();
    await expect(payDialog).not.toBeVisible({ timeout: 60000 });

    // 5. Recargar Cuentas por Pagar y verificar que el saldo pendiente disminuyó en S/ 10.00
    await page.reload();
    await assertNoServerError(page);
    await openFiltersIfCollapsed(page);

    const searchInput = page.getByPlaceholder(/Buscar por proveedor, RUC o N° comprobante/i);
    await searchInput.fill(voucherLabel);

    const updatedRow = page.locator("table tbody tr").filter({ hasText: voucherLabel }).first();
    await expect(updatedRow).toBeVisible({ timeout: 45000 });
    const expectedPending = (previousPending - paymentAmount).toFixed(2);
    await expect(updatedRow).toContainText(expectedPending, { timeout: 15000 });

    // 6. Ir a Libro Diario y verificar el asiento generado por la amortización
    await ensureAuthenticated(page, "/accounting/entries");
    await openFiltersIfCollapsed(page);

    const entriesSearch = page.getByPlaceholder(/Número, concepto, cuenta o responsable/i);
    await entriesSearch.fill(voucherLabel);

    const entryRow = page.locator("table tbody tr").filter({ hasText: voucherLabel }).first();
    await expect(entryRow).toBeVisible({ timeout: 45000 });
    await expect(page.locator("table tbody")).toContainText(/10\.00/);
  });
});
