import { expect, test, type Page } from "@playwright/test";

const API_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:18000";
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

test("a regular user sees permitted pages but not admin actions or protected knowledge", async ({
  page,
  request,
}) => {
  const suffix = uniqueSuffix();
  const email = `e2e-authz-${suffix}@example.com`;
  const password = "password123";
  const created = await request.post(`${API_URL}/v1/register`, {
    data: { name: `E2E Authorization ${suffix}`, email, password },
  });
  expect(created.ok()).toBe(true);

  const protectedReads: string[] = [];
  page.on("request", (outgoing) => {
    if (
      outgoing.url().includes("/v1/knowledge/base") ||
      outgoing.url().includes("/v1/knowledge/sources")
    ) {
      protectedReads.push(outgoing.url());
    }
  });

  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await expect(
    page.locator("header").getByRole("link", { name: "Roles", exact: true }),
  ).toBeVisible();
  await expect(
    page.locator("header").getByRole("link", {
      name: "Knowledge base",
      exact: true,
    }),
  ).toHaveCount(0);

  await page.goto("/admin/roles");
  await expect(
    page.getByRole("heading", { level: 1, name: "Roles" }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "New role" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Edit", exact: true })).toHaveCount(
    0,
  );
  await expect(
    page.getByRole("button", { name: "Delete", exact: true }),
  ).toHaveCount(0);

  await page.goto("/admin/knowledge");
  await expect(
    page.getByText("You do not have access to this page"),
  ).toBeVisible();
  expect(protectedReads).toEqual([]);
});
