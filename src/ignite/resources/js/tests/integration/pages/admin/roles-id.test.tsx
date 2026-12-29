import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminRolePage from "@/pages/admin/roles/[roleId]";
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
    pathname: "/admin/roles/[roleId]",
    asPath: "/admin/roles/1",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const editor = makeRole({
  id: 1,
  name: "Editor",
  slug: "editor",
  description: "Edits content.",
});

const threadsRead = makePermission({
  id: 1,
  name: "threads:read",
  resource: "threads",
  action: "read",
  description: "Read threads.",
});
const threadsCreate = makePermission({
  id: 2,
  name: "threads:create",
  resource: "threads",
  action: "create",
  description: "Start threads.",
});
const usersRead = makePermission({
  id: 3,
  name: "users:read",
  resource: "users",
  action: "read",
  description: null,
});

const catalog = collection([usersRead, threadsCreate, threadsRead]);

const adminUser = makeUser({
  id: 50,
  username: "admin-ada",
  name: "Admin Ada",
});

/**
 * Signs in as a user with the listed permissions, who is not an administrator.
 */
function signInWith(permissions: string[]) {
  return signIn({
    user: adminUser,
    roles: [makeRole({ id: 4, name: "Reviewer", slug: "reviewer" })],
    permissions: permissions.map((name) => makePermission({ name })),
  });
}

function roleHandlers(granted = [threadsRead]) {
  return [
    getJson("/v1/roles/1", editor),
    getJson("/v1/permissions", catalog),
    getJson("/v1/roles/1/permissions", collection(granted)),
  ];
}

const EDITOR_PERMISSIONS = ["roles:read", "permissions:read", "roles:update"];

