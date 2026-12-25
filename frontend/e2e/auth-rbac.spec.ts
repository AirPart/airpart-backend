import { expect, test, type Page } from "@playwright/test";

const DEMO_PASSWORD = "demo-pass-12345";

async function login(page: Page, username: string): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("نام کاربری").fill(username);
  await page.getByLabel("رمز عبور").fill(DEMO_PASSWORD);
  await page.getByRole("button", { name: "ورود", exact: true }).click();
}

test.describe("authentication and RBAC UI", () => {
  test("logs in through the form and reaches /dashboard", async ({ page }) => {
    await login(page, "alice");

    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(
      page.getByRole("heading", { name: "داشبورد عملیات هوایی" }),
    ).toBeVisible();
    await expect(page.getByTestId("nav-inventory-btn")).toBeVisible();
    await expect(page.getByTestId("nav-sales-btn")).toBeVisible();
  });

  test("hides controls for a user without the required permission", async ({
    page,
  }) => {
    await login(page, "carol");

    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(page.getByTestId("nav-inventory-btn")).toHaveCount(0);
    await expect(page.getByTestId("nav-sales-btn")).toHaveCount(0);
  });

  test("persists a rotated refresh token across page reloads", async ({
    page,
  }) => {
    await login(page, "alice");
    await expect(page).toHaveURL(/\/dashboard$/);

    await page.reload();
    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(
      page.getByRole("heading", { name: "داشبورد عملیات هوایی" }),
    ).toBeVisible();

    await page.reload();
    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(
      page.getByRole("heading", { name: "داشبورد عملیات هوایی" }),
    ).toBeVisible();
  });

  test("redirects to /login when session refresh fails", async ({ page }) => {
    await login(page, "alice");
    await expect(page).toHaveURL(/\/dashboard$/);

    await page.context().clearCookies();
    await page.evaluate(() => {
      window.sessionStorage.clear();
      window.localStorage.clear();
    });
    await page.reload();

    await expect(page).toHaveURL(/\/login$/);
    await expect(
      page.getByRole("heading", { name: "ورود به سامانه" }),
    ).toBeVisible();
  });
});
