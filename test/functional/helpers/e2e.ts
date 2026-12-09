import { expect, type Locator, type Page } from "@playwright/test";

export const ADMIN_CREDENTIALS = {
  username: process.env.E2E_USERNAME ?? "admin",
  password: process.env.E2E_PASSWORD ?? "Password123!",
};

/** Genera un identificador corto único por ejecución para evitar colisiones entre corridas. */
export function uniqueTag(prefix: string): string {
  const rand = Math.floor(100 + Math.random() * 900);
  return `${prefix}-${Date.now().toString().slice(-6)}${rand}`;
}

/** Genera un DNI de 8 dígitos en rango 80000000-89999999 fuera de los DNIs del seed. */
export function uniqueDni(): string {
  const suffix = String(Math.floor(1000000 + Math.random() * 8999999));
  return `8${suffix}`;
}

/** Verifica que la vista cargó sin errores de servidor ni credenciales inválidas. */
export async function assertNoServerError(page: Page): Promise<void> {
  await expect(page.locator("body")).not.toContainText(/Error interno del servidor/i);
}

/** Ejecuta el inicio de sesión por formulario UI con credenciales de administrador. */
export async function loginAsAdmin(page: Page): Promise<void> {
  await page.goto("/login", { waitUntil: "load", timeout: 60000 });
  await page.locator("input#usuario").fill(ADMIN_CREDENTIALS.username);
  await page.locator("input#password").fill(ADMIN_CREDENTIALS.password);
  await page.locator("button[type='submit']").click();

  await page.waitForURL(
    (url) => !url.pathname.includes("/login") && !url.pathname.includes("/security/login"),
    { timeout: 90000, waitUntil: "domcontentloaded" }
  );
  await expect(page.locator("body")).not.toContainText(
    /credenciales inválidas|usuario o contraseña incorrectos/i
  );
  await assertNoServerError(page);
}

/**
 * Navega a `targetPath` asumiendo `storageState` activo; si la sesión no existiera
 * (p. ej. ejecución aislada sin setup), inicia sesión automáticamente y reintenta.
 */
export async function ensureAuthenticated(page: Page, targetPath = "/"): Promise<void> {
  await page.goto(targetPath, { waitUntil: "domcontentloaded" });
  if (page.url().includes("/login") || page.url().includes("/security/login")) {
    await loginAsAdmin(page);
    await page.goto(targetPath, { waitUntil: "domcontentloaded" });
  }
  await assertNoServerError(page);
}

/** Expande el panel de filtros avanzados si está colapsado. */
export async function openFiltersIfCollapsed(page: Page): Promise<void> {
  const filtersToggle = page.getByRole("button", { name: /Activar filtros|Ocultar filtros/i });
  await expect(filtersToggle).toBeVisible({ timeout: 45000 });
  if ((await filtersToggle.getAttribute("aria-expanded")) !== "true") {
    await filtersToggle.click();
  }
}

/** Selecciona una opción en un `AdaptiveSelect` (combobox buscable o select nativo). */
export async function selectAdaptiveOption(
  container: Locator,
  matcher: RegExp
): Promise<void> {
  const combo = container.locator("button[role='combobox']").first();
  if (await combo.isVisible().catch(() => false)) {
    await combo.click();
    const opt = container.page().getByRole("option", { name: matcher }).first();
    await expect(opt).toBeVisible({ timeout: 10000 });
    await opt.click();
    return;
  }

  const nativeSelect = container.locator("select").first();
  const targetValue = await nativeSelect.evaluate((el, patternSrc) => {
    const sel = el as HTMLSelectElement;
    const regex = new RegExp(patternSrc, "i");
    const found = Array.from(sel.options).find(
      (o) => o.value && regex.test(o.text)
    );
    return found?.value || sel.options[1]?.value || sel.options[0]?.value || "";
  }, matcher.source);
  expect(targetValue).not.toBe("");
  await nativeSelect.selectOption(targetValue);
}
