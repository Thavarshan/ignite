import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AccountPage from "@/pages/account";
import { apiUrl, errorBody, jsonHandler } from "../../support/api";
import { makeUser } from "../../support/fixtures";
import { server } from "../../support/server";
import { signIn } from "../../support/session";
import { gate, readBody, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/account",
    asPath: "/account",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const ada = makeUser({
  name: "Ada Lovelace",
  username: "ada-lovelace",
  email: "ada@example.com",
});

function userPath() {
  return apiUrl(`/v1/users/${ada.username}`);
}

async function expectSignedInPage() {
  expect(await screen.findByRole("heading", { name: "Account" })).toBeVisible();
}

describe("account page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/account";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in and returns them to the account page", async () => {
    renderPage(<AccountPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/account" },
      });
    });
  });

  it("shows the signed-in user's details in the settings forms", async () => {
    server.use(...signIn({ user: ada }));
    const page = renderPage(<AccountPage />);

    await expectSignedInPage();
    expect(screen.getByLabelText("Name")).toHaveValue("Ada Lovelace");
    expect(screen.getByLabelText("Email")).toHaveValue("ada@example.com");
    expect(
      screen.getByRole("button", { name: "Update password" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Delete account" }),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("Account · Ignite");
    });
  });

  it("does not show a role summary when the user has no roles", async () => {
    server.use(...signIn({ user: ada, roles: [], permissions: [] }));
    renderPage(<AccountPage />);

    await expectSignedInPage();
    expect(screen.queryByText("user", { exact: true })).not.toBeInTheDocument();
  });

  it("saves the trimmed name and email and confirms the change", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeUser({
            name: "Ada King",
            email: "ada.king@example.com",
          }),
        );
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "  Ada King ");
    await userEvent.clear(screen.getByLabelText("Email"));
    await userEvent.type(
      screen.getByLabelText("Email"),
      "ada.king@example.com ",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(await screen.findByText("Profile updated.")).toBeVisible();
    expect(bodies).toEqual([
      { name: "Ada King", email: "ada.king@example.com" },
    ]);
    expect(screen.getByLabelText("Name")).toHaveValue("Ada King");
  });

  it("shows the saving state while the profile request is in flight", async () => {
    const hold = gate();
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), async () => {
        await hold.promise;
        return HttpResponse.json(ada);
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(
      await screen.findByRole("button", { name: "Saving..." }),
    ).toBeDisabled();
    hold.release();
    expect(await screen.findByText("Profile updated.")).toBeVisible();
  });

  it("validates the profile fields before saving", async () => {
    const attempts = vi.fn();
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), () => {
        attempts();
        return HttpResponse.json(ada);
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.clear(screen.getByLabelText("Email"));
    await userEvent.type(screen.getByLabelText("Email"), "not-an-email");
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(await screen.findByText("Name is required.")).toBeVisible();
    expect(screen.getByText("Enter a valid email address.")).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("shows field errors returned by the API on the profile form", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "put",
        `/v1/users/${ada.username}`,
        errorBody("validation_error", "Check the highlighted fields.", {
          email: ["That email is already in use."],
        }),
        422,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(
      await screen.findByText("That email is already in use."),
    ).toBeVisible();
    expect(screen.queryByText("Profile updated.")).not.toBeInTheDocument();
  });

  it("shows the API message when the profile cannot be saved", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "put",
        `/v1/users/${ada.username}`,
        errorBody("server_error", "The profile service is unavailable."),
        500,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(
      await screen.findByText("The profile service is unavailable."),
    ).toBeVisible();
  });

  it("checks the new password is long enough and matches its confirmation", async () => {
    const attempts = vi.fn();
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), () => {
        attempts();
        return HttpResponse.json(ada);
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(screen.getByLabelText("New password"), "short");
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "other",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(
      await screen.findByText("New password must be at least 8 characters."),
    ).toBeVisible();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("asks for the confirmation and reports when it does not match", async () => {
    server.use(...signIn({ user: ada }));
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(
      screen.getByLabelText("New password"),
      "long-enough-1",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(await screen.findByText("Confirm your new password.")).toBeVisible();

    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "long-enough-2",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(await screen.findByText("Passwords do not match.")).toBeVisible();
  });

  it("updates the password, signs in again with it, and confirms", async () => {
    const bodies: unknown[] = [];
    const logins: unknown[] = [];
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(ada);
      }),
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        logins.push(await readBody(request));
        return HttpResponse.json({
          token: "rotated-token",
          token_type: "bearer",
          expires_in: 3600,
          user: ada,
        });
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(
      screen.getByLabelText("New password"),
      "fresh-password-1",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "fresh-password-1",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(
      await screen.findByText(
        "Password updated. Other sessions have been signed out.",
      ),
    ).toBeVisible();
    expect(bodies).toEqual([{ password: "fresh-password-1" }]);
    expect(logins).toEqual([
      { email: "ada@example.com", password: "fresh-password-1" },
    ]);
    expect(window.localStorage.getItem("ignite.token")).toBe("rotated-token");
    expect(screen.getByLabelText("New password")).toHaveValue("");
    expect(screen.getByLabelText("Confirm new password")).toHaveValue("");
  });

  it("shows a password error returned by the API on the password field", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "put",
        `/v1/users/${ada.username}`,
        errorBody("validation_error", "Choose a stronger password.", {
          password: ["That password appears in a data breach."],
        }),
        422,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(
      screen.getByLabelText("New password"),
      "password-1234",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "password-1234",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(
      await screen.findByText("That password appears in a data breach."),
    ).toBeVisible();
  });

  it("shows the API message when the password cannot be changed", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "put",
        `/v1/users/${ada.username}`,
        errorBody("server_error", "Password change is paused."),
        500,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(
      screen.getByLabelText("New password"),
      "password-1234",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "password-1234",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    expect(await screen.findByText("Password change is paused.")).toBeVisible();
  });

  it("signs the user out when the new password cannot be used to sign in", async () => {
    server.use(
      ...signIn({ user: ada }),
      http.put(userPath(), () => HttpResponse.json(ada)),
      jsonHandler(
        "post",
        "/v1/login",
        errorBody("invalid_credentials", "Invalid email or password."),
        401,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.type(
      screen.getByLabelText("New password"),
      "password-1234",
    );
    await userEvent.type(
      screen.getByLabelText("Confirm new password"),
      "password-1234",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Update password" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/account" },
      });
    });
    expect(window.localStorage.getItem("ignite.token")).toBeNull();
  });

  it("deletes the account after a second confirmation and sends the user to sign in", async () => {
    const deletes = vi.fn();
    server.use(
      ...signIn({ user: ada }),
      http.delete(userPath(), () => {
        deletes();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(
      screen.getByRole("button", { name: "Delete account" }),
    );
    expect(
      screen.getByText(
        "This permanently deletes your account and revokes all tokens. This action cannot be undone.",
      ),
    ).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/account" },
      });
    });
    expect(deletes).toHaveBeenCalledTimes(1);
    expect(window.localStorage.getItem("ignite.token")).toBeNull();
  });

  it("keeps the account when the deletion is cancelled", async () => {
    const deletes = vi.fn();
    server.use(
      ...signIn({ user: ada }),
      http.delete(userPath(), () => {
        deletes();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(
      screen.getByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

    expect(
      await screen.findByRole("button", { name: "Delete account" }),
    ).toBeInTheDocument();
    expect(deletes).not.toHaveBeenCalled();
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("shows the API message when the account cannot be deleted", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "delete",
        `/v1/users/${ada.username}`,
        errorBody("server_error", "Deletion is temporarily disabled."),
        500,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(
      screen.getByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    expect(
      await screen.findByText("Deletion is temporarily disabled."),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Delete account permanently" }),
    ).toBeEnabled();
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("falls back to a generic message when deletion fails without a reason", async () => {
    server.use(
      ...signIn({ user: ada }),
      jsonHandler(
        "delete",
        `/v1/users/${ada.username}`,
        errorBody("validation_error", "Invalid.", {
          password: ["Confirm with your password."],
        }),
        422,
      ),
    );
    renderPage(<AccountPage />);
    await expectSignedInPage();

    await userEvent.click(
      screen.getByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    expect(
      await screen.findByText("Unable to delete your account. Try again."),
    ).toBeVisible();
  });
});
