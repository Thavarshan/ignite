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

function uniqueSuffix(): string {
  return Array.from({ length: 10 }, () =>
    String.fromCharCode(97 + Math.floor(Math.random() * 26)),
  ).join("");
}

test("an administrator runs a channel through threads, replies, and deletion", async ({
  page,
}) => {
  test.setTimeout(120_000);

  const suffix = uniqueSuffix();
  const channelName = `E2E Channel ${suffix}`;
  const threadTitle = `E2E Thread ${suffix}`;
  const updatedThreadTitle = `E2E Thread Edited ${suffix}`;
  const replyBody = `E2E reply ${suffix}`;
  const updatedReplyBody = `E2E reply edited ${suffix}`;
  let channelPath = "";

  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await test.step("create a channel and open it", async () => {
    await page.getByRole("button", { name: "New channel" }).click();
    await page.getByLabel("Name", { exact: true }).fill(channelName);
    await page.getByRole("button", { name: "Create channel" }).click();

    const channelLink = page.getByRole("link", { name: channelName });
    await expect(channelLink).toBeVisible();
    await channelLink.click();

    await expect(page).toHaveURL(/\/channels\/[^/]+$/);
    channelPath = new URL(page.url()).pathname;
    await expect(
      page.getByRole("heading", { level: 1, name: channelName }),
    ).toBeVisible();
  });

  await test.step("start a thread and open it", async () => {
    await page.getByRole("button", { name: "Start a thread" }).click();
    await page.getByLabel("Title", { exact: true }).fill(threadTitle);
    await page.getByLabel("Message", { exact: true }).fill("Opening post.");
    await page.getByRole("button", { name: "Post thread" }).click();

    await expect(page).toHaveURL(/\/threads\/[^/]+$/);
    await expect(
      page.getByRole("heading", { level: 1, name: threadTitle }),
    ).toBeVisible();
  });

  await test.step("post a reply", async () => {
    await page.getByRole("textbox", { name: "Write a reply" }).fill(replyBody);
    await page.getByRole("button", { name: "Post reply" }).click();

    await expect(page.getByText(replyBody)).toBeVisible();
  });

  await test.step("edit the reply", async () => {
    const reply = page.getByRole("listitem").filter({ hasText: replyBody });
    await reply.getByRole("button", { name: "Edit", exact: true }).click();
    await page
      .getByRole("textbox", { name: "Edit reply" })
      .fill(updatedReplyBody);
    await page.getByRole("button", { name: "Save", exact: true }).click();

    await expect(page.getByText(updatedReplyBody)).toBeVisible();
    await expect(page.getByText(replyBody, { exact: true })).toHaveCount(0);
  });

  await test.step("delete the reply", async () => {
    const reply = page
      .getByRole("listitem")
      .filter({ hasText: updatedReplyBody });
    await reply.getByRole("button", { name: "Delete", exact: true }).click();
    await page
      .getByRole("alertdialog")
      .getByRole("button", { name: "Delete", exact: true })
      .click();

    await expect(page.getByText(updatedReplyBody)).toHaveCount(0);
  });

  await test.step("edit the thread title", async () => {
    await page.getByRole("button", { name: "Edit", exact: true }).click();
    await page.getByLabel("Title", { exact: true }).fill(updatedThreadTitle);
    await page.getByRole("button", { name: "Save changes" }).click();

    await expect(
      page.getByRole("heading", { level: 1, name: updatedThreadTitle }),
    ).toBeVisible();
  });

  await test.step("delete the thread", async () => {
    await page.getByRole("button", { name: "Delete", exact: true }).click();
    await page
      .getByRole("alertdialog")
      .getByRole("button", { name: "Delete", exact: true })
      .click();

    await expect(page).toHaveURL(new RegExp(`${channelPath}$`));
    await expect(
      page.getByRole("link", { name: updatedThreadTitle }),
    ).toHaveCount(0);
  });

  await test.step("delete the channel", async () => {
    await page.getByRole("button", { name: "Delete", exact: true }).click();
    await page
      .getByRole("alertdialog")
      .getByRole("button", { name: "Delete", exact: true })
      .click();

    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(page.getByRole("link", { name: channelName })).toHaveCount(0);
  });
});
