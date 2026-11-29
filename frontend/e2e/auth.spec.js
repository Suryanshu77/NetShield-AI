import { test, expect } from "@playwright/test";

test("invalid credentials show error", async ({ page }) => {
  await page.goto("/");
  await page.fill('input[placeholder="Email"]', "nope@example.com");
  await page.fill('input[placeholder="Password"]', "wrong");
  await page.click("button:has-text('Login')");
  await expect(page.locator("text=Invalid Email or Password")).toBeVisible();
});

test("admin login reaches dashboard", async ({ page }) => {
  await page.goto("/");
  await page.fill('input[placeholder="Email"]', "admin@gmail.com");
  await page.fill('input[placeholder="Password"]', "admin123");
  await page.click("button:has-text('Login')");
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.locator("text=Welcome")).toBeVisible();
});

test("authentication persists on reload", async ({ page }) => {
  await page.goto("/");
  await page.fill('input[placeholder="Email"]', "admin@gmail.com");
  await page.fill('input[placeholder="Password"]', "admin123");
  await page.click("button:has-text('Login')");
  await expect(page).toHaveURL(/\/dashboard/);
  await page.reload();
  await expect(page).toHaveURL(/\/dashboard/);
});

test("logout returns to login", async ({ page }) => {
  await page.goto("/");
  await page.fill('input[placeholder="Email"]', "admin@gmail.com");
  await page.fill('input[placeholder="Password"]', "admin123");
  await page.click("button:has-text('Login')");
  await page.click("button:has-text('Logout')");
  await expect(page).toHaveURL("/");
});
