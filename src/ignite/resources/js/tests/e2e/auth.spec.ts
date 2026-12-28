import { expect, test, type Page } from "@playwright/test";

const API_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:18000";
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

test("the seeded administrator signs in, reaches the dashboard, and signs out", async ({
  page,
}) => {
  await test.step("sign in", async () => {
    await page.goto("/login");
    await page.getByLabel("Email").fill(ADMIN_EMAIL);
    await page.getByLabel("Password").fill(ADMIN_PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(
      page.getByRole("textbox", { name: "Search channels" }),
    ).toBeVisible();
  });

  await test.step("sign out", async () => {
    await page.getByRole("button", { name: "Account menu" }).click();
    await page.getByRole("menuitem", { name: "Sign out" }).click();

    await expect(page).toHaveURL(/\/login(\?|$)/);
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  });
});

test("a wrong password shows an error and keeps the user on the sign-in page", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(`wrong-${uniqueSuffix()}`);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(
    page.getByText("These credentials do not match our records."),
  ).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveAttribute("aria-invalid", "true");
  await expect(page).toHaveURL(/\/login(\?|$)/);
});

test("a new user registers, lands on the dashboard, and gets a generated username", async ({
  page,
}) => {
  const suffix = uniqueSuffix();
  const name = `E2E Register ${suffix}`;
  const email = `e2e-register-${suffix}@example.com`;
  const password = "password123";

  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill(name);
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);

  const registered = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" &&
      response.url().endsWith("/v1/register"),
  );
  await page.getByRole("button", { name: "Create account" }).click();
  const body = (await (await registered).json()) as {
    user: { username: string };
  };
  const username = body.user.username;

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(
    page.getByRole("textbox", { name: "Search channels" }),
  ).toBeVisible();

  await test.step("the generated username is shown on the profile", async () => {
    await page.goto(`/users/${username}`);

    await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
    await expect(
      page.getByText(`@${username}`, { exact: true }).first(),
    ).toBeVisible();
  });
});

test("a signed-out visitor to a protected page is sent to sign in and returned afterwards", async ({
  page,
  request,
}) => {
  const suffix = uniqueSuffix();
  const email = `e2e-guard-${suffix}@example.com`;
  const password = "password123";
  const created = await request.post(`${API_URL}/v1/register`, {
    data: { name: `E2E Guard ${suffix}`, email, password },
  });
  expect(created.ok()).toBe(true);

  await page.goto("/account");
  await expect(page).toHaveURL(/\/login\?next=%2Faccount$/);

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/account$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "Account" }),
  ).toBeVisible();
});
