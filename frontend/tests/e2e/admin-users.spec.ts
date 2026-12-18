import {
  expect,
  test,
  type APIRequestContext,
  type Locator,
  type Page,
} from "@playwright/test";

const API_URL = "http://127.0.0.1:8000";
const ADMIN_EMAIL = "admin@example.com";
const ADMIN_PASSWORD = "password123";
const MAX_USER_PAGES = 200;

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
  return { name: user.name, email: user.email, username: body.user.username };
}

async function adminToken(request: APIRequestContext): Promise<string> {
  const response = await request.post(`${API_URL}/v1/login`, {
    data: { email: ADMIN_EMAIL, password: ADMIN_PASSWORD },
  });
  expect(response.ok()).toBe(true);
  const body = (await response.json()) as { token: string };
  return body.token;
}

async function createRole(
  request: APIRequestContext,
  token: string,
  name: string,
): Promise<void> {
  const response = await request.post(`${API_URL}/v1/roles`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { name, description: "Created by the end-to-end suite." },
  });
  expect(response.ok()).toBe(true);
}

/**
 * Pages through the users table until the row for username is shown. The API
 * lists users by id, so a new user may be on a later page. Each page change
 * waits for the first row to change, so no page is skipped.
 */
async function findUserRow(page: Page, username: string): Promise<Locator> {
  const row = page.getByRole("row").filter({ hasText: `@${username}` });
  const firstRow = page.getByRole("row").nth(1);
  const next = page.getByRole("link", { name: "Go to next page" });

  await expect(page.getByRole("table")).toBeVisible();
  for (let index = 0; index < MAX_USER_PAGES; index += 1) {
    if ((await row.count()) > 0) {
      return row;
    }
    if (
      (await next.count()) === 0 ||
      (await next.getAttribute("aria-disabled")) === "true"
    ) {
      break;
    }
    const previous = await firstRow.innerText();
    await next.click();
    await expect(firstRow).not.toHaveText(previous);
  }
  throw new Error(`User @${username} was not found in the users table.`);
}

async function signInAsAdministrator(page: Page): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

test("an administrator edits a user's name from the users table", async ({
  page,
  request,
}) => {
  test.setTimeout(120_000);

  const target = await registerUser(request, "edit-user");
  const newName = `E2E Renamed ${uniqueSuffix()}`;

  await signInAsAdministrator(page);
  await page.goto("/admin/users");
  await expect(
    page.getByRole("heading", { level: 1, name: "Users" }),
  ).toBeVisible();

  const row = await findUserRow(page, target.username);
  await row.getByRole("button", { name: "Edit", exact: true }).click();

  const dialog = page.getByRole("dialog");
  await expect(
    dialog.getByRole("heading", { name: `Edit ${target.name}` }),
  ).toBeVisible();
  await dialog.getByLabel("Name", { exact: true }).fill(newName);
  await dialog.getByRole("button", { name: "Save user" }).click();

  await expect(page.getByText(`Updated ${target.username}`)).toBeVisible();
  await expect(dialog).toBeHidden();
  await expect(row).toContainText(newName);
});

test("an administrator toggles a role for a user and saves it", async ({
  page,
  request,
}) => {
  test.setTimeout(120_000);

  const suffix = uniqueSuffix();
  const target = await registerUser(request, "roles-user");
  const roleName = `E2E Role ${suffix}`;
  await createRole(request, await adminToken(request), roleName);

  await signInAsAdministrator(page);
  await page.goto("/admin/users");

  const row = await findUserRow(page, target.username);
  await row.getByRole("button", { name: "Roles", exact: true }).click();

  const dialog = page.getByRole("dialog");
  await expect(
    dialog.getByRole("heading", { name: `Roles for ${target.name}` }),
  ).toBeVisible();
  const roleCheckbox = dialog.getByRole("checkbox", { name: roleName });
  await expect(roleCheckbox).not.toBeChecked();
  await roleCheckbox.check();
  await dialog.getByRole("button", { name: "Save roles" }).click();

  await expect(
    page.getByText(`Roles updated for ${target.name}`),
  ).toBeVisible();
  await expect(dialog).toBeHidden();

  await row.getByRole("button", { name: "Roles", exact: true }).click();
  await expect(
    page.getByRole("dialog").getByRole("checkbox", { name: roleName }),
  ).toBeChecked();
});

test("an administrator adds a new user who can then sign in", async ({
  page,
  request,
}) => {
  const suffix = uniqueSuffix();
  const name = `E2E Created ${suffix}`;
  const username = `e2e-created-${suffix}`;
  const email = `created-${suffix}@example.com`;
  const password = `created-${suffix}-pass`;

  await signInAsAdministrator(page);
  await page.goto("/admin/users");
  await expect(
    page.getByRole("heading", { level: 1, name: "Users" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "New user" }).click();
  const dialog = page.getByRole("dialog", { name: "New user" });
  await dialog.getByLabel("Name", { exact: true }).fill(name);
  await dialog.getByLabel("Email", { exact: true }).fill(email);
  await dialog.getByLabel("Password", { exact: true }).fill(password);
  await dialog.getByRole("button", { name: "Create user" }).click();

  await expect(page.getByText("User created")).toBeVisible();
  await expect(await findUserRow(page, username)).toContainText(email);

  const login = await request.post(`${API_URL}/v1/login`, {
    data: { email, password },
  });
  expect(login.ok()).toBe(true);
});
