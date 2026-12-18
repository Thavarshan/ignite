import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";

const ADMIN_EMAIL = "admin@example.com";
const ADMIN_PASSWORD = "password123";
const LINK_PATTERN = /set-password\?token=([A-Za-z0-9_-]+)/;

interface LogRecord {
  event?: string;
  to?: string;
  body?: string;
}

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

const BACKEND_DIR = path.resolve(process.cwd(), "../backend");
const LOG_FILE = path.join(BACKEND_DIR, "storage/logs/ignite.log");

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Find the link in the newest invitation mailed to ``email``. End-to-end runs
 * use the log mailer, which writes each message as a JSON line to the log.
 */
function latestInvitationLink(
  email: string,
  contents: string,
): string | undefined {
  let link: string | undefined;
  for (const line of contents.split("\n")) {
    let record: LogRecord;
    try {
      record = JSON.parse(line) as LogRecord;
    } catch {
      continue;
    }
    if (record.event === "mail_sent" && record.to === email) {
      link = LINK_PATTERN.exec(record.body ?? "")?.[0] ?? link;
    }
  }
  return link;
}

/**
 * Run the mail worker until the invitation for ``email`` is mailed, and return
 * its link. Links differ once a newer invitation replaces them, so ``previous``
 * is skipped. The worker is stopped after a short pause so the finished job is
 * removed from the queue.
 */
async function invitationLinkFor(
  email: string,
  previous?: string,
): Promise<string> {
  const worker = spawn(
    path.join(BACKEND_DIR, ".venv/bin/ignite"),
    ["queue:work", "--queue", "mail"],
    {
      cwd: BACKEND_DIR,
      env: { ...process.env, LOG_JSON: "true" },
      stdio: "ignore",
    },
  );
  try {
    const deadline = Date.now() + 25_000;
    while (Date.now() < deadline) {
      const contents = await readFile(LOG_FILE, "utf8").catch(() => "");
      const link = latestInvitationLink(email, contents);
      if (link && link !== previous) {
        await delay(1_000);
        return link;
      }
      await delay(200);
    }
    throw new Error(`No invitation link was mailed to ${email}.`);
  } finally {
    worker.kill();
  }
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

const MAX_PAGES = 200;

/** Page through the users table until the row with this email is shown. */
async function userRowFor(page: Page, email: string) {
  const row = page.getByRole("row").filter({ hasText: email });
  const firstRow = page.getByRole("row").nth(1);
  const next = page.getByRole("link", { name: "Go to next page" });

  await expect(page.getByRole("table")).toBeVisible();
  for (let index = 0; index < MAX_PAGES; index += 1) {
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
  throw new Error(`${email} was not found in the users table.`);
}

test("resending an invitation replaces the earlier link", async ({
  browser,
  page,
}) => {
  const suffix = uniqueSuffix();
  const email = `resent-${suffix}@example.com`;

  await signInAsAdministrator(page);
  await page.goto("/admin/users");
  await page.getByRole("button", { name: "New user" }).click();
  const dialog = page.getByRole("dialog", { name: "New user" });
  await dialog.getByLabel("Name", { exact: true }).fill(`E2E Resent ${suffix}`);
  await dialog.getByLabel("Email", { exact: true }).fill(email);
  await dialog.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("User created")).toBeVisible();

  const firstLink = await invitationLinkFor(email);
  const row = await userRowFor(page, email);
  await row.getByRole("button", { name: "Resend invitation" }).click();
  await expect(page.getByText(`Invitation sent to ${email}`)).toBeVisible();

  const secondLink = await invitationLinkFor(email, firstLink);
  expect(secondLink).not.toBe(firstLink);

  const invitee = await browser.newContext();
  const replaced = await invitee.newPage();
  await replaced.goto(`/${firstLink}`);
  await replaced.getByRole("button", { name: "Set password" }).click();
  await expect(
    replaced.getByText("This password link is invalid or has expired."),
  ).toBeVisible();

  await replaced.goto(`/${secondLink}`);
  await replaced.getByRole("button", { name: "Set password" }).click();
  await expect(replaced).toHaveURL(/\/login$/);
  await invitee.close();
});
