import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ForgotPasswordPage from "@/pages/forgot-password";
import { apiUrl } from "../../support/api";
import { server } from "../../support/server";
import { renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/forgot-password",
    asPath: "/forgot-password",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

describe("forgot password page", () => {
  beforeEach(() => {
    mocks.router.isReady = true;
    mocks.router.query = {};
    mocks.router.replace.mockClear();
  });

  it("requests a reset and shows the same generic confirmation", async () => {
    const bodies: unknown[] = [];
    server.use(
      http.post(apiUrl("/v1/password/forgot"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json(
          {
            message:
              "If an account exists for that email, password reset instructions will be sent.",
          },
          { status: 202 },
        );
      }),
    );
    renderPage(<ForgotPasswordPage />);

    await userEvent.type(
      await screen.findByLabelText("Email"),
      " ada@example.com ",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Send reset link" }),
    );

    expect(
      await screen.findByRole("status"),
    ).toHaveTextContent(
      "If an account exists for that email, password reset instructions will be sent.",
    );
    expect(bodies).toEqual([{ email: "ada@example.com" }]);
  });

  it("validates the email before sending a reset request", async () => {
    const attempts = vi.fn();
    server.use(
      http.post(apiUrl("/v1/password/forgot"), () => {
        attempts();
        return HttpResponse.json({}, { status: 202 });
      }),
    );
    renderPage(<ForgotPasswordPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Send reset link" }),
    );

    expect(await screen.findByText("Email is required.")).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("provides a link back to sign in", async () => {
    renderPage(<ForgotPasswordPage />);

    expect(
      await screen.findByRole("link", { name: "Sign in" }),
    ).toHaveAttribute("href", "/login");
    await waitFor(() => {
      expect(document.title).toBe("Forgot password · Ignite");
    });
  });
});
