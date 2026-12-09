import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  openFiltersIfCollapsed,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-COMPRAS-02:
 * Flujo completo de compra menor sin comprobante (compra informal):
 * registro en /purchases/list?tab=informal, verificación de persistencia en tabla tras recarga,
 * validación de stock en Inventario, trazabilidad en Kardex y carga del Dashboard de Compras.
 */
test.describe("Escenario 4 (Compras e Inventario): Compra Informal sin Comprobante y Kardex", () => {
  test("debe registrar compra menor sin comprobante, persistir tras recarga y reflejarse en Inventario, Kardex y Dashboard", async ({
    page,
  }) => {
    const uniqueReason = uniqueTag("Compra menor E2E");
    const vendorName = uniqueTag("Mercado E2E");

    // 1. Ingresar a Compras -> Sin Comprobante (Compra Informal)
    await ensureAuthenticated(page, "/purchases/list?tab=informal");
    await expect(page.getByText(/Registrar Compra Menor Directa/i)).toBeVisible({ timeout: 20000 });

    // 2. Seleccionar insumo "Papa amarilla", cantidad 5, monto total S/ 18.50
    const productTrigger = page.locator("#product");
    await expect(productTrigger).toBeVisible({ timeout: 10000 });
    await productTrigger.click();

    const papaOption = page.getByRole("option", { name: /Papa amarilla/i }).first();
    await expect(papaOption).toBeVisible({ timeout: 10000 });
    await papaOption.click();

    await page.locator("#quantity").fill("5");
    await page.locator("#amountPaid").fill("18.50");
    await expect(page.getByText(/S\/\s*3\.70\s*\/\s*KG/i)).toBeVisible({ timeout: 5000 });

    await page.locator("#informalPlaceOrVendor").fill(vendorName);
    await page.locator("#reason").fill(uniqueReason);

    const saveBtn = page.getByRole("button", { name: /Guardar Compra Menor/i });
    await expect(saveBtn).toBeEnabled({ timeout: 10000 });
    await saveBtn.click();

    // 3. Verificar aparición en tabla inferior y persistencia tras recargar
    const createdRow = page.locator("table tbody tr").filter({ hasText: vendorName }).first();
    await expect(createdRow).toBeVisible({ timeout: 20000 });
    await expect(createdRow).toContainText(/Papa amarilla/i);
    await expect(createdRow).toContainText(/18\.50/);

    await page.reload();
    await assertNoServerError(page);
    const reloadedRow = page.locator("table tbody tr").filter({ hasText: vendorName }).first();
    await expect(reloadedRow).toBeVisible({ timeout: 20000 });
    await expect(reloadedRow).toContainText(/18\.50/);

    // 4. Verificar el insumo en Inventario (/purchases/inventory)
    await ensureAuthenticated(page, "/purchases/inventory");
    await openFiltersIfCollapsed(page);

    const invSearch = page.getByPlaceholder(
      /Buscar código, producto|Buscar por código, insumo|Buscar insumo|Buscar producto/i,
    );
    await expect(invSearch).toBeVisible({ timeout: 15000 });
    await invSearch.fill("Papa amarilla");

    const invRow = page
      .locator("table tbody tr")
      .filter({ hasText: /Papa amarilla/i })
      .first();
    await expect(invRow).toBeVisible({ timeout: 20000 });
    await expect(invRow).toContainText(/\b[1-9]\d*(\.\d+)?/);

    // 5. Verificar trazabilidad en Kardex (/purchases/kardex)
    await ensureAuthenticated(page, "/purchases/kardex");
    await openFiltersIfCollapsed(page);

    const kardexSearch = page.getByPlaceholder(/Ej:\s*Pollo, Papa/i);
    await expect(kardexSearch).toBeVisible({ timeout: 15000 });
    await kardexSearch.fill("Papa amarilla");

    const kardexRow = page
      .locator("table tbody tr")
      .filter({ hasText: /Papa amarilla/i })
      .filter({ hasText: /Compra Menor/i })
      .first();
    await expect(kardexRow).toBeVisible({ timeout: 20000 });
    await expect(kardexRow).toContainText(/3\.70|5/);

    // 6. Verificar carga del Dashboard de Compras y Libro Diario sin errores
    await ensureAuthenticated(page, "/purchases/dashboard");
    await expect(page.locator("body")).not.toContainText(/Error interno del servidor/i);

    await ensureAuthenticated(page, "/accounting/entries");
    await expect(page.locator("table tbody tr").first()).toBeVisible({ timeout: 20000 });
  });
});
