import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminUsersPage from "@/pages/admin/users";
import { apiUrl, errorBody, getJson, jsonHandler } from "../../../support/api";
import {
  collection,
  makePermission,
  makeRole,
  makeUser,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, signInAsAdmin } from "../../../support/session";
import { readBody, renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/admin/users",
    asPath: "/admin/users",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const ada = makeUser({
  id: 1,
  name: "Ada Lovelace",
  username: "ada-lovelace",
  email: "ada@example.com",
});

const adminUser = makeUser({
  id: 50,
  name: "Admin Ada",
  username: "admin-ada",
  email: "admin@example.com",
});

function pageOfUsers(count: number, start = 1) {
  return Array.from({ length: count }, (_, index) => {
    const number = start + index;
    return makeUser({
      id: number,
      name: `Member ${number}`,
      username: `member-${number}`,
      email: `member${number}@example.com`,
    });
  });
}

/**
 * Serves the users list and records the offset of every page request.
 */
function usersHandler(pages: Record<string, unknown[]>) {
  const offsets: string[] = [];
  const handler = http.get(apiUrl("/v1/users"), ({ request }) => {
    const offset = new URL(request.url).searchParams.get("offset") ?? "0";
    offsets.push(offset);
    return HttpResponse.json(collection(pages[offset] ?? []));
  });
  return { handler, offsets };
}

describe("admin users page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/admin/users";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<AdminUsersPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/admin/users" },
      });
    });
  });

  it("explains the access requirement to users who cannot read users", async () => {
    const listed = vi.fn();
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/users"), () => {
        listed();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminUsersPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(listed).not.toHaveBeenCalled();
  });

  it("lists every user with their name, username, and email", async () => {
    const { handler } = usersHandler({
      "0": [
        ada,
        makeUser({
          id: 2,
          name: "Grace Hopper",
          username: "grace",
          email: "grace@example.com",
        }),
      ],
    });
    server.use(...signInAsAdmin(ada), handler);
    const page = renderPage(<AdminUsersPage />);

    expect(
      await screen.findByRole("link", { name: "Grace Hopper" }),
    ).toHaveAttribute("href", "/users/grace");
    expect(screen.getByText("@ada-lovelace")).toBeInTheDocument();
    expect(screen.getAllByText("ada@example.com").length).toBeGreaterThan(0);
    await waitFor(() => {
      expect(page.title()).toBe("Users · Ignite");
    });
  });

  it("counts the users and pending invitations on the page", async () => {
    const { handler } = usersHandler({
      "0": [
        ada,
        makeUser({
          id: 2,
          name: "Pat Pending",
          username: "pat",
          invitation_pending: true,
        }),
        makeUser({
          id: 3,
          name: "Pete Pending",
          username: "pete",
          invitation_pending: true,
        }),
      ],
    });
    server.use(...signInAsAdmin(ada), handler);
    renderPage(<AdminUsersPage />);

    await screen.findByRole("link", { name: "Pat Pending" });
    expect(
      screen.getByText("Users on this page").previousSibling,
    ).toHaveTextContent("3");
    expect(
      screen.getByText("Invitations pending on this page").previousSibling,
    ).toHaveTextContent("2");
  });

  it("filters the page by name, username or email and says when nothing matches", async () => {
    const { handler } = usersHandler({
      "0": [
        ada,
        makeUser({
          id: 2,
          name: "Grace Hopper",
          username: "grace",
          email: "grace@navy.mil",
        }),
      ],
    });
    server.use(...signInAsAdmin(ada), handler);
    renderPage(<AdminUsersPage />);
    await screen.findByRole("link", { name: "Grace Hopper" });
    const search = screen.getByRole("textbox", { name: "Search users" });

    await userEvent.type(search, "navy");
    expect(
      screen.queryByRole("link", { name: "Ada Lovelace" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Grace Hopper" }),
    ).toBeInTheDocument();

    await userEvent.clear(search);
    await userEvent.type(search, "zzz");
    expect(
      screen.getByText("No users on this page match your search."),
    ).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Clear search" }));
    expect(
      screen.getByRole("link", { name: "Ada Lovelace" }),
    ).toBeInTheDocument();
  });

  it("pages through users twenty at a time", async () => {
    const firstPage = pageOfUsers(20);
    const secondPage = pageOfUsers(3, 21);
    const { handler, offsets } = usersHandler({
      "0": firstPage,
      "20": secondPage,
    });
    server.use(...signInAsAdmin(ada), handler);
    renderPage(<AdminUsersPage />);

    expect(await screen.findByText("Member 20")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Go to previous page" }),
    ).toHaveAttribute("aria-disabled", "true");

    await userEvent.click(
      screen.getByRole("link", { name: "Go to next page" }),
    );

    expect(await screen.findByText("Member 21")).toBeInTheDocument();
    expect(screen.queryByText("Member 1")).not.toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Go to next page" }),
    ).toHaveAttribute("aria-disabled", "true");

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(await screen.findByText("Member 1")).toBeInTheDocument();
    expect(offsets).toEqual(["0", "20", "0"]);
  });

  it("offers New user to administrators, who send the invitation", async () => {
    let body: unknown;
    const { handler } = usersHandler({ "0": [ada] });
    server.use(
      ...signInAsAdmin(),
      handler,
      http.post(apiUrl("/v1/users"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(
          makeUser({
            id: 8,
            name: "Grace",
            username: "grace",
            email: "g@x.io",
          }),
          { status: 201 },
        );
      }),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: "New user" }));
    const dialog = await screen.findByRole("dialog", { name: "New user" });
    await userEvent.type(within(dialog).getByLabelText("Name"), "Grace");
    await userEvent.type(within(dialog).getByLabelText("Email"), "g@x.io");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Create user" }),
    );

    expect(await screen.findByText("User created")).toBeInTheDocument();
    expect(body).toEqual({
      name: "Grace",
      email: "g@x.io",
    });
  });

  it("resends an invitation to a user who has not set a password", async () => {
    const pending = makeUser({
      id: 8,
      name: "Grace",
      username: "grace",
      email: "g@x.io",
      invitation_pending: true,
    });
    const hits = vi.fn();
    const { handler } = usersHandler({ "0": [ada, pending] });
    server.use(
      ...signInAsAdmin(),
      handler,
      http.post(apiUrl("/v1/users/grace/invitation"), () => {
        hits();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@grace");

    await userEvent.click(
      within(screen.getByRole("row", { name: /Grace/ })).getByRole("button", {
        name: "Resend invitation",
      }),
    );

    expect(await screen.findByText("Invitation sent to g@x.io")).toBeVisible();
    expect(hits).toHaveBeenCalledOnce();
  });

  it("hides New user from people without users:create", async () => {
    const { handler } = usersHandler({ "0": [ada] });
    server.use(
      ...signIn({
        user: makeUser({ id: 9, username: "reader", name: "Reader" }),
        permissions: [makePermission({ name: "users:read" })],
      }),
      handler,
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    expect(
      screen.queryByRole("button", { name: "New user" }),
    ).not.toBeInTheDocument();
  });

  it("shows the list without row actions to users who can only read", async () => {
    const { handler } = usersHandler({ "0": [ada] });
    server.use(
      ...signIn({
        user: makeUser({ id: 9, username: "reader", name: "Reader" }),
        permissions: [makePermission({ name: "users:read" })],
      }),
      handler,
    );
    renderPage(<AdminUsersPage />);

    expect(await screen.findByText("@ada-lovelace")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Edit/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Roles" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("does not show role assignment without roles-update permission", async () => {
    const { handler } = usersHandler({ "0": [ada] });
    server.use(
      ...signIn({
        user: makeUser({ id: 9, username: "editor", name: "Editor" }),
        permissions: [
          makePermission({ name: "users:read" }),
          makePermission({ name: "users:update" }),
          makePermission({ name: "roles:read" }),
        ],
      }),
      handler,
    );
    renderPage(<AdminUsersPage />);

    await screen.findByText("@ada-lovelace");
    expect(screen.getByRole("button", { name: "Edit" })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Roles" })).toBeNull();
  });

  it("saves edits to a user's name and email and reloads the list", async () => {
    const bodies: unknown[] = [];
    let current = [ada];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/users"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.put(apiUrl("/v1/users/ada-lovelace"), async ({ request }) => {
        bodies.push(await readBody(request));
        current = [
          makeUser({ ...ada, name: "Ada King", email: "king@example.com" }),
        ];
        return HttpResponse.json(current[0]);
      }),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: /Edit/ }));
    const dialog = await screen.findByRole("dialog", {
      name: "Edit Ada Lovelace",
    });
    await userEvent.clear(within(dialog).getByLabelText("Name"));
    await userEvent.type(within(dialog).getByLabelText("Name"), "  Ada King ");
    await userEvent.clear(within(dialog).getByLabelText("Email"));
    await userEvent.type(
      within(dialog).getByLabelText("Email"),
      "king@example.com",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save user" }),
    );

    expect(await screen.findByText("Updated ada-lovelace")).toBeInTheDocument();
    expect(bodies).toEqual([{ name: "Ada King", email: "king@example.com" }]);
    expect(await screen.findByRole("link", { name: "Ada King" })).toBeVisible();
  });

  it("shows the API message when a user cannot be saved", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/users"), () => HttpResponse.json(collection([ada]))),
      jsonHandler(
        "put",
        "/v1/users/ada-lovelace",
        errorBody("validation_error", "That email is already in use."),
        422,
      ),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: /Edit/ }));
    const dialog = await screen.findByRole("dialog", {
      name: "Edit Ada Lovelace",
    });
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save user" }),
    );

    expect(
      await screen.findByText("That email is already in use."),
    ).toBeInTheDocument();
  });

  it("loads the user's roles and saves the ones that are checked", async () => {
    const member = makeRole({ id: 1, name: "Member", slug: "member" });
    const moderator = makeRole({
      id: 2,
      name: "Moderator",
      slug: "moderator",
      description: "Moderates channels.",
    });
    const bodies: unknown[] = [];
    server.use(
      http.get(apiUrl("/v1/users"), () => HttpResponse.json(collection([ada]))),
      getJson("/v1/roles", collection([member, moderator])),
      getJson("/v1/users/ada-lovelace/roles", collection([member])),
      http.put(apiUrl("/v1/users/ada-lovelace/roles"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(collection([member, moderator]));
      }),
      ...signInAsAdmin(adminUser),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: "Roles" }));
    const dialog = await screen.findByRole("dialog", {
      name: "Roles for Ada Lovelace",
    });
    expect(
      await within(dialog).findByText("Moderates channels."),
    ).toBeVisible();
    expect(
      within(dialog).getByRole("checkbox", { name: "Member" }),
    ).toBeChecked();
    expect(
      within(dialog).getByRole("checkbox", { name: "Moderator" }),
    ).not.toBeChecked();

    await userEvent.click(
      within(dialog).getByRole("checkbox", { name: "Moderator" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save roles" }),
    );

    expect(
      await screen.findByText("Roles updated for Ada Lovelace"),
    ).toBeInTheDocument();
    expect(bodies).toEqual([{ role_ids: [1, 2] }]);
  });

  it("removes a role the user no longer should have", async () => {
    const member = makeRole({ id: 1, name: "Member", slug: "member" });
    const bodies: unknown[] = [];
    server.use(
      http.get(apiUrl("/v1/users"), () => HttpResponse.json(collection([ada]))),
      getJson("/v1/roles", collection([member])),
      getJson("/v1/users/ada-lovelace/roles", collection([member])),
      http.put(apiUrl("/v1/users/ada-lovelace/roles"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(collection([]));
      }),
      ...signInAsAdmin(adminUser),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: "Roles" }));
    const dialog = await screen.findByRole("dialog", {
      name: "Roles for Ada Lovelace",
    });
    await userEvent.click(
      await within(dialog).findByRole("checkbox", { name: "Member" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save roles" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([{ role_ids: [] }]);
    });
  });

  it("shows the API message when roles cannot be loaded for the dialog", async () => {
    server.use(
      http.get(apiUrl("/v1/users"), () => HttpResponse.json(collection([ada]))),
      jsonHandler(
        "get",
        "/v1/roles",
        errorBody("server_error", "Roles are offline."),
        500,
      ),
      getJson("/v1/users/ada-lovelace/roles", collection([])),
      ...signInAsAdmin(adminUser),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getByRole("button", { name: "Roles" }));

    expect(await screen.findByText("Roles are offline.")).toBeInTheDocument();
    await waitFor(() => {
      expect(
        screen.queryByRole("dialog", { name: "Roles for Ada Lovelace" }),
      ).not.toBeInTheDocument();
    });
  });

  it("deletes a user after confirmation and reloads the list", async () => {
    const deletes = vi.fn();
    let current = [
      ada,
      makeUser({
        id: 2,
        name: "Grace Hopper",
        username: "grace",
        email: "grace@example.com",
      }),
    ];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/users"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.delete(apiUrl("/v1/users/ada-lovelace"), () => {
        deletes();
        current = current.filter((user) => user.username !== "ada-lovelace");
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getAllByRole("button", { name: "Delete" })[0]);
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete", hidden: false }),
    );

    expect(await screen.findByText("Deleted ada-lovelace")).toBeInTheDocument();
    expect(deletes).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByText("@ada-lovelace")).not.toBeInTheDocument();
    });
    expect(screen.getByText("@grace")).toBeInTheDocument();
  });

  it("shows the API message when a user cannot be deleted", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/users"), () => HttpResponse.json(collection([ada]))),
      jsonHandler(
        "delete",
        "/v1/users/ada-lovelace",
        errorBody("forbidden", "You cannot delete the last administrator."),
        403,
      ),
    );
    renderPage(<AdminUsersPage />);
    await screen.findByText("@ada-lovelace");

    await userEvent.click(screen.getAllByRole("button", { name: "Delete" })[0]);
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete", hidden: false }),
    );

    expect(
      await screen.findByText("You cannot delete the last administrator."),
    ).toBeInTheDocument();
    expect(screen.getByText("@ada-lovelace")).toBeInTheDocument();
  });

  it("offers a retry when the list fails to load", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/users"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "The user directory is down."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([ada]));
      }),
    );
    renderPage(<AdminUsersPage />);

    expect(
      await screen.findByText("The user directory is down."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByText("@ada-lovelace")).toBeInTheDocument();
    expect(attempts).toBe(2);
  });
});
