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
    { timeout: 90000, waitUntil: "domcontentloaded" },
  );
  await expect(page.locator("body")).not.toContainText(
    /credenciales inválidas|usuario o contraseña incorrectos/i,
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
    await clickPastToasts(filtersToggle);
  }
}

/** Selecciona una opción en un `AdaptiveSelect` (combobox buscable o select nativo). */
export async function selectAdaptiveOption(container: Locator, matcher: RegExp): Promise<void> {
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
    const found = Array.from(sel.options).find((o) => o.value && regex.test(o.text));
    return found?.value || sel.options[1]?.value || sel.options[0]?.value || "";
  }, matcher.source);
  expect(targetValue).not.toBe("");
  await nativeSelect.selectOption(targetValue);
}

/**
 * Los avisos (sonner) flotan arriba a la derecha y, mientras el puntero está sobre ellos, no se
 * cierran: pueden tapar un botón. Se aparta el puntero y, si aun así tapan, se dispara el clic
 * directamente sobre el elemento.
 */
export async function clickPastToasts(target: Locator): Promise<void> {
  await target.page().mouse.move(0, 0);
  try {
    await target.click({ timeout: 8000 });
  } catch {
    await target.dispatchEvent("click");
  }
}

/** "2026-12-10" → "10/12/2026": los campos de fecha de la app se escriben como DD/MM/AAAA. */
export function isoToDisplayDate(iso: string): string {
  const [year, month, day] = iso.split("-");
  return `${day}/${month}/${year}`;
}

/** Escribe una fecha ISO (AAAA-MM-DD) en un campo `DatePicker`, que la recibe como DD/MM/AAAA. */
export async function fillDateField(field: Locator, iso: string): Promise<void> {
  const display = isoToDisplayDate(iso);
  await field.fill(display);
  await expect(field).toHaveValue(display);
}

/** Selecciona un mes (AAAA-MM) en un `MonthPicker`: abre el selector, elige el año y pulsa el mes. */
export async function pickMonthField(page: Page, label: string, isoMonth: string): Promise<void> {
  const [year, month] = isoMonth.split("-").map(Number);
  const trigger = page.getByLabel(label);
  await expect(trigger).toBeVisible({ timeout: 15000 });
  await trigger.click();

  const yearSelect = page.locator("select[aria-label='Año']:visible");
  await expect(yearSelect).toBeVisible({ timeout: 10000 });
  await yearSelect.selectOption(String(year));
  // Los 12 botones de mes son los únicos con aria-pressed dentro del selector abierto.
  await yearSelect
    .locator("xpath=../..")
    .locator("button[aria-pressed]")
    .nth(month - 1)
    .click();
  await expect(trigger).toContainText(String(year));
}

/** Elige una opción de un `Typeahead` (combobox con búsqueda): escribe para filtrar y pulsa la opción. */
export async function pickTypeaheadOption(input: Locator, label: string): Promise<void> {
  const page = input.page();
  const exactLabel = new RegExp(`^${label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`, "i");
  // La lista se vuelve a dibujar al filtrar: se reintenta hasta lograr el clic.
  await expect(async () => {
    await input.click();
    await input.fill(label);
    await page.getByRole("option", { name: exactLabel }).first().click({ timeout: 5000 });
  }).toPass({ timeout: 30000 });
  await expect(input).toHaveValue(label);
}

/**
 * En «Pedidos Listos» el mozo marca como entregada la comanda de la mesa: el cobro exige que los
 * platos estén servidos. Requiere tener abierta la pestaña `/sales?tab=kitchen`.
 */
export async function markTableOrdersServed(page: Page, tableNumber: number): Promise<void> {
  // La vista abre en «Solo Listos»: se espera el botón (isVisible no espera) y se pasa a «Todos los
  // Activos» para que la tarjeta siga visible después de marcarla como entregada.
  const allActive = page.getByRole("button", { name: /Todos los Activos/i });
  await expect(allActive).toBeVisible({ timeout: 20000 });
  await allActive.click();

  const pendingCards = page
    .locator("[data-slot='card']")
    .filter({
      has: page.locator("span", { hasText: new RegExp(`^\\s*Mesa\\s+#?${tableNumber}\\s*$`) }),
    })
    .filter({ has: page.getByRole("button", { name: /Marcar como Entregado/i }) });
  await expect(pendingCards.first()).toBeVisible({ timeout: 20000 });

  // La mesa puede tener varias comandas abiertas (corridas previas sobre la misma base de CI).
  let remaining = await pendingCards.count();
  while (remaining > 0) {
    await clickPastToasts(
      pendingCards.first().getByRole("button", { name: /Marcar como Entregado/i }),
    );
    await expect(pendingCards).toHaveCount(remaining - 1, { timeout: 15000 });
    remaining = await pendingCards.count();
  }
  // Confirmación visible: la tarjeta pasa a «Entregado a Mesa» o aparece el aviso de entrega.
  await expect(
    page
      .getByText(/Entregado a Mesa/i)
      .or(page.getByText(/entregada con éxito/i))
      .first(),
  ).toBeVisible({ timeout: 10000 });
}
