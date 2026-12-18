import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { DeleteAccountCard } from "@/components/account/delete-account-card";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, TOKEN } from "../../../support/session";
import { renderSignedIn } from "./await-session";

const user = makeUser();
const deletePath = apiUrl(`/v1/users/${user.username}`);

describe("DeleteAccountCard", () => {
  it("deletes the account after confirmation and signs out", async () => {
    const authorizations: (string | null)[] = [];
    server.use(
      ...signIn({ user }),
      http.delete(deletePath, ({ request }) => {
        authorizations.push(request.headers.get("Authorization"));
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderSignedIn(<DeleteAccountCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete account" }),
    );
    expect(
      screen.getByText(/this action cannot be undone/i),
    ).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    await waitFor(() => {
      expect(window.localStorage.getItem("ignite.token")).toBeNull();
    });
    expect(authorizations).toEqual([`Bearer ${TOKEN}`]);
  });

  it("keeps the account when the user cancels the confirmation", async () => {
    let deleteRequests = 0;
    server.use(
      ...signIn({ user }),
      http.delete(deletePath, () => {
        deleteRequests += 1;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderSignedIn(<DeleteAccountCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

    expect(
      screen.queryByRole("button", { name: "Delete account permanently" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Delete account" }),
    ).toBeInTheDocument();
    expect(deleteRequests).toBe(0);
  });

  it("shows the API error and lets the user try again", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "delete",
        `/v1/users/${user.username}`,
        errorBody("server_error", "The server is busy. Try later."),
        500,
      ),
    );
    renderSignedIn(<DeleteAccountCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    expect(
      await screen.findByText("The server is busy. Try later."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Delete account permanently" }),
    ).toBeEnabled();
    expect(window.localStorage.getItem("ignite.token")).toBe(TOKEN);

    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(
      screen.queryByText("The server is busy. Try later."),
    ).not.toBeInTheDocument();
  });

  it("shows a fallback message when the API only returns field errors", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "delete",
        `/v1/users/${user.username}`,
        errorBody("invalid", "Invalid.", {
          password: ["Password is required."],
        }),
        422,
      ),
    );
    renderSignedIn(<DeleteAccountCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    expect(
      await screen.findByText("Unable to delete your account. Try again."),
    ).toBeInTheDocument();
  });

  it("disables the actions while the deletion is in progress", async () => {
    let release!: () => void;
    const finished = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      ...signIn({ user }),
      http.delete(deletePath, async () => {
        await finished;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderSignedIn(<DeleteAccountCard />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete account" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Delete account permanently" }),
    );

    expect(
      await screen.findByRole("button", { name: "Deleting..." }),
    ).toBeDisabled();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();

    release();
    await waitFor(() => {
      expect(window.localStorage.getItem("ignite.token")).toBeNull();
    });
  });
});