describe("admin role permissions page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/admin/roles/1";
    mocks.router.query = { roleId: "1" };
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<AdminRolePage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/admin/roles/1" },
      });
    });
  });

  it("explains the access requirement when permissions cannot be read", async () => {
    const requested = vi.fn();
    server.use(
      ...signInWith(["roles:read"]),
      http.all(apiUrl("/v1/*"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminRolePage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(requested).not.toHaveBeenCalled();
  });

  it("names the role, links back to the role list, and sets the title", async () => {
    server.use(...signInWith(EDITOR_PERMISSIONS), ...roleHandlers());
    const page = renderPage(<AdminRolePage />);

    expect(
      await screen.findByRole("heading", { name: "Editor" }),
    ).toBeVisible();
    expect(screen.getByText("Edits content.")).toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "breadcrumb" })).getByRole(
        "link",
        { name: "Roles" },
      ),
    ).toHaveAttribute("href", "/admin/roles");
    await waitFor(() => {
      expect(page.title()).toBe("Editor · Ignite");
    });
  });

  it("groups permissions by resource and shows the ones granted to the role", async () => {
    server.use(...signInWith(EDITOR_PERMISSIONS), ...roleHandlers());
    renderPage(<AdminRolePage />);

    expect(await screen.findByText("1 of 2 granted")).toBeInTheDocument();
    expect(screen.getByText("0 of 1 granted")).toBeInTheDocument();
    expect(screen.getByText("1 of 3 permissions granted")).toBeInTheDocument();
    expect(
      screen.getByRole("checkbox", { name: "threads:read" }),
    ).toBeChecked();
    expect(
      screen.getByRole("checkbox", { name: "threads:create" }),
    ).not.toBeChecked();
    expect(
      screen.getByRole("checkbox", { name: "users:read" }),
    ).not.toBeChecked();
    expect(screen.getByText("Start threads.")).toBeInTheDocument();
  });

  it("flags unsaved changes and discards them", async () => {
    server.use(...signInWith(EDITOR_PERMISSIONS), ...roleHandlers());
    renderPage(<AdminRolePage />);
    await screen.findByText("1 of 3 permissions granted");
    expect(screen.queryByText("Unsaved changes")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("checkbox", { name: "users:read" }));
    expect(screen.getByText("Unsaved changes")).toBeInTheDocument();
    expect(screen.getByText("2 of 3 permissions granted")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Discard" }));
    expect(screen.queryByText("Unsaved changes")).not.toBeInTheDocument();
    expect(screen.getByText("1 of 3 permissions granted")).toBeInTheDocument();
  });

  it("selects every permission of a resource at once", async () => {
    server.use(...signInWith(EDITOR_PERMISSIONS), ...roleHandlers());
    renderPage(<AdminRolePage />);
    await screen.findByText("1 of 3 permissions granted");

    await userEvent.click(
      screen.getAllByRole("button", { name: "Select all" })[0],
    );

    expect(screen.getByText("2 of 3 permissions granted")).toBeInTheDocument();
  });

  it("keeps save disabled until a permission is changed", async () => {
    server.use(...signInWith(EDITOR_PERMISSIONS), ...roleHandlers());
    renderPage(<AdminRolePage />);
    await screen.findByRole("checkbox", { name: "threads:read" });

    expect(
      screen.getByRole("button", { name: "Save permissions" }),
    ).toBeDisabled();
  });

  it("saves the permissions the user grants and reports success", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      ...roleHandlers(),
      http.put(apiUrl("/v1/roles/1/permissions"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(collection([threadsRead, threadsCreate]));
      }),
    );
    renderPage(<AdminRolePage />);
    await screen.findByRole("checkbox", { name: "threads:read" });

    await userEvent.click(
      screen.getByRole("checkbox", { name: "threads:create" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Save permissions" }),
    );

    expect(await screen.findByText("Permissions saved")).toBeInTheDocument();
    expect(bodies).toEqual([{ permission_ids: [1, 2] }]);
    expect(
      screen.getByRole("button", { name: "Save permissions" }),
    ).toBeDisabled();
  });

  it("sends the permissions left after a revoke", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      ...roleHandlers(),
      http.put(apiUrl("/v1/roles/1/permissions"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminRolePage />);
    await screen.findByRole("checkbox", { name: "threads:read" });

    await userEvent.click(
      screen.getByRole("checkbox", { name: "threads:read" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Save permissions" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([{ permission_ids: [] }]);
    });
  });

  it("shows the API message when permissions cannot be saved", async () => {
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      ...roleHandlers(),
      jsonHandler(
        "put",
        "/v1/roles/1/permissions",
        errorBody("forbidden", "This role is locked."),
        403,
      ),
    );
    renderPage(<AdminRolePage />);
    await screen.findByRole("checkbox", { name: "threads:read" });

    await userEvent.click(
      screen.getByRole("checkbox", { name: "threads:create" }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Save permissions" }),
    );

    expect(await screen.findByText("This role is locked.")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Save permissions" }),
    ).toBeEnabled();
  });

  it("shows read-only permissions and no save button without update rights", async () => {
    server.use(
      ...signInWith(["roles:read", "permissions:read"]),
      ...roleHandlers(),
    );
    renderPage(<AdminRolePage />);

    const checkbox = await screen.findByRole("checkbox", {
      name: "threads:read",
    });
    expect(checkbox).toBeChecked();
    expect(checkbox).toBeDisabled();
    expect(
      screen.queryByRole("button", { name: "Save permissions" }),
    ).not.toBeInTheDocument();
  });

  it("shows the default description when the role has none", async () => {
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      getJson(
        "/v1/roles/1",
        makeRole({ id: 1, name: "Editor", description: null }),
      ),
      getJson("/v1/permissions", catalog),
      getJson("/v1/roles/1/permissions", collection([])),
    );
    renderPage(<AdminRolePage />);

    expect(
      await screen.findByText("Choose the permissions this role grants."),
    ).toBeInTheDocument();
  });

  it("offers a retry when the role fails to load and reloads everything", async () => {
    let attempts = 0;
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      http.get(apiUrl("/v1/roles/1"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(errorBody("not_found", "Role not found."), {
            status: 404,
          });
        }
        return HttpResponse.json(editor);
      }),
      getJson("/v1/permissions", catalog),
      getJson("/v1/roles/1/permissions", collection([threadsRead])),
    );
    renderPage(<AdminRolePage />);

    expect(
      await screen.findByText("Role not found.", {}, { timeout: 5_000 }),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(
      await screen.findByRole("heading", { name: "Editor" }),
    ).toBeVisible();
    expect(
      await screen.findByRole("checkbox", { name: "threads:read" }),
    ).toBeChecked();
    expect(attempts).toBe(2);
  });

  it("does not fetch anything for a role id that is not a number", async () => {
    mocks.router.query = { roleId: "not-a-number" };
    const requested = vi.fn();
    server.use(
      ...signInWith(EDITOR_PERMISSIONS),
      http.all(apiUrl("/v1/*"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    const page = renderPage(<AdminRolePage />);

    expect(await screen.findByRole("heading", { name: "Role" })).toBeVisible();
    expect(
      screen.queryByRole("checkbox", { name: "threads:read" }),
    ).not.toBeInTheDocument();
    expect(requested).not.toHaveBeenCalled();
    await waitFor(() => {
      expect(page.title()).toBe("Role · Ignite");
    });
  });

  it("lets administrators change every permission on the role", async () => {
    server.use(...signInAsAdmin(adminUser), ...roleHandlers());
    renderPage(<AdminRolePage />);

    expect(
      await screen.findByRole("checkbox", { name: "threads:read" }),
    ).toBeEnabled();
    expect(
      screen.getByRole("button", { name: "Save permissions" }),
    ).toBeDisabled();
    expect(
      within(screen.getByRole("main")).getByRole("heading", { name: "Editor" }),
    ).toBeVisible();
  });
});
