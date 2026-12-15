import { expect, test } from "@playwright/test";
import {
  assertNoServerError,
  ensureAuthenticated,
  markTableOrdersServed,
  openFiltersIfCollapsed,
} from "./helpers/e2e";

/**
 * E2E-VENTAS-02:
 * Flujo completo de atención en salón con unión de mesas, pedido mixto (plato + bebida),
 * avance en tablero de cocina (KDS), despacho de bebidas, cobro con Factura + Yape QR,
 * verificación de historial de facturas y liberación final de mesas.
 */
test.describe("Escenario 2 (Ventas): Salón con Unión de Mesas, KDS, Bebidas y Factura Yape", () => {
  test("debe unir mesas, enviar plato y bebida, avanzar KDS, entregar bebida, cobrar Factura con Yape y liberar mesas", async ({
    page,
  }) => {
    test.setTimeout(180000);
    // 1. Entrar al salón de ventas con sesión autenticada
    await ensureAuthenticated(page, "/sales?tab=tables");

    const tablesMain = page.locator('[data-testid="sales-tables-main"]');
    await expect(tablesMain).toBeVisible({ timeout: 20000 });
    await expect(tablesMain).toHaveAttribute("data-cash-checked", "true", { timeout: 20000 });

    // Aperturar caja si estuviera cerrada
    if ((await tablesMain.getAttribute("data-cash-opened")) !== "true") {
      const abrirCajaBanner = page.getByRole("button", { name: /Abrir Caja Ahora/i });
      if (await abrirCajaBanner.isVisible()) {
        await abrirCajaBanner.click();
      }
      const confirmAperturaBtn = page.getByRole("button", { name: /Confirmar Apertura/i });
      await expect(confirmAperturaBtn).toBeVisible({ timeout: 10000 });
      await confirmAperturaBtn.click();
      await page.goto("/sales?tab=tables");
      await expect(tablesMain).toHaveAttribute("data-cash-opened", "true", { timeout: 20000 });
    }

    // 2. Localizar una mesa libre (si todas estuvieran ocupadas por corridas previas, liberar una)
    const freeTableCard = page
      .locator('[data-testid^="mesa-"]')
      .filter({ has: page.getByRole("button", { name: /Tomar Pedido/i }) })
      .first();
    if (!(await freeTableCard.isVisible().catch(() => false))) {
      const cancelOrderBtn = page.getByRole("button", { name: /Cancelar Comanda/i }).first();
      if (await cancelOrderBtn.isVisible().catch(() => false)) {
        await cancelOrderBtn.click();
        const cancelDialog = page
          .locator("div[role='dialog']")
          .filter({ hasText: /Cancelar Comanda/i });
        await expect(cancelDialog).toBeVisible({ timeout: 10000 });
        await cancelDialog.getByRole("button", { name: /\+\s*Pedido duplicado/i }).click();
        await cancelDialog.getByRole("button", { name: /Confirmar Cancelación/i }).click();
        await expect(cancelDialog).not.toBeVisible({ timeout: 15000 });
      }
    }
    await expect(freeTableCard).toBeVisible({ timeout: 20000 });

    const mainTestId = await freeTableCard.getAttribute("data-testid");
    const mainTableNumber = Number(mainTestId?.replace("mesa-", ""));
    expect(mainTableNumber).toBeGreaterThan(0);

    await freeTableCard.getByRole("button", { name: /Tomar Pedido/i }).click();

    const orderDialog = page.locator("div[role='dialog']").filter({ hasText: /Comanda/i });
    await expect(orderDialog).toBeVisible({ timeout: 15000 });

    // 3. Agregar un plato de cocina ("1/4 Pollo a la Brasa") y una bebida ("Inca Kola 1.5L")
    // Solo tarjetas habilitadas: una sin stock sale «Agotado» (deshabilitada) y no se puede agregar
    const dishCard = orderDialog
      .locator('[data-testid^="producto-"]:not([disabled])')
      .filter({ hasText: /1\/4 Pollo a la Brasa|Pollo a la Brasa/i })
      .first();
    await expect(dishCard).toBeVisible({ timeout: 15000 });
    await dishCard.click();

    const drinkCard = orderDialog
      .locator('[data-testid^="producto-"]:not([disabled])')
      .filter({ hasText: /Inca Kola|Coca Cola|Agua Mineral/i })
      .first();
    await expect(drinkCard).toBeVisible({ timeout: 15000 });
    const drinkName = (await drinkCard.innerText()).split("\n")[0].trim();
    await drinkCard.click();

    // Seleccionar temperatura en el diálogo de bebida ("HELADA")
    const drinkTempDialog = page
      .locator("div[role='dialog']")
      .filter({ hasText: /¿Cómo desea la bebida\?/i });
    await expect(drinkTempDialog).toBeVisible({ timeout: 10000 });
    await drinkTempDialog.getByRole("button", { name: /HELADA/i }).click();
    await expect(drinkTempDialog).not.toBeVisible({ timeout: 10000 });

    // Unir una mesa adicional libre si existe disponible en el diálogo
    let annexedTableNumber: number | null = null;
    const mergeBtn = orderDialog.getByRole("button", { name: /^\+\s*Mesa\s+\d+/i }).first();
    if (await mergeBtn.isVisible().catch(() => false)) {
      const mergeLabel = await mergeBtn.innerText();
      const match = mergeLabel.match(/Mesa\s+(\d+)/i);
      if (match) annexedTableNumber = Number(match[1]);
      await mergeBtn.click();
    }

    // Enviar comanda a cocina
    const sendBtn = orderDialog.locator('[data-testid="enviar-cocina-btn"]');
    await expect(sendBtn).toBeEnabled({ timeout: 10000 });
    await sendBtn.click();
    await expect(orderDialog).not.toBeVisible({ timeout: 25000 });

    // Confirmar en Salón que la mesa principal (y anexa si aplicó) pasaron a ocupadas
    const mainCardAfter = page.locator(`[data-testid="mesa-${mainTableNumber}"]`);
    await expect(mainCardAfter).toContainText(/Ocupada|\+\s*Adicionar|Cobrar/i, { timeout: 15000 });
    if (annexedTableNumber !== null) {
      const annexedCardAfter = page.locator(`[data-testid="mesa-${annexedTableNumber}"]`);
      await expect(annexedCardAfter).toContainText(/Ocupada|Anexa|Mesa\s+/i, { timeout: 15000 });
    }

    // 4. Ir a Flujo de Cocina (KDS) y avanzar el pedido: Recibido -> Preparando -> Listo para servir
    await ensureAuthenticated(page, "/sales/kitchen/kds");
    await expect(page.getByRole("heading", { name: /Lista de pedidos/i })).toBeVisible({
      timeout: 30000,
    });

    const kdsRow = page
      .locator("table tbody tr")
      .filter({
        has: page.locator("td", {
          hasText: new RegExp(`^\\s*Mesa\\s+${mainTableNumber}\\s*$`, "i"),
        }),
      })
      .first();
    await expect(kdsRow).toBeVisible({ timeout: 30000 });

    const prepareBtn = kdsRow.getByRole("button", { name: /Avanzar\s*→\s*Preparando/i });
    await expect(prepareBtn).toBeVisible({ timeout: 15000 });
    await prepareBtn.click();
    await expect(kdsRow).toContainText(/preparando/i, { timeout: 15000 });

    const readyBtn = kdsRow.getByRole("button", { name: /Avanzar\s*→\s*Listo para servir/i });
    await expect(readyBtn).toBeVisible({ timeout: 15000 });
    await readyBtn.click();
    await expect(kdsRow).toContainText(/listo para servir|Esperando al mozo/i, { timeout: 15000 });

    // 5. Ir a Despacho de Bebidas y entregar la bebida pendiente de la mesa
    await ensureAuthenticated(page, "/sales?tab=drinks");
    const drinkCardGroup = page
      .locator("div")
      .filter({
        has: page.locator("span", {
          hasText: new RegExp(`^\\s*Mesa\\s+${mainTableNumber}\\s*$`, "i"),
        }),
      })
      .filter({ hasText: new RegExp(drinkName.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "i") })
      .filter({ has: page.getByRole("button", { name: /Entregar Todo|Entregar/i }) })
      .last();
    await expect(drinkCardGroup).toBeVisible({ timeout: 20000 });

    const deliverAllBtn = drinkCardGroup.getByRole("button", { name: /^Entregar Todo$/i });
    if (await deliverAllBtn.isVisible().catch(() => false)) {
      await deliverAllBtn.click();
    } else {
      await drinkCardGroup
        .getByRole("button", { name: /^Entregar$/i })
        .first()
        .click();
    }
    await expect(page.locator("body")).toContainText(/entregad|Todo Entregado/i, {
      timeout: 15000,
    });

    // 5b. El mozo marca la comanda como entregada en «Pedidos Listos»: el cobro exige platos servidos.
    await ensureAuthenticated(page, "/sales?tab=kitchen");
    await markTableOrdersServed(page, mainTableNumber);

    // 6. Ir a Ventanilla, seleccionar la mesa, elegir Factura + RUC + Yape QR y emitir
    await ensureAuthenticated(page, "/sales?tab=cashier");
    await expect(page.getByText("TURNO ABIERTO")).toBeVisible({ timeout: 20000 });

    const pendingAccount = page
      .locator(`[data-testid="cuenta-pendiente-mesa-${mainTableNumber}"]`)
      .or(
        page
          .locator("div.cursor-pointer")
          .filter({ hasText: new RegExp(`Mesa\\s+${mainTableNumber}\\b`) }),
      )
      .first();
    await expect(pendingAccount).toBeVisible({ timeout: 20000 });
    await pendingAccount.click();

    await page.getByRole("button", { name: /^Factura$/i }).click();
    const rucInput = page.getByPlaceholder(/Ej:\s*20601234567/i);
    await expect(rucInput).toHaveValue("20601234567", { timeout: 10000 });

    await page.getByRole("button", { name: /Yape QR/i }).click();
    await expect(page.getByText(/YAPE COBRO DIRECTO/i)).toBeVisible({ timeout: 10000 });

    const emitButton = page.locator('[data-testid="cobrar-emitir-btn"]');
    await expect(emitButton).toBeEnabled({ timeout: 10000 });
    await emitButton.click();

    // 7. Validar diálogo del comprobante emitido (F001-...) y cerrar modal
    const voucherDialog = page.locator("div[role='dialog']").filter({ hasText: /Factura/i });
    await expect(voucherDialog).toBeVisible({ timeout: 30000 });
    const voucherText = await voucherDialog.innerText();
    const voucherMatch = voucherText.match(/F\d{3}-\d+/i);
    expect(voucherMatch).not.toBeNull();
    const emittedVoucherCode = voucherMatch![0];

    await page.keyboard.press("Escape");
    await expect(voucherDialog).not.toBeVisible({ timeout: 10000 });

    // 8. Verificar la factura en Facturas de Venta y la liberación de mesas en Salón
    await ensureAuthenticated(page, "/sales?tab=invoices");
    await openFiltersIfCollapsed(page);
    const invoiceSearch = page.getByPlaceholder(/Buscar comprobante, cliente/i);
    await invoiceSearch.fill(emittedVoucherCode);
    await expect(page.locator("table tbody")).toContainText(emittedVoucherCode, { timeout: 15000 });

    await ensureAuthenticated(page, "/sales?tab=tables");
    await assertNoServerError(page);
    await expect(
      page
        .locator(`[data-testid="mesa-${mainTableNumber}"]`)
        .getByRole("button", { name: /Tomar Pedido/i }),
    ).toBeVisible({ timeout: 15000 });
    if (annexedTableNumber !== null) {
      await expect(
        page
          .locator(`[data-testid="mesa-${annexedTableNumber}"]`)
          .getByRole("button", { name: /Tomar Pedido/i }),
      ).toBeVisible({ timeout: 15000 });
    }
  });
});
