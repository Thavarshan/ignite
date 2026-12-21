import { expect, test, type Page } from "@playwright/test";

const ADMIN_EMAIL = "admin@example.com";
const ADMIN_PASSWORD = "password123";

const runtimeErrors = new WeakMap<Page, string[]>();

test.beforeEach(({ page }) => {
  const errors: string[] = [];
  runtimeErrors.set(page, errors);
  page.on("pageerror", (error) => {
    errors.push(error.message);
  });
});

test.afterEach(({ page }) => {
  expect(runtimeErrors.get(page) ?? []).toEqual([]);
});

const NAV_LINKS = [
  { label: "Channels", path: "/dashboard" },
  { label: "AI workflows", path: "/workflows", heading: "AI workflows" },
  { label: "Users", path: "/admin/users", heading: "Users" },
  { label: "Roles", path: "/admin/roles", heading: "Roles" },
  { label: "Permissions", path: "/admin/permissions", heading: "Permissions" },
] as const;

test("every header link opens its page without a runtime error", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  for (const link of NAV_LINKS) {
    await test.step(link.label, async () => {
      await page
        .locator("header")
        .getByRole("link", { name: link.label, exact: true })
        .click();

      await expect(page).toHaveURL(new RegExp(`${link.path}$`));
      if ("heading" in link) {
        await expect(
          page.getByRole("heading", { level: 1, name: link.heading }),
        ).toBeVisible();
      } else {
        await expect(
          page.getByRole("textbox", { name: "Search channels" }),
        ).toBeVisible();
      }
    });
  }
});

test("the account page is reached from the profile menu", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("menuitem", { name: "Account" }).click();

  await expect(page).toHaveURL(/\/account$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "Account" }),
  ).toBeVisible();
});
