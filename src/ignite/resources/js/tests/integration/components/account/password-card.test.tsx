import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { PasswordCard } from "@/components/account/password-card";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn } from "../../../support/session";
import { renderSignedIn } from "./await-session";

const user = makeUser();
const userPath = `/v1/users/${user.username}`;

async function fillPasswords(newPassword: string, confirmPassword: string) {
  await userEvent.type(screen.getByLabelText("New password"), newPassword);
  await userEvent.type(
    screen.getByLabelText("Confirm new password"),
    confirmPassword,
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Update password" }),
  );
}

describe("PasswordCard", () => {
  it("asks for a new password before sending anything", async () => {
    let updates = 0;
    server.use(
      ...signIn({ user }),
      http.put(apiUrl(userPath), () => {
        updates += 1;
        return HttpResponse.json(user);
      }),
    );
    renderSignedIn(<PasswordCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Update password" }),
    );

    expect(
      await screen.findByText("New password is required."),
    ).toBeInTheDocument();
    expect(screen.getByText("Confirm your new password.")).toBeInTheDocument();
    expect(screen.getByLabelText("New password")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    expect(updates).toBe(0);
  });

  it("rejects short passwords and mismatched confirmations", async () => {
    let updates = 0;
    server.use(
      ...signIn({ user }),
      http.put(apiUrl(userPath), () => {
        updates += 1;
        return HttpResponse.json(user);
      }),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords("short", "short");
    expect(
      await screen.findByText("New password must be at least 8 characters."),
    ).toBeInTheDocument();

    await userEvent.clear(screen.getByLabelText("New password"));
    await userEvent.clear(screen.getByLabelText("Confirm new password"));
    await fillPasswords("correct-horse-1", "correct-horse-2");

    expect(
      await screen.findByText("Passwords do not match."),
    ).toBeInTheDocument();
    expect(updates).toBe(0);
  });

  it("updates the password, signs in again, and clears the form", async () => {
    const newPassword = "correct-horse-1";
    let updateBody: unknown;
    let loginBody: unknown;
    server.use(
      ...signIn({ user }),
      http.put(apiUrl(userPath), async ({ request }) => {
        updateBody = await request.json();
        return HttpResponse.json(user);
      }),
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        loginBody = await request.json();
        return HttpResponse.json({
          token: "rotated-token",
          token_type: "bearer",
          expires_in: 3600,
          user,
        });
      }),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords(newPassword, newPassword);

    expect(
      await screen.findByText(
        "Password updated. Other sessions have been signed out.",
      ),
    ).toBeInTheDocument();
    expect(updateBody).toEqual({ password: newPassword });
    expect(loginBody).toEqual({ email: user.email, password: newPassword });
    expect(window.localStorage.getItem("ignite.token")).toBe("rotated-token");
    expect(screen.getByLabelText("New password")).toHaveValue("");
    expect(screen.getByLabelText("Confirm new password")).toHaveValue("");
  });

  it("shows field errors returned by the API under the password field", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "put",
        userPath,
        errorBody("validation_error", "Invalid.", {
          password: ["Password is too common."],
        }),
        422,
      ),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords("password123", "password123");

    expect(
      await screen.findByText("Password is too common."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("New password")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });

  it("shows the API message when the error has no usable field", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "put",
        userPath,
        errorBody("server_error", "The server is busy.", {
          name: ["Name is wrong."],
        }),
        500,
      ),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords("correct-horse-1", "correct-horse-1");

    expect(await screen.findByText("The server is busy.")).toBeInTheDocument();
    expect(
      screen.queryByText(
        "Password updated. Other sessions have been signed out.",
      ),
    ).not.toBeInTheDocument();
  });

  it("shows the error when signing in again fails and signs the user out", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler("put", userPath, user),
      jsonHandler(
        "post",
        "/v1/login",
        errorBody("invalid_credentials", "Your session could not be renewed."),
        401,
      ),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords("correct-horse-1", "correct-horse-1");

    expect(
      await screen.findByText("Your session could not be renewed."),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(window.localStorage.getItem("ignite.token")).toBeNull();
    });
  });

  it("disables the form while the password is being updated", async () => {
    let release!: () => void;
    const finished = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      ...signIn({ user }),
      http.put(apiUrl(userPath), async () => {
        await finished;
        return HttpResponse.json(user);
      }),
      jsonHandler("post", "/v1/login", {
        token: "rotated-token",
        token_type: "bearer",
        expires_in: 3600,
        user,
      }),
    );
    renderSignedIn(<PasswordCard />);
    await screen.findByRole("button", { name: "Update password" });

    await fillPasswords("correct-horse-1", "correct-horse-1");

    expect(
      await screen.findByRole("button", { name: "Updating..." }),
    ).toBeDisabled();
    expect(screen.getByLabelText("New password")).toBeDisabled();
    expect(screen.getByLabelText("Confirm new password")).toBeDisabled();

    release();
    expect(
      await screen.findByText(
        "Password updated. Other sessions have been signed out.",
      ),
    ).toBeInTheDocument();
  });
});
