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

interface RegisteredUser {
  name: string;
  email: string;
  password: string;
  username: string;
}

function uniqueSuffix(): string {
  return Array.from({ length: 10 }, () =>
    String.fromCharCode(97 + Math.floor(Math.random() * 26)),
  ).join("");
}

async function registerUser(
  request: APIRequestContext,
  label: string,
): Promise<RegisteredUser> {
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
  const body = (await response.json()) as { user: { username: string } };
  return { ...user, username: body.user.username };
}

test("a signed-in user sees another user's name and username but not their email", async ({
  page,
  request,
}) => {
  const viewer = await registerUser(request, "viewer");
  const target = await registerUser(request, "target");

  await page.goto("/login");
  await page.getByLabel("Email").fill(viewer.email);
  await page.getByLabel("Password").fill(viewer.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto(`/users/${target.username}`);

  await expect(
    page.getByRole("heading", { level: 1, name: target.name }),
  ).toBeVisible();
  await expect(
    page.getByText(`@${target.username}`, { exact: true }).first(),
  ).toBeVisible();
  await expect(page.locator("main")).not.toContainText(target.email);
  await expect(page.locator("body")).not.toContainText(target.email);
});
