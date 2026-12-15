import fs from "node:fs";
import path from "node:path";
import { test as setup } from "@playwright/test";
import { loginAsAdmin } from "./helpers/e2e";
import { cleanupE2ELeaves, restockDishesForE2E } from "./helpers/restock";

const authFile = path.resolve(process.cwd(), "test/functional/.auth/admin.json");

setup("autenticar sesión administrativa para pruebas E2E", async ({ page }) => {
  setup.setTimeout(180000);
  await restockDishesForE2E();
  await cleanupE2ELeaves();
  fs.mkdirSync(path.dirname(authFile), { recursive: true });
  await loginAsAdmin(page);
  await page.context().storageState({ path: authFile });
});
