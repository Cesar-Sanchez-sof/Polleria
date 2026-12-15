import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  selectAdaptiveOption,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-TABLEROS-02:
 * Ciclo de vida completo de un enlace compartido de Tableros BI:
 * asegurar tablero publicado, crear enlace compartido en /dashboards/config/enlaces,
 * copiar su URL /share/[uuid], acceder y validar renderizado, revocar el enlace
 * y confirmar el bloqueo en /share/[uuid] ("Enlace no disponible").
 */
test.describe("Escenario 10 (Tableros BI): Ciclo de Vida de Enlaces Compartidos (/share/[uuid])", () => {
  test("debe crear enlace compartido, validar acceso en /share/[uuid], revocarlo y verificar bloqueo", async ({
    page,
    context,
  }) => {
    const sectionName = uniqueTag("Sección Share E2E");
    const dashboardName = uniqueTag("Tablero Share E2E");
    const shareLabel = uniqueTag("Enlace Dirección E2E");

    // 1. Preparar una sección y tablero publicado propio para garantizar independencia
    await ensureAuthenticated(page, "/dashboards/config/secciones");
    await page.getByRole("button", { name: /Nueva Sección/i }).click();
    const secDialog = page.locator("div[role='dialog']").filter({ hasText: /Nueva Sección/i });
    await expect(secDialog).toBeVisible({ timeout: 10000 });
    await secDialog.locator("input").first().fill(sectionName);
    await secDialog.getByRole("button", { name: /Guardar Sección/i }).click();
    await expect(secDialog).not.toBeVisible({ timeout: 15000 });

    await ensureAuthenticated(page, "/dashboards/config/tableros");
    await page.getByRole("button", { name: /Nuevo Tablero/i }).click();
    const dashDialog = page.locator("div[role='dialog']").filter({ hasText: /Nuevo Tablero/i });
    await expect(dashDialog).toBeVisible({ timeout: 10000 });
    await dashDialog.getByPlaceholder(/KPIs de Ventas Diarias/i).fill(dashboardName);
    await selectAdaptiveOption(dashDialog, new RegExp(sectionName, "i"));

    const publishToggle = dashDialog
      .locator(
        "xpath=.//p[contains(., 'quedará guardado como borrador')]/../following-sibling::button[1]",
      )
      .first();
    const toggleClass = (await publishToggle.getAttribute("class")) || "";
    if (!toggleClass.includes("bg-primary")) {
      await publishToggle.click();
    }
    await dashDialog.getByRole("button", { name: /Crear Tablero/i }).click();
    await expect(dashDialog).not.toBeVisible({ timeout: 15000 });
    await page.getByPlaceholder(/Buscar tablero por nombre/i).fill(dashboardName);
    await expect(page.locator("table tbody")).toContainText(dashboardName, { timeout: 15000 });

    // 2. Ir a /dashboards/config/enlaces y crear un nuevo enlace compartido
    await ensureAuthenticated(page, "/dashboards/config/enlaces");
    await page.getByRole("button", { name: /Crear Enlace/i }).click();

    const shareDialog = page.locator("div[role='dialog']").filter({
      hasText: /Crear Enlace Compartido/i,
    });
    await expect(shareDialog).toBeVisible({ timeout: 10000 });
    await shareDialog.getByPlaceholder(/Compartido con Dirección/i).fill(shareLabel);
    await selectAdaptiveOption(shareDialog, new RegExp(dashboardName, "i"));

    await shareDialog.getByRole("button", { name: /Generar Enlace/i }).click();
    await expect(shareDialog).not.toBeVisible({ timeout: 15000 });

    await page.getByPlaceholder(/Buscar enlace por nombre/i).fill(shareLabel);
    const linkRow = page.locator("table tbody tr").filter({ hasText: shareLabel }).first();
    await expect(linkRow).toBeVisible({ timeout: 15000 });
    await expect(linkRow).toContainText(dashboardName);

    // 3. Copiar URL del enlace y abrir /share/[uuid]
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await linkRow.getByRole("button", { name: /Copiar URL al portapapeles/i }).click();

    const shareUrl = await page.evaluate(() => navigator.clipboard.readText());
    expect(shareUrl).toMatch(/\/share\/[0-9a-f-]+/i);

    await page.goto(shareUrl, { waitUntil: "domcontentloaded" });
    await assertNoServerError(page);
    await expect(page.locator("body")).not.toContainText(/Enlace no disponible/i);
    await expect(page.locator("body")).toContainText(dashboardName, { timeout: 15000 });

    // 4. Volver a /dashboards/config/enlaces y revocar (desactivar) el enlace
    await ensureAuthenticated(page, "/dashboards/config/enlaces");
    await page.getByPlaceholder(/Buscar enlace por nombre/i).fill(shareLabel);
    const rowAfterReturn = page.locator("table tbody tr").filter({ hasText: shareLabel }).first();
    await expect(rowAfterReturn).toBeVisible({ timeout: 15000 });

    const activeSwitch = rowAfterReturn.locator("button[title='Enlace activo']");
    await expect(activeSwitch).toBeVisible({ timeout: 10000 });
    await activeSwitch.click();
    await expect(rowAfterReturn.locator("button[title='Enlace desactivado']")).toBeVisible({
      timeout: 15000,
    });

    // 5. Reintentar acceso a /share/[uuid] y validar bloqueo "Enlace no disponible"
    await page.goto(shareUrl, { waitUntil: "domcontentloaded" });
    await expect(page.getByRole("heading", { name: /Enlace no disponible/i })).toBeVisible({
      timeout: 15000,
    });
    await expect(page.locator("body")).toContainText(/no existe, ha expirado o ha sido revocado/i);
  });
});
