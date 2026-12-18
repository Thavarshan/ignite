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

const MAX_PAGES = 200;

/**
 * Pages through the permissions table until the row for name is shown, then
 * returns that row. The list is ordered by id, so a new permission can sit on
 * a later page.
 */
async function showPermissionRow(page: Page, name: string) {
  const row = page.getByRole("row").filter({ hasText: name });
  const next = page.getByRole("link", { name: "Go to next page" });
  await expect(page.getByRole("table")).toBeVisible();
  for (let index = 0; index < MAX_PAGES; index += 1) {
    const found = await row
      .waitFor({ state: "visible", timeout: 3_000 })
      .then(() => true)
      .catch(() => false);
    if (found) {
      return row;
    }
    await next.waitFor({ state: "attached" });
    if ((await next.getAttribute("aria-disabled")) !== "false") {
      break;
    }
    const firstRow = page.getByRole("row").nth(1);
    const previous = await firstRow.innerText();
    await next.click();
    await expect(firstRow).not.toHaveText(previous);
  }
  throw new Error(`Permission ${name} was not found in the table.`);
}

function uniqueSuffix(): string {
  return Array.from({ length: 10 }, () =>
    String.fromCharCode(97 + Math.floor(Math.random() * 26)),
  ).join("");
}

test("an administrator creates, edits, and deletes a permission", async ({
  page,
}) => {
  const suffix = uniqueSuffix();
  const permissionName = `threads:manage_${suffix}`;
  const description = `Reads ${suffix}`;
  const updatedDescription = `Reads and lists ${suffix}`;

  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto("/admin/permissions");
  await expect(
    page.getByRole("heading", { level: 1, name: "Permissions" }),
  ).toBeVisible();

  await test.step("the name must look like resource:action", async () => {
    await page.getByRole("button", { name: "New permission" }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel("Name", { exact: true }).fill("E2E:Read");

    await expect(
      dialog.getByText("Use lowercase letters and underscores"),
    ).toBeVisible();
    await expect(
      dialog.getByRole("button", { name: "Create permission" }),
    ).toBeDisabled();

    await dialog.getByLabel("Name", { exact: true }).fill(permissionName);
    await expect(
      dialog.getByText("Use lowercase letters and underscores"),
    ).toHaveCount(0);
    await dialog.getByLabel("Description", { exact: true }).fill(description);
    await dialog.getByRole("button", { name: "Create permission" }).click();
  });

  await test.step("the new permission is listed", async () => {
    const row = await showPermissionRow(page, permissionName);
    await expect(row).toBeVisible();
    await expect(row).toContainText(description);
  });

  await test.step("edit the description", async () => {
    const row = await showPermissionRow(page, permissionName);
    await row.getByRole("button", { name: "Edit", exact: true }).click();
    await page
      .getByRole("dialog")
      .getByLabel("Description", { exact: true })
      .fill(updatedDescription);
    await page.getByRole("button", { name: "Save permission" }).click();

    await expect(page.getByText("Permission updated")).toBeVisible();
    await expect(await showPermissionRow(page, permissionName)).toContainText(
      updatedDescription,
    );
  });

  await test.step("delete the permission", async () => {
    const row = await showPermissionRow(page, permissionName);
    await row.getByRole("button", { name: "Delete", exact: true }).click();
    await page
      .getByRole("alertdialog")
      .getByRole("button", { name: "Delete", exact: true })
      .click();

    await expect(page.getByText("Permission deleted")).toBeVisible();
    await expect(
      page.getByRole("row").filter({ hasText: permissionName }),
    ).toHaveCount(0);
  });
});
