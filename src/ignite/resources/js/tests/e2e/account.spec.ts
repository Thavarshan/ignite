import {
  expect,
  test,
  type APIRequestContext,
  type Page,
} from "@playwright/test";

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

interface TestUser {
  name: string;
  email: string;
  password: string;
}

function uniqueSuffix(): string {
  return Array.from({ length: 10 }, () =>
    String.fromCharCode(97 + Math.floor(Math.random() * 26)),
  ).join("");
}

async function createUser(
  request: APIRequestContext,
  label: string,
): Promise<TestUser> {
  const suffix = uniqueSuffix();
  const user = {
    name: `E2E ${label} ${suffix}`,
    email: `e2e-${label}-${suffix}@example.com`,
    password: "password123",
  };
  const response = await request.post(`${API_URL}/v1/register`, {
    data: user,
  });
  expect(response.ok()).toBe(true);
  return user;
}

async function signIn(page: Page, email: string, password: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("a signed-in user saves a new profile name", async ({ page, request }) => {
  const user = await createUser(request, "profile");
  const newName = `E2E Renamed ${uniqueSuffix()}`;

  await signIn(page, user.email, user.password);
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto("/account");
  await expect(
    page.getByRole("heading", { level: 1, name: "Account" }),
  ).toBeVisible();

  await page.getByLabel("Name", { exact: true }).fill(newName);
  await page.getByRole("button", { name: "Save changes" }).click();

  await expect(page.getByText("Profile updated.")).toBeVisible();

  await page.reload();
  await expect(page.getByLabel("Name", { exact: true })).toHaveValue(newName);
});

test("a user changes the password and signs in again with the new one", async ({
  page,
  request,
}) => {
  const user = await createUser(request, "password");
  const newPassword = `changed-${uniqueSuffix()}`;

  await signIn(page, user.email, user.password);
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto("/account");
  await page.getByLabel("New password", { exact: true }).fill(newPassword);
  await page
    .getByLabel("Confirm new password", { exact: true })
    .fill(newPassword);
  await page.getByRole("button", { name: "Update password" }).click();

  await expect(
    page.getByText("Password updated. Other sessions have been signed out."),
  ).toBeVisible();

  await test.step("sign out and sign in with the new password", async () => {
    await page.getByRole("button", { name: "Account menu" }).click();
    await page.getByRole("menuitem", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login(\?|$)/);

    await signIn(page, user.email, newPassword);
    await expect(page).toHaveURL(/\/dashboard$/);
  });
});

test("a user deletes their account after confirming", async ({
  page,
  request,
}) => {
  const user = await createUser(request, "delete");

  await signIn(page, user.email, user.password);
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto("/account");
  await page
    .getByRole("button", { name: "Delete account", exact: true })
    .click();
  await expect(
    page.getByText("This permanently deletes your account"),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Delete account permanently" })
    .click();

  await expect(page).toHaveURL(/\/login\?next=%2Faccount$/);

  await signIn(page, user.email, user.password);
  await expect(
    page.getByText("These credentials do not match our records."),
  ).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveAttribute("aria-invalid", "true");
  await expect(page).toHaveURL(/\/login(\?|$)/);
});
