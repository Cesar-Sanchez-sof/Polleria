import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  selectAdaptiveOption,
  uniqueTag,
} from "./helpers/e2e";

/**
 * E2E-TABLEROS-01:
 * Creación de sección BI, creación de tablero publicado con permisos por rol,
 * diseño interactivo en el constructor (widget de texto + gráfico con dataset y campos)
 * y verificación de persistencia tras recarga y aparición en el panel lateral de Tableros BI.
 */
test.describe("Escenario 9 (Tableros BI): Secciones, Tableros, Constructor de Widgets y Persistencia", () => {
  test("debe crear sección, crear tablero publicado con acceso ADMIN, diseñar widgets y verificar persistencia", async ({
    page,
  }) => {
    const sectionName = uniqueTag("Sección E2E");
    const dashboardName = uniqueTag("Tablero E2E");
    const bannerText = uniqueTag("Banner KPI E2E");

    // 1. Crear una sección en /dashboards/config/secciones
    await ensureAuthenticated(page, "/dashboards/config/secciones");
    await page.getByRole("button", { name: /Nueva Sección/i }).click();

    const sectionDialog = page.locator("div[role='dialog']").filter({
      hasText: /Nueva Sección/i,
    });
    await expect(sectionDialog).toBeVisible({ timeout: 10000 });
    await sectionDialog.locator("input").first().fill(sectionName);
    await sectionDialog.getByRole("button", { name: /Guardar Sección/i }).click();
    await expect(sectionDialog).not.toBeVisible({ timeout: 15000 });
    await page.getByPlaceholder(/Buscar sección por nombre/i).fill(sectionName);
    await expect(page.locator("table tbody")).toContainText(sectionName, {
      timeout: 15000,
    });

    // 2. Crear un tablero publicado en esa sección con acceso para ADMIN
    await ensureAuthenticated(page, "/dashboards/config/tableros");
    await page.getByRole("button", { name: /Nuevo Tablero/i }).click();

    const dashboardDialog = page.locator("div[role='dialog']").filter({
      hasText: /Nuevo Tablero/i,
    });
    await expect(dashboardDialog).toBeVisible({ timeout: 10000 });

    await dashboardDialog.getByPlaceholder(/KPIs de Ventas Diarias/i).fill(dashboardName);

    await selectAdaptiveOption(dashboardDialog, new RegExp(sectionName, "i"));

    // Asignar permisos al rol ADMIN (Ver y Editar)
    await dashboardDialog.getByRole("button", { name: /Asignar Roles/i }).click();
    const rolesDialog = page.getByRole("dialog", {
      name: /Grupos de acceso \(Roles\)/i,
    });
    await expect(rolesDialog).toBeVisible({ timeout: 10000 });
    await rolesDialog.getByPlaceholder(/Buscar rol/i).fill("ADMIN");
    const editCheckbox = rolesDialog.getByRole("checkbox", { name: "Editar" }).first();
    await expect(editCheckbox).toBeVisible({ timeout: 10000 });
    if (!(await editCheckbox.isChecked())) {
      await editCheckbox.check();
    }
    await rolesDialog.getByRole("button", { name: /Guardar Selección/i }).click();
    await expect(rolesDialog).not.toBeVisible({ timeout: 10000 });

    // Activar switch "Publicado"
    const publishToggle = dashboardDialog
      .locator(
        "xpath=.//p[contains(., 'quedará guardado como borrador')]/../following-sibling::button[1]",
      )
      .first();
    const toggleClass = (await publishToggle.getAttribute("class")) || "";
    if (!toggleClass.includes("bg-primary")) {
      await publishToggle.click();
    }

    await dashboardDialog.getByRole("button", { name: /Crear Tablero/i }).click();
    await expect(dashboardDialog).not.toBeVisible({ timeout: 15000 });

    await page.getByPlaceholder(/Buscar tablero por nombre/i).fill(dashboardName);
    const dashboardRow = page.locator("table tbody tr").filter({ hasText: dashboardName }).first();
    await expect(dashboardRow).toBeVisible({ timeout: 15000 });
    await expect(dashboardRow).toContainText(sectionName);

    // 3. Abrir vista del tablero y entrar al constructor (/dashboards/[id]/edit)
    await dashboardRow.getByRole("link", { name: /^Ver$/i }).click();
    await page.waitForURL(/\/dashboards\/[^/]+$/, {
      timeout: 45000,
      waitUntil: "domcontentloaded",
    });
    await expect(page.getByRole("heading", { name: dashboardName })).toBeVisible({
      timeout: 15000,
    });
    await expect(page.locator("body")).toContainText(/Publicado/i);

    await page
      .getByRole("link", { name: /Editar diseño|Configurar Widgets/i })
      .first()
      .click();
    await page.waitForURL(/\/dashboards\/[^/]+\/edit$/, {
      timeout: 45000,
      waitUntil: "domcontentloaded",
    });

    // 4. Insertar widget de texto en el lienzo y seleccionarlo
    const insertTextBtn = page.getByRole("button", { name: /Insertar Texto/i });
    await expect(insertTextBtn).toBeVisible({ timeout: 15000 });
    await insertTextBtn.click();

    const textWidgetCard = page.locator("#dashboard-canvas-grid [data-widget-id]").last();
    await expect(textWidgetCard).toBeVisible({ timeout: 10000 });
    await textWidgetCard.click();

    const textArea = page.getByPlaceholder(/Escribe tu texto o título aquí/i);
    await expect(textArea).toBeVisible({ timeout: 10000 });
    await textArea.fill(bannerText);
    await expect(page.locator("#dashboard-canvas-grid")).toContainText(bannerText);

    // 5. Añadir un visual de datos, asignar dataset + dimensión + medida
    await page.getByRole("button", { name: /^Añadir visual$/i }).click();

    const propsAside = page.locator("aside").filter({ hasText: /Panel de Propiedades/i });
    await expect(propsAside).toBeVisible({ timeout: 10000 });

    // Esperar a que cargue el catálogo de datasets
    await expect
      .poll(async () => propsAside.locator("select").first().locator("option").count(), {
        timeout: 15000,
      })
      .toBeGreaterThan(1);

    await selectAdaptiveOption(propsAside, /Ventas|Pedidos|Ingresos|Compras/i);

    const quickDimBtn = propsAside.locator("button[title='Asignar al pozo de dimensión']").first();
    await expect(quickDimBtn).toBeAttached({ timeout: 10000 });
    await quickDimBtn.click({ force: true });

    const quickMeasureBtn = propsAside.locator("button[title='Agregar a valores']").first();
    await expect(quickMeasureBtn).toBeAttached({ timeout: 10000 });
    await quickMeasureBtn.click({ force: true });

    // 6. Guardar diseño y comprobar persistencia tras recarga
    await page.getByRole("button", { name: /Guardar Diseño/i }).click();
    await page.waitForURL((url) => /\/dashboards\/[^/]+$/.test(url.pathname), {
      timeout: 45000,
      waitUntil: "domcontentloaded",
    });

    await expect(page.locator("body")).toContainText(bannerText, { timeout: 15000 });
    await page.reload({ waitUntil: "domcontentloaded" });
    await expect(page.locator("body")).toContainText(bannerText, { timeout: 15000 });
    await expect(page.locator("body")).not.toContainText(/Lienzo de widgets listo/i);

    // 7. Confirmar presencia de la sección y tablero en la barra lateral de Tableros BI
    await ensureAuthenticated(page, "/dashboards");
    const biAside = page.locator("aside").filter({ hasText: /Vistas y Tableros/i });
    await expect(biAside).toContainText(sectionName, { timeout: 15000 });
    await expect(biAside).toContainText(dashboardName, { timeout: 15000 });
    await assertNoServerError(page);
  });
});
