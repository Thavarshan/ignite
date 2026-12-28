import { defineConfig, devices } from "@playwright/test";

const API_PORT = process.env.E2E_API_PORT ?? "18000";
const WEB_PORT = process.env.E2E_WEB_PORT ?? "13000";
const API_URL = process.env.E2E_API_URL ?? `http://127.0.0.1:${API_PORT}`;
const WEB_URL = process.env.E2E_WEB_URL ?? `http://127.0.0.1:${WEB_PORT}`;
const CI = Boolean(process.env.CI);
const rawReuse = process.env.PLAYWRIGHT_REUSE_SERVER?.trim().toLowerCase();
const REUSE_SERVER = rawReuse === "true" || rawReuse === "1";

process.env.E2E_API_URL = API_URL;
process.env.E2E_WEB_URL = WEB_URL;

export default defineConfig({
  testDir: "src/ignite/resources/js/tests/e2e",
  fullyParallel: false,
  workers: 1,
  forbidOnly: CI,
  retries: 0,
  reporter: [
    ["list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
  ],
  outputDir: "test-results",
  use: {
    baseURL: WEB_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      testIgnore: "**/mobile.spec.ts",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "mobile-chromium",
      testMatch: "**/mobile.spec.ts",
      use: {
        browserName: "chromium",
        viewport: { width: 390, height: 844 },
        deviceScaleFactor: 2,
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
  webServer: [
    {
      command: `uv run ignite serve --host 127.0.0.1 --port ${API_PORT}`,
      url: `${API_URL}/up`,
      reuseExistingServer: REUSE_SERVER,
      timeout: 120_000,
      env: {
        DB_DATABASE: process.env.E2E_DB ?? "ignite_e2e",
        E2E_API_URL: API_URL,
        HTTP_THROTTLE_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_LOGIN_ACCOUNT_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_WRITES_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_INVITATIONS_MAX_ATTEMPTS: "1000",
        CORS_ALLOW_ORIGINS: WEB_URL,
        AUTH_REGISTRATION: "open",
        APP_WEB_URL: WEB_URL,
        MAIL_MAILER: "log",
        LOG_JSON: "true",
      },
    },
    {
      command: `npm run build && npm run start -- --host 127.0.0.1 --port ${WEB_PORT}`,
      url: `${WEB_URL}/login`,
      reuseExistingServer: REUSE_SERVER,
      timeout: 300_000,
      env: { VITE_API_URL: API_URL },
    },
  ],
});
