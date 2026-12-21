import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminRolesPage from "@/pages/admin/roles";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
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
    pathname: "/admin/roles",
    asPath: "/admin/roles",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const member = makeRole({
  id: 1,
  name: "Member",
  slug: "member",
  description: "Everyday access.",
});
const moderator = makeRole({
  id: 2,
  name: "Moderator",
  slug: "moderator",
  description: null,
});

const editorUser = makeUser({
  id: 7,
  name: "Edith Editor",
  username: "edith",
  email: "edith@example.com",
});

/**
 * Signs in as a non-admin who holds only the listed permissions.
 */
function signInWith(permissions: string[]) {
  return signIn({
    user: editorUser,
    roles: [member],
    permissions: permissions.map((name) => makePermission({ name })),
  });
}

describe("admin roles page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/admin/roles";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<AdminRolesPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/admin/roles" },
      });
    });
  });

  it("explains the access requirement to users who cannot read roles", async () => {
    const listed = vi.fn();
    server.use(
      ...signInWith([]),
      http.get(apiUrl("/v1/roles"), () => {
        listed();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminRolesPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(listed).not.toHaveBeenCalled();
  });

  it("lists roles with links to their permission pages", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection([member, moderator])),
      ),
    );
    const page = renderPage(<AdminRolesPage />);

    expect(await screen.findByRole("link", { name: "Member" })).toHaveAttribute(
      "href",
      "/admin/roles/1",
    );
    expect(screen.getByText("member")).toBeInTheDocument();
    expect(screen.getByText("Everyday access.")).toBeInTheDocument();
    expect(screen.getByText("—")).toBeInTheDocument();
    const table = screen.getByRole("table");
    expect(
      within(table).getAllByRole("link", { name: "Permissions" }),
    ).toHaveLength(2);
    expect(
      within(table).getAllByRole("link", { name: "Permissions" })[0],
    ).toHaveAttribute("href", "/admin/roles/1");
    await waitFor(() => {
      expect(page.title()).toBe("Roles · Ignite");
    });
  });

  it("shows only the actions the user holds permission for", async () => {
    server.use(
      ...signInWith(["roles:read"]),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection([member])),
      ),
    );
    renderPage(<AdminRolesPage />);

    expect(await screen.findByRole("link", { name: "Member" })).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "New role" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("table")).queryByRole("link", {
        name: "Permissions",
      }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("shows edit and permission links to users who can update roles", async () => {
    server.use(
      ...signInWith(["roles:read", "roles:update"]),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection([member])),
      ),
    );
    renderPage(<AdminRolesPage />);

    expect(await screen.findByRole("button", { name: "Edit" })).toBeVisible();
    expect(
      within(screen.getByRole("table")).getByRole("link", {
        name: "Permissions",
      }),
    ).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "New role" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("creates a role without a description and reloads the list", async () => {
    const bodies: unknown[] = [];
    let current = [member];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.post(apiUrl("/v1/roles"), async ({ request }) => {
        bodies.push(await readBody(request));
        const created = makeRole({ id: 3, name: "Editor", slug: "editor" });
        current = [...current, created];
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    renderPage(<AdminRolesPage />);
    await screen.findByRole("link", { name: "Member" });

    await userEvent.click(screen.getByRole("button", { name: "New role" }));
    const dialog = await screen.findByRole("dialog", { name: "New role" });
    await userEvent.type(within(dialog).getByLabelText("Name"), "  Editor  ");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Create role" }),
    );

    expect(await screen.findByText("Role created")).toBeInTheDocument();
    expect(bodies).toEqual([{ name: "Editor", description: null }]);
    expect(await screen.findByRole("link", { name: "Editor" })).toBeVisible();
  });

  it("edits a role's name and description", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection([member])),
      ),
      http.put(apiUrl("/v1/roles/1"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(makeRole({ id: 1, name: "Members" }));
      }),
    );
    renderPage(<AdminRolesPage />);
    await screen.findByRole("link", { name: "Member" });

    await userEvent.click(screen.getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog", { name: "Edit role" });
    expect(within(dialog).getByLabelText("Name")).toHaveValue("Member");
    await userEvent.clear(within(dialog).getByLabelText("Name"));
    await userEvent.type(within(dialog).getByLabelText("Name"), "Members");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save role" }),
    );

    expect(await screen.findByText("Role updated")).toBeInTheDocument();
    expect(bodies).toEqual([
      { name: "Members", description: "Everyday access." },
    ]);
  });

  it("deletes a role after confirmation and reloads the list", async () => {
    const deletes = vi.fn();
    let current = [member, moderator];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.delete(apiUrl("/v1/roles/2"), () => {
        deletes();
        current = [member];
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AdminRolesPage />);
    await screen.findByRole("link", { name: "Moderator" });

    const row = screen.getByRole("link", { name: "Moderator" }).closest("tr");
    expect(row).not.toBeNull();
    await userEvent.click(
      within(row as HTMLElement).getByRole("button", { name: "Delete" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(await screen.findByText("Role deleted")).toBeInTheDocument();
    expect(deletes).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(
        screen.queryByRole("link", { name: "Moderator" }),
      ).not.toBeInTheDocument();
    });
  });

  it("shows the API message when a role cannot be deleted", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () =>
        HttpResponse.json(collection([member])),
      ),
      jsonHandler(
        "delete",
        "/v1/roles/1",
        errorBody("conflict", "Members still hold this role."),
        409,
      ),
    );
    renderPage(<AdminRolesPage />);
    await screen.findByRole("link", { name: "Member" });

    const row = screen.getByRole("link", { name: "Member" }).closest("tr");
    await userEvent.click(
      within(row as HTMLElement).getByRole("button", { name: "Delete" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(
      await screen.findByText("Members still hold this role."),
    ).toBeInTheDocument();
  });

  it("offers a retry when the roles fail to load", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/roles"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "Roles are unavailable."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([member]));
      }),
    );
    renderPage(<AdminRolesPage />);

    expect(
      await screen.findByText("Roles are unavailable."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByRole("link", { name: "Member" })).toBeVisible();
    expect(attempts).toBe(2);
  });
});
