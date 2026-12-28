import { defineConfig, devices } from "@playwright/test";

const API_URL = "http://127.0.0.1:8000";
const WEB_URL = "http://127.0.0.1:3000";
const CI = Boolean(process.env.CI);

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
      command: "uv run ignite serve --host 127.0.0.1 --port 8000",
      url: `${API_URL}/up`,
      reuseExistingServer: !CI,
      timeout: 120_000,
      env: {
        HTTP_THROTTLE_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_LOGIN_ACCOUNT_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_WRITES_MAX_ATTEMPTS: "1000",
        HTTP_THROTTLE_INVITATIONS_MAX_ATTEMPTS: "1000",
        AUTH_REGISTRATION: "open",
        APP_WEB_URL: WEB_URL,
        MAIL_MAILER: "log",
        LOG_JSON: "true",
      },
    },
    {
      command: "npm run build && npm run start -- --host 127.0.0.1 --port 3000",
      url: `${WEB_URL}/login`,
      reuseExistingServer: !CI,
      timeout: 300_000,
      env: { VITE_API_URL: API_URL },
    },
  ],
});
