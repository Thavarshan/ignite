import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SetPasswordPage from "@/pages/set-password";
import { apiUrl, errorBody } from "../../support/api";
import { server } from "../../support/server";
import { readBody, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/set-password",
    asPath: "/set-password?token=link-token",
    isReady: true,
    query: { token: "link-token" },
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

beforeEach(() => {
  mocks.router.query = { token: "link-token" };
  mocks.router.push.mockClear();
});

describe("set password page", () => {
  it("starts with a generated password in the field", () => {
    renderPage(<SetPasswordPage />);

    const field = screen.getByLabelText<HTMLInputElement>("Password");
    expect(field.value).toHaveLength(20);
  });

  it("sets the password with the token, then sends the user to sign in", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/password/setup"), async ({ request }) => {
        body = await readBody(request);
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<SetPasswordPage />);

    await userEvent.click(
      screen.getByRole("button", { name: "Generate password" }),
    );
    const chosen = screen.getByLabelText<HTMLInputElement>("Password").value;
    await userEvent.click(screen.getByRole("button", { name: "Set password" }));

    expect(
      await screen.findByText(/Sign in with your new password/),
    ).toBeVisible();
    expect(body).toEqual({ token: "link-token", password: chosen });
    await waitFor(() => {
      expect(mocks.router.push).toHaveBeenCalledWith("/login");
    });
  });

  it("refuses a password shorter than eight characters without calling the API", async () => {
    const hits = vi.fn();
    server.use(
      http.post(apiUrl("/v1/password/setup"), () => {
        hits();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<SetPasswordPage />);

    await userEvent.clear(screen.getByLabelText("Password"));
    await userEvent.type(screen.getByLabelText("Password"), "short");
    await userEvent.click(screen.getByRole("button", { name: "Set password" }));

    expect(
      await screen.findByText("Password must be at least 8 characters."),
    ).toBeInTheDocument();
    expect(hits).not.toHaveBeenCalled();
  });

  it("explains that an invitation link has expired or was already used", async () => {
    server.use(
      http.post(apiUrl("/v1/password/setup"), () =>
        HttpResponse.json(
          errorBody(
            "invalid_setup_token",
            "This password link is invalid or has expired.",
          ),
          { status: 422 },
        ),
      ),
    );
    renderPage(<SetPasswordPage />);

    await userEvent.click(screen.getByRole("button", { name: "Set password" }));

    expect(
      await screen.findByText("This password link is invalid or has expired."),
    ).toBeInTheDocument();
    expect(mocks.router.push).not.toHaveBeenCalled();
  });

  it("sends an empty token when the link has none", async () => {
    mocks.router.query = { token: "" };
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/password/setup"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(
          errorBody(
            "invalid_setup_token",
            "This password link is invalid or has expired.",
          ),
          { status: 422 },
        );
      }),
    );
    renderPage(<SetPasswordPage />);

    await userEvent.click(screen.getByRole("button", { name: "Set password" }));

    await screen.findByText("This password link is invalid or has expired.");
    expect(body).toMatchObject({ token: "" });
  });
});
