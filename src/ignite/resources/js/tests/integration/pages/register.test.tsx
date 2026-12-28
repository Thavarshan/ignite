import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RegisterPage from "@/pages/register";
import { apiUrl, errorBody, jsonHandler } from "../../support/api";
import { makeUser } from "../../support/fixtures";
import { server } from "../../support/server";
import { signIn } from "../../support/session";
import { gate, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/register",
    asPath: "/register",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const registered = {
  token: "new-token",
  token_type: "bearer",
  expires_in: 3600,
  user: makeUser({ name: "Grace Hopper" }),
};

interface FormValues {
  name?: string;
  email?: string;
  password?: string;
  confirm?: string;
}

async function fill({ name, email, password, confirm }: FormValues) {
  if (name) {
    await userEvent.type(await screen.findByLabelText("Name"), name);
  }
  if (email) {
    await userEvent.type(await screen.findByLabelText(/email/i), email);
  }
  if (password) {
    await userEvent.type(screen.getByLabelText("Password"), password);
  }
  if (confirm) {
    await userEvent.type(screen.getByLabelText("Confirm password"), confirm);
  }
  const submitButton = await screen.findByRole("button", {
    name: "Create account",
  });
  const form = submitButton.closest("form");
  if (!form) {
    throw new Error("Registration submit button is not inside a form.");
  }
  fireEvent.submit(form);
}

const valid: FormValues = {
  name: "Grace Hopper",
  email: "grace@example.com",
  password: "compiler-1",
  confirm: "compiler-1",
};

describe("register page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/register";
    mocks.router.isReady = true;
    mocks.router.query = {};
    mocks.router.replace.mockClear();
  });

  it("creates the account, signs in, and sends the user to the dashboard", async () => {
    server.use(
      http.post(apiUrl("/v1/register"), () => HttpResponse.json(registered)),
    );
    renderPage(<RegisterPage />);

    await fill(valid);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
    expect(window.localStorage.getItem("ignite.token")).toBe("new-token");
  });

  it("sends the trimmed name and email with the password", async () => {
    const bodies: unknown[] = [];
    server.use(
      http.post(apiUrl("/v1/register"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json(registered);
      }),
    );
    renderPage(<RegisterPage />);

    await fill({
      ...valid,
      name: "  Grace Hopper  ",
      email: "  grace@example.com ",
    });

    await waitFor(() => {
      expect(bodies).toEqual([
        {
          name: "Grace Hopper",
          email: "grace@example.com",
          password: "compiler-1",
        },
      ]);
    });
  });

  it("shows the registration form under the document title", async () => {
    const page = renderPage(<RegisterPage />);

    expect(
      await screen.findByRole("heading", { name: "Create your account" }),
    ).toBeVisible();
    expect(screen.getByText("Use at least 8 characters.")).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("Create account · Ignite");
    });
  });

  it("reports every missing field without calling the API", async () => {
    const attempts = vi.fn();
    server.use(
      http.post(apiUrl("/v1/register"), () => {
        attempts();
        return HttpResponse.json(registered);
      }),
    );
    renderPage(<RegisterPage />);

    await fill({ name: "", email: "", password: "", confirm: "" });

    expect(await screen.findByText("Name is required.")).toBeVisible();
    expect(screen.getByText("Email is required.")).toBeVisible();
    expect(screen.getByText("Password is required.")).toBeVisible();
    expect(screen.getByText("Confirm your password.")).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("reports an over-long name", async () => {
    renderPage(<RegisterPage />);

    await fill({ ...valid, name: "x".repeat(256) });

    expect(
      await screen.findByText("Name must be at most 255 characters."),
    ).toBeVisible();
  });

  it("reports a malformed email address", async () => {
    renderPage(<RegisterPage />);

    await fill({ ...valid, email: "grace@" });

    expect(
      await screen.findByText("Enter a valid email address."),
    ).toBeVisible();
  });

  it("requires at least eight characters for the password", async () => {
    renderPage(<RegisterPage />);

    await fill({ ...valid, password: "short", confirm: "short" });

    expect(
      await screen.findByText("Password must be at least 8 characters."),
    ).toBeVisible();
  });

  it("reports a password that does not match the confirmation", async () => {
    renderPage(<RegisterPage />);

    await fill({ ...valid, confirm: "compiler-2" });

    expect(await screen.findByText("Passwords do not match.")).toBeVisible();
  });

  it("shows a duplicate email as an error on the email field", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/register",
        errorBody(
          "email_already_registered",
          "An account already uses that email.",
        ),
        409,
      ),
    );
    renderPage(<RegisterPage />);

    await fill(valid);

    expect(
      await screen.findByText("An account already uses that email."),
    ).toBeVisible();
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("shows a form-level message for other registration failures", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/register",
        errorBody("server_error", "Try later."),
        500,
      ),
    );
    renderPage(<RegisterPage />);

    await fill(valid);

    expect(await screen.findByText("Try later.")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Create account" }),
    ).toBeEnabled();
  });

  it("disables the form while the request is in flight", async () => {
    const hold = gate();
    server.use(
      http.post(apiUrl("/v1/register"), async () => {
        await hold.promise;
        return HttpResponse.json(registered);
      }),
    );
    renderPage(<RegisterPage />);

    await fill(valid);

    expect(
      await screen.findByRole("button", { name: "Creating account..." }),
    ).toBeDisabled();
    expect(screen.getByLabelText("Name")).toBeDisabled();

    hold.release();
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });

  it("returns to the next page after registering", async () => {
    mocks.router.query = { next: "/channels/general" };
    server.use(
      http.post(apiUrl("/v1/register"), () => HttpResponse.json(registered)),
    );
    renderPage(<RegisterPage />);

    await fill(valid);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/channels/general");
    });
  });

  it("carries the next page to the sign-in link", async () => {
    mocks.router.query = { next: "/workflows" };
    renderPage(<RegisterPage />);

    expect(
      await screen.findByRole("link", { name: "Sign in" }),
    ).toHaveAttribute("href", "/login?next=%2Fworkflows");
  });

  it("sends a signed-in visitor straight to the dashboard", async () => {
    server.use(...signIn());
    renderPage(<RegisterPage />);

    expect(screen.getByText("Checking your session...")).toBeInTheDocument();
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });
});
