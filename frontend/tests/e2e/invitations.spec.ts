import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test, type Page } from "@playwright/test";

const execFileAsync = promisify(execFile);
const ADMIN_EMAIL = "admin@example.com";
const ADMIN_PASSWORD = "password123";
const DATABASE = process.env.E2E_DB ?? "ignite_e2e";
const LINK_PATTERN = /set-password\?token=([A-Za-z0-9_-]+)/;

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
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

/**
 * Read the invitation link the API queued for email. The queue is stored in
 * the database, and the mail worker is not running during end-to-end tests.
 */
async function invitationLinkFor(email: string): Promise<string> {
  const sql = `select payload::text from jobs where payload->>'link' is not null and payload->>'email' = '${email}' order by available_at desc limit 1`;
  const { stdout } = await execFileAsync("psql", [
    "-h",
    "127.0.0.1",
    "-U",
    "postgres",
    "-d",
    DATABASE,
    "-tAc",
    sql,
  ]);
  const match = LINK_PATTERN.exec(stdout);
  if (!match) {
    throw new Error(`No invitation link was queued for ${email}.`);
  }
  return match[0];
}

async function signInAsAdministrator(page: Page): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

test("an administrator invites a user, who sets a password and signs in", async ({
  browser,
  page,
}) => {
  const suffix = uniqueSuffix();
  const name = `E2E Invited ${suffix}`;
  const email = `invited-${suffix}@example.com`;

  await test.step("the administrator adds the user", async () => {
    await signInAsAdministrator(page);
    await page.goto("/admin/users");
    await page.getByRole("button", { name: "New user" }).click();
    const dialog = page.getByRole("dialog", { name: "New user" });
    await dialog.getByLabel("Name", { exact: true }).fill(name);
    await dialog.getByLabel("Email", { exact: true }).fill(email);
    await dialog.getByRole("button", { name: "Create user" }).click();

    await expect(page.getByText("User created")).toBeVisible();
  });

  // The invitee has no session, so they use a separate browser context.
  const invitee = await browser.newContext();
  const invited = await invitee.newPage();

  await test.step("the user opens the invitation and chooses a password", async () => {
    const link = await invitationLinkFor(email);
    await invited.goto(`/${link}`);

    await expect(
      invited.getByRole("heading", { level: 1, name: "Set your password" }),
    ).toBeVisible();
    await invited.getByRole("button", { name: "Generate password" }).click();
    const chosen = await invited
      .getByLabel("Password", { exact: true })
      .inputValue();
    expect(chosen.length).toBeGreaterThanOrEqual(8);
    await invited.getByRole("button", { name: "Set password" }).click();

    await expect(invited).toHaveURL(/\/login$/);
    await expect(
      invited.getByText("Password set. Sign in with your new password."),
    ).toBeVisible();

    await invited.getByLabel("Email").fill(email);
    await invited.getByLabel("Password", { exact: true }).fill(chosen);
    await invited.getByRole("button", { name: "Sign in" }).click();
    await expect(invited).toHaveURL(/\/dashboard$/);
  });

  await test.step("the invitation link works only once", async () => {
    const link = await invitationLinkFor(email);
    const reopened = await browser.newContext();
    const retry = await reopened.newPage();
    await retry.goto(`/${link}`);
    await retry.getByRole("button", { name: "Set password" }).click();

    await expect(
      retry.getByText("This password link is invalid or has expired."),
    ).toBeVisible();
    await reopened.close();
  });

  await invitee.close();
});
