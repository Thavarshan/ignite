import { expect, test } from "@playwright/test";

test("pages are served with security headers and the CSP does not break them", async ({
  page,
}) => {
  const violations: string[] = [];
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) {
      violations.push(message.text());
    }
  });

  const response = await page.goto("/login");
  const headers = response?.headers() ?? {};

  expect(headers["content-security-policy"]).toContain(
    "frame-ancestors 'none'",
  );
  expect(headers["x-content-type-options"]).toBe("nosniff");
  expect(headers["x-frame-options"]).toBe("DENY");
  expect(headers["referrer-policy"]).toBeDefined();
  await expect(page.getByRole("button", { name: /sign in/i })).toBeVisible();
  expect(violations).toEqual([]);
});
