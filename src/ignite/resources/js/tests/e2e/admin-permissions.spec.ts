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

test("an administrator chooses a resource and action, and edits a permission", async ({
  page,
}) => {
  const suffix = uniqueSuffix();
  const description = `Reads ${suffix}`;

  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto("/admin/permissions");
  await expect(
    page.getByRole("heading", { level: 1, name: "Permissions" }),
  ).toBeVisible();

  await test.step("names come from a resource and an action, not free text", async () => {
    await page.getByRole("button", { name: "New permission" }).click();
    const dialog = page.getByRole("dialog", { name: "New permission" });
    await expect(dialog.getByLabel("Name", { exact: true })).toHaveCount(0);
    await expect(
      dialog.getByRole("button", { name: "Create permission" }),
    ).toBeDisabled();

    await dialog.getByRole("combobox", { name: "Resource" }).click();
    await page.getByRole("option", { name: "replies", exact: true }).click();
    await dialog.getByRole("combobox", { name: "Action" }).click();
    await page.getByRole("option", { name: "Read", exact: true }).click();
    await dialog.getByRole("button", { name: "Create permission" }).click();

    await expect(
      page.getByText("The permission name replies:read is already taken."),
    ).toBeVisible();
    await page.keyboard.press("Escape");
  });

  await test.step("edit the description of an existing permission", async () => {
    const row = await showPermissionRow(page, "replies:read");
    await row.getByRole("button", { name: "Edit", exact: true }).click();
    const dialog = page.getByRole("dialog", { name: "Edit permission" });
    await expect(dialog.getByRole("combobox", { name: "Resource" })).toHaveText(
      "replies",
    );
    await dialog.getByLabel("Description", { exact: true }).fill(description);
    await dialog.getByRole("button", { name: "Save permission" }).click();
    await expect(page.getByText("Permission updated")).toBeVisible();
    const updatedRow = await showPermissionRow(page, "replies:read");
    await updatedRow.getByRole("button", { name: "Edit" }).click();
    const updatedDialog = page.getByRole("dialog", {
      name: "Edit permission",
    });
    await expect(
      updatedDialog.getByLabel("Description", { exact: true }),
    ).toHaveValue(description);
  });
});
