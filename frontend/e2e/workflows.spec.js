import { test, expect } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.fill('input[placeholder="Email"]', "admin@gmail.com");
  await page.fill('input[placeholder="Password"]', "admin123");
  await page.click("button:has-text('Login')");
  await expect(page).toHaveURL(/\/dashboard/);
});

test("role-based navigation visible", async ({ page }) => {
  await expect(page.locator("text=Live Monitoring")).toBeVisible();
  await expect(page.locator("text=Packet Analysis")).toBeVisible();
  await expect(page.locator("text=User Management")).toBeVisible();
});

test("monitoring page loads", async ({ page }) => {
  await page.click("text=Live Monitoring");
  await expect(page).toHaveURL(/\/monitoring/);
  await expect(page.locator("text=Live Network Monitoring")).toBeVisible();
});

test("ml training and prediction flow", async ({ page }) => {
  await page.click("text=Machine Learning");
  await expect(page).toHaveURL(/\/ml/);
  await page.click("button:has-text('Train Model')");
  await expect(page.locator("text=Trained model")).toBeVisible({ timeout: 60000 });
  await page.click("button:has-text('Run Prediction')");
  await expect(page.locator("text=Predicted")).toBeVisible({ timeout: 60000 });
});

test("alerts page loads", async ({ page }) => {
  await page.click("text=Alerts");
  await expect(page).toHaveURL(/\/alerts/);
  await expect(page.getByRole("heading", { name: "Alerts" })).toBeVisible();
});

test("incidents can be created", async ({ page }) => {
  await page.click("text=Incidents");
  await expect(page).toHaveURL(/\/incidents/);
  await page.fill('input[placeholder="Incident title"]', "E2E Playwright incident");
  await page.click("button:has-text('Create')");
  await expect(page.locator("text=E2E Playwright incident")).toBeVisible();
});

test("analytics page loads", async ({ page }) => {
  await page.click("text=Analytics");
  await expect(page).toHaveURL(/\/analytics/);
  await expect(page.getByRole("heading", { name: "Analytics" })).toBeVisible();
});

test("audit logs page loads", async ({ page }) => {
  await page.click("text=Audit Logs");
  await expect(page).toHaveURL(/\/audit/);
  await expect(page.locator("text=Audit Logs")).toBeVisible();
});
