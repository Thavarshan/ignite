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

function uniqueSuffix(): string {
  return Array.from({ length: 10 }, () =>
    String.fromCharCode(97 + Math.floor(Math.random() * 26)),
  ).join("");
}

test("an administrator queues a workflow run and sees it in their runs", async ({
  page,
}) => {
  const prompt = `E2E prompt ${uniqueSuffix()}`;

  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page
    .locator("header")
    .getByRole("link", { name: "AI workflows" })
    .click();
  await expect(page).toHaveURL(/\/workflows$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "AI workflows" }),
  ).toBeVisible();

  await page.getByLabel("Prompt", { exact: true }).fill(prompt);
  await page.getByRole("button", { name: "Run workflow" }).click();

  await expect(page.getByText("Workflow queued")).toBeVisible();
  const run = page.getByRole("listitem").filter({ hasText: prompt });
  await expect(run).toBeVisible();
  await expect(run).toContainText("Queued");
});
