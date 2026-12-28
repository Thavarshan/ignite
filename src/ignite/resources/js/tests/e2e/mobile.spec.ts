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

test("mobile navigation, skip link, and workflow form are usable", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.getByRole("button", { name: "Open navigation" }).click();
  const mobileNavigation = page.getByRole("navigation", {
    name: "Mobile navigation",
  });
  await mobileNavigation.getByRole("link", { name: "AI workflows" }).click();
  await expect(page).toHaveURL(/\/workflows$/);
  await expect(page.getByLabel("Prompt", { exact: true })).toBeVisible();

  const skipLink = page.getByRole("link", { name: "Skip to main content" });
  await skipLink.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();

  const example = page.getByRole("button", {
    name: "Summarise the open threads in the support channel.",
  });
  await expect(example).toBeVisible();
  const exampleBounds = await example.boundingBox();
  expect(exampleBounds?.height).toBeGreaterThanOrEqual(44);

  await page.getByText("Advanced options", { exact: true }).click();
  await expect(page.getByLabel("Prompt version")).toBeVisible();

  const overflows = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth,
  );
  expect(overflows).toBe(false);
});
