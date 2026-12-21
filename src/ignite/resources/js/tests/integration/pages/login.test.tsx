import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import LoginPage from "@/pages/login";
import { apiUrl, errorBody, jsonHandler } from "../../support/api";
import { makeUser } from "../../support/fixtures";
import { server } from "../../support/server";
import { signIn } from "../../support/session";
import { gate, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/login",
    asPath: "/login",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const tokenResponse = {
  token: "fresh-token",
  token_type: "bearer",
  expires_in: 3600,
  user: makeUser(),
};

async function fillAndSubmit(email: string, password: string) {
  const submit = await screen.findByRole("button", { name: /sign in/i });
  if (email) {
    await userEvent.type(screen.getByLabelText(/email/i), email);
  }
  if (password) {
    await userEvent.type(screen.getByLabelText(/password/i), password);
  }
  await userEvent.click(submit);
}

describe("login page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/login";
    mocks.router.isReady = true;
    mocks.router.query = {};
    mocks.router.replace.mockClear();
  });

  it("signs the user in and sends them to the dashboard", async () => {
    server.use(
      http.post(apiUrl("/v1/login"), () => HttpResponse.json(tokenResponse)),
    );
    renderPage(<LoginPage />);

    await userEvent.type(
      await screen.findByLabelText(/email/i),
      "ada@example.com",
    );
    await userEvent.type(screen.getByLabelText(/password/i), "password123");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
    expect(window.localStorage.getItem("ignite.token")).toBe("fresh-token");
  });

  it("sends the trimmed email and the password in the request", async () => {
    const bodies: unknown[] = [];
    server.use(
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json(tokenResponse);
      }),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("  ada@example.com  ", "password123");

    await waitFor(() => {
      expect(bodies).toEqual([
        { email: "ada@example.com", password: "password123" },
      ]);
    });
  });

  it("shows the sign-in form under the document title", async () => {
    const page = renderPage(<LoginPage />);

    expect(
      await screen.findByRole("button", { name: "Sign in" }),
    ).toBeEnabled();
    expect(screen.getByRole("heading", { name: "Welcome back" })).toBeVisible();
    await waitFor(() => {
      expect(page.title()).toBe("Sign in · Ignite");
    });
  });

  it("reports a missing email and password without calling the API", async () => {
    const attempts = vi.fn();
    server.use(
      http.post(apiUrl("/v1/login"), () => {
        attempts();
        return HttpResponse.json(tokenResponse);
      }),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("", "");

    expect(await screen.findByText("Email is required.")).toBeVisible();
    expect(screen.getByText("Password is required.")).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("reports a malformed email address", async () => {
    const attempts = vi.fn();
    server.use(
      http.post(apiUrl("/v1/login"), () => {
        attempts();
        return HttpResponse.json(tokenResponse);
      }),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("not-an-email", "password123");

    expect(
      await screen.findByText("Enter a valid email address."),
    ).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("shows a field error returned by the API next to the email field", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/login",
        errorBody("validation_error", "Check your details.", {
          email: ["No account uses that email."],
        }),
        422,
      ),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("ada@example.com", "password123");

    expect(
      await screen.findByText("No account uses that email."),
    ).toBeVisible();
    expect(screen.getByLabelText(/email/i)).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("shows the form-level message for rejected credentials", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/login",
        errorBody("invalid_credentials", "Invalid email or password."),
        401,
      ),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("ada@example.com", "wrong-password");

    expect(await screen.findByText("Invalid email or password.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeEnabled();
  });

  it("disables the form while the sign-in request is in flight", async () => {
    const hold = gate();
    server.use(
      http.post(apiUrl("/v1/login"), async () => {
        await hold.promise;
        return HttpResponse.json(tokenResponse);
      }),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("ada@example.com", "password123");

    expect(
      await screen.findByRole("button", { name: "Signing in..." }),
    ).toBeDisabled();
    expect(screen.getByLabelText(/email/i)).toBeDisabled();
    expect(screen.getByLabelText(/password/i)).toBeDisabled();

    hold.release();
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });

  it("returns to the next page after sign in", async () => {
    mocks.router.query = { next: "/channels/general" };
    server.use(
      http.post(apiUrl("/v1/login"), () => HttpResponse.json(tokenResponse)),
    );
    renderPage(<LoginPage />);

    await fillAndSubmit("ada@example.com", "password123");

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/channels/general");
    });
  });

  it("carries the next page to the register link", async () => {
    mocks.router.query = { next: "/channels/general" };
    renderPage(<LoginPage />);

    expect(
      await screen.findByRole("link", { name: "Create one" }),
    ).toHaveAttribute("href", "/register?next=%2Fchannels%2Fgeneral");
  });

  it("ignores an unsafe next parameter", async () => {
    mocks.router.query = { next: "//evil.example" };
    renderPage(<LoginPage />);

    expect(
      await screen.findByRole("link", { name: "Create one" }),
    ).toHaveAttribute("href", "/register");
    server.use(
      http.post(apiUrl("/v1/login"), () => HttpResponse.json(tokenResponse)),
    );
    await fillAndSubmit("ada@example.com", "password123");
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });

  it("sends a signed-in visitor straight to the dashboard", async () => {
    server.use(...signIn());
    renderPage(<LoginPage />);

    expect(screen.getByText("Checking your session...")).toBeInTheDocument();
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });

  it("sends a signed-in visitor to their requested page", async () => {
    mocks.router.query = { next: "/workflows" };
    server.use(...signIn());
    renderPage(<LoginPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/workflows");
    });
  });

  it("keeps the loader while the router is not ready", async () => {
    mocks.router.isReady = false;
    server.use(...signIn());
    renderPage(<LoginPage />);

    expect(await screen.findByText("Checking your session...")).toBeVisible();
    await waitFor(() => {
      expect(mocks.router.replace).not.toHaveBeenCalled();
    });
  });
});
