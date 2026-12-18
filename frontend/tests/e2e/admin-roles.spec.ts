import {
  expect,
  test,
  type APIRequestContext,
  type Page,
} from "@playwright/test";

const API_URL = "http://127.0.0.1:8000";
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

async function adminToken(request: APIRequestContext): Promise<string> {
  const response = await request.post(`${API_URL}/v1/login`, {
    data: { email: ADMIN_EMAIL, password: ADMIN_PASSWORD },
  });
  expect(response.ok()).toBe(true);
  const body = (await response.json()) as { token: string };
  return body.token;
}

test("an administrator creates a role, edits it, grants a permission, and deletes it", async ({
  page,
  request,
}) => {
  const suffix = uniqueSuffix();
  const roleName = `E2E Role ${suffix}`;
  const description = `First description ${suffix}`;
  const updatedDescription = `Updated description ${suffix}`;
  const permissionName = `threads:view_${suffix}`;
  const token = await adminToken(request);

  const permission = await request.post(`${API_URL}/v1/permissions`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { name: permissionName, description: "Created by the e2e suite." },
  });
  expect(permission.ok()).toBe(true);
  const permissionId = ((await permission.json()) as { id: number }).id;

  try {
    await page.goto("/login");
    await page.getByLabel("Email").fill(ADMIN_EMAIL);
    await page.getByLabel("Password").fill(ADMIN_PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page).toHaveURL(/\/dashboard$/);

    await page.goto("/admin/roles");
    await expect(
      page.getByRole("heading", { level: 1, name: "Roles" }),
    ).toBeVisible();

    await test.step("create the role", async () => {
      await page.getByRole("button", { name: "New role" }).click();
      await page.getByLabel("Name", { exact: true }).fill(roleName);
      await page.getByLabel("Description", { exact: true }).fill(description);
      await page.getByRole("button", { name: "Create role" }).click();

      const row = page.getByRole("row").filter({ hasText: roleName });
      await expect(row).toBeVisible();
      await expect(row).toContainText(description);
    });

    await test.step("edit the description", async () => {
      const row = page.getByRole("row").filter({ hasText: roleName });
      await row.getByRole("button", { name: "Edit", exact: true }).click();
      await page
        .getByRole("dialog")
        .getByLabel("Description", { exact: true })
        .fill(updatedDescription);
      await page.getByRole("button", { name: "Save role" }).click();

      await expect(page.getByText("Role updated")).toBeVisible();
      await expect(
        page.getByRole("row").filter({ hasText: roleName }),
      ).toContainText(updatedDescription);
    });

    await test.step("grant a permission from the role page", async () => {
      await page
        .getByRole("row")
        .filter({ hasText: roleName })
        .getByRole("link", { name: roleName, exact: true })
        .click();

      await expect(page).toHaveURL(/\/admin\/roles\/\d+$/);
      await expect(
        page.getByRole("heading", { level: 1, name: roleName }),
      ).toBeVisible();

      await page.getByRole("checkbox", { name: permissionName }).check();
      await page.getByRole("button", { name: "Save permissions" }).click();
      await expect(page.getByText("Permissions saved")).toBeVisible();

      await page.reload();
      await expect(
        page.getByRole("checkbox", { name: permissionName }),
      ).toBeChecked();
    });

    await test.step("delete the role", async () => {
      await page.goto("/admin/roles");
      const row = page.getByRole("row").filter({ hasText: roleName });
      await row.getByRole("button", { name: "Delete", exact: true }).click();
      await page
        .getByRole("alertdialog")
        .getByRole("button", { name: "Delete", exact: true })
        .click();

      await expect(page.getByText("Role deleted")).toBeVisible();
      await expect(
        page.getByRole("row").filter({ hasText: roleName }),
      ).toHaveCount(0);
    });
  } finally {
    await request.delete(`${API_URL}/v1/permissions/${permissionId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  }
});
