import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ResetPasswordPage from "@/pages/reset-password";
import { apiUrl, jsonHandler } from "../../support/api";
import { server } from "../../support/server";
import { renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => {
  const query: Record<string, string> = {};
  return {
    router: {
      pathname: "/reset-password",
      asPath: "/reset-password?token=reset-token",
      isReady: true,
      query,
      push: vi.fn(() => Promise.resolve(true)),
      replace: vi.fn(() => Promise.resolve(true)),
    },
  };
});

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

describe("reset password page", () => {
  beforeEach(() => {
    mocks.router.query = { token: "reset-token" };
    mocks.router.replace.mockClear();
  });

  it("submits the token and matching new password", async () => {
    server.use(jsonHandler("post", "/v1/password/reset", undefined, 204));
    renderPage(<ResetPasswordPage />);

    await userEvent.type(
      await screen.findByLabelText("New password"),
      "new-password-123",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "new-password-123",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Reset password" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/login");
    });
  });

  it("reports a password confirmation mismatch without sending", async () => {
    const attempts = vi.fn();
    server.use(
      http.post(apiUrl("/v1/password/reset"), () => {
        attempts();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<ResetPasswordPage />);

    await userEvent.type(
      await screen.findByLabelText("New password"),
      "new-password-123",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "different-password",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Reset password" }),
    );

    expect(await screen.findByText("Passwords do not match.")).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("explains when the reset link has no token", async () => {
    mocks.router.query = {};
    renderPage(<ResetPasswordPage />);

    expect(
      await screen.findByText(
        "This password reset link is invalid or has expired.",
      ),
    ).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Request a new reset link" }),
    ).toHaveAttribute("href", "/forgot-password");
  });
});
