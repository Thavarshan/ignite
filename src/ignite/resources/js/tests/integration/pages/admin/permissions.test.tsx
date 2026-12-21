import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminPermissionsPage from "@/pages/admin/permissions";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import {
  collection,
  makePermission,
  makeUser,
  permissionOptions,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, signInAsAdmin } from "../../../support/session";
import { readBody, renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/admin/permissions",
    asPath: "/admin/permissions",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const threadsRead = makePermission({
  id: 1,
  name: "threads:read",
  resource: "threads",
  action: "read",
  description: "Read threads.",
});
const usersDelete = makePermission({
  id: 2,
  name: "users:delete",
  resource: "users",
  action: "delete",
  description: null,
});

function pageOfPermissions(count: number) {
  return Array.from({ length: count }, (_, index) => {
    const number = index + 1;
    return makePermission({
      id: 100 + number,
      name: `bulk_${number}:read`,
      resource: `bulk_${number}`,
      action: "read",
      description: null,
    });
  });
}

/**
 * Serves the permissions list and records the offset of every page request.
 */
function permissionsHandler(pages: Record<string, unknown[]>) {
  const offsets: string[] = [];
  const handler = http.get(apiUrl("/v1/permissions"), ({ request }) => {
    const offset = new URL(request.url).searchParams.get("offset") ?? "0";
    offsets.push(offset);
    return HttpResponse.json(collection(pages[offset] ?? []));
  });
  return { handler, offsets };
}

/**
 * Signs in as a non-admin who holds only the listed permissions.
 */
function signInWith(permissions: string[]) {
  return signIn({
    user: makeUser({ id: 9, username: "reviewer", name: "Riley Reviewer" }),
    permissions: permissions.map((name) => makePermission({ name })),
  });
}

function rowFor(name: string): HTMLElement {
  const row = screen.getByText(name).closest("tr");
  if (!row) {
    throw new Error(`No table row for ${name}`);
  }
  return row;
}

describe("admin permissions page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/admin/permissions";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<AdminPermissionsPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/admin/permissions" },
      });
    });
  });

  it("explains the access requirement to users who cannot read permissions", async () => {
    const listed = vi.fn();
    server.use(
      ...signInWith([]),
      http.get(apiUrl("/v1/permissions"), () => {
        listed();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminPermissionsPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(listed).not.toHaveBeenCalled();
  });

  it("lists permissions with their resource, action, and description", async () => {
    const { handler } = permissionsHandler({
      "0": [threadsRead, usersDelete],
    });
    server.use(...signInAsAdmin(), handler);
    const page = renderPage(<AdminPermissionsPage />);

    expect(await screen.findByText("threads:read")).toBeInTheDocument();
    const threadsRow = rowFor("threads:read");
    expect(within(threadsRow).getByText("threads")).toBeInTheDocument();
    expect(within(threadsRow).getByText("read")).toBeInTheDocument();
    expect(within(threadsRow).getByText("Read threads.")).toBeInTheDocument();
    expect(within(rowFor("users:delete")).getByText("—")).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("Permissions · Ignite");
    });
  });

  it("shows how many permissions and resources the page covers", async () => {
    const { handler } = permissionsHandler({ "0": [threadsRead, usersDelete] });
    server.use(...signInAsAdmin(), handler);
    renderPage(<AdminPermissionsPage />);

    await screen.findByText("threads:read");
    expect(
      screen.getByText("Permissions on this page").previousSibling,
    ).toHaveTextContent("2");
    expect(
      screen.getByText("Resources covered").previousSibling,
    ).toHaveTextContent("2");
    expect(screen.getByText("threads, users")).toBeInTheDocument();
  });

  it("filters the page by name or description", async () => {
    const { handler } = permissionsHandler({ "0": [threadsRead, usersDelete] });
    server.use(...signInAsAdmin(), handler);
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("threads:read");
    const search = screen.getByRole("textbox", { name: "Search permissions" });

    await userEvent.type(search, "read threads");
    expect(screen.queryByText("users:delete")).not.toBeInTheDocument();
    expect(screen.getByText("threads:read")).toBeInTheDocument();

    await userEvent.clear(search);
    await userEvent.type(search, "zzz");
    expect(
      screen.getByText("No permissions on this page match your search."),
    ).toBeInTheDocument();
  });

  it("pages through permissions twenty at a time", async () => {
    const { handler, offsets } = permissionsHandler({
      "0": pageOfPermissions(20),
      "20": [usersDelete],
    });
    server.use(...signInAsAdmin(), handler);
    renderPage(<AdminPermissionsPage />);

    expect(await screen.findByText("bulk_20:read")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("link", { name: "Go to next page" }),
    );

    expect(await screen.findByText("users:delete")).toBeInTheDocument();
    expect(screen.queryByText("bulk_1:read")).not.toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(await screen.findByText("bulk_1:read")).toBeInTheDocument();
    expect(offsets).toEqual(["0", "20", "0"]);
  });

  it("creates a permission from a resource and an action, and reloads the list", async () => {
    const bodies: unknown[] = [];
    let current = [threadsRead];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions/options"), () =>
        HttpResponse.json(permissionOptions),
      ),
      http.get(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.post(apiUrl("/v1/permissions"), async ({ request }) => {
        bodies.push(await readBody(request));
        const created = makePermission({
          id: 3,
          name: "threads:create",
          resource: "threads",
          action: "create",
          description: "Start threads.",
        });
        current = [...current, created];
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("threads:read");

    await userEvent.click(
      screen.getByRole("button", { name: "New permission" }),
    );
    const dialog = await screen.findByRole("dialog", {
      name: "New permission",
    });
    await userEvent.click(
      within(dialog).getByRole("combobox", { name: "Resource" }),
    );
    await userEvent.click(
      await screen.findByRole("option", { name: "threads" }),
    );
    await userEvent.click(
      within(dialog).getByRole("combobox", { name: "Action" }),
    );
    await userEvent.click(
      await screen.findByRole("option", { name: "Create" }),
    );
    await userEvent.type(
      within(dialog).getByLabelText("Description"),
      "Start threads.",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Create permission" }),
    );

    expect(await screen.findByText("Permission created")).toBeInTheDocument();
    expect(bodies).toEqual([
      { name: "threads:create", description: "Start threads." },
    ]);
    expect(await screen.findByText("threads:create")).toBeInTheDocument();
  });

  it("offers only resources and actions from the API, with no free-text name", async () => {
    const attempts = vi.fn();
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions/options"), () =>
        HttpResponse.json(permissionOptions),
      ),
      http.get(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(collection([threadsRead])),
      ),
      http.post(apiUrl("/v1/permissions"), () => {
        attempts();
        return HttpResponse.json(threadsRead, { status: 201 });
      }),
    );
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("threads:read");

    await userEvent.click(
      screen.getByRole("button", { name: "New permission" }),
    );
    const dialog = await screen.findByRole("dialog", {
      name: "New permission",
    });
    expect(within(dialog).queryByLabelText("Name")).not.toBeInTheDocument();
    expect(
      within(dialog).getByRole("combobox", { name: "Resource" }),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByRole("combobox", { name: "Action" }),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Create permission" }),
    ).toBeDisabled();
    expect(attempts).not.toHaveBeenCalled();
  });

  it("edits a permission's description", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions/options"), () =>
        HttpResponse.json(permissionOptions),
      ),
      http.get(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(collection([threadsRead])),
      ),
      http.put(apiUrl("/v1/permissions/1"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makePermission({
            ...threadsRead,
            description: "Updated thread description.",
          }),
        );
      }),
    );
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("threads:read");

    await userEvent.click(
      within(rowFor("threads:read")).getByRole("button", { name: /Edit/ }),
    );
    const dialog = await screen.findByRole("dialog", {
      name: "Edit permission",
    });
    expect(
      within(dialog).getByRole("combobox", { name: "Resource" }),
    ).toHaveTextContent("threads");
    expect(
      within(dialog).getByRole("combobox", { name: "Action" }),
    ).toHaveTextContent("Read");
    await userEvent.clear(within(dialog).getByLabelText("Description"));
    await userEvent.type(
      within(dialog).getByLabelText("Description"),
      "Updated thread description.",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save permission" }),
    );

    expect(await screen.findByText("Permission updated")).toBeInTheDocument();
    expect(bodies).toEqual([
      {
        name: "threads:read",
        description: "Updated thread description.",
      },
    ]);
    expect(rowFor("threads:read")).toHaveTextContent(
      "Updated thread description.",
    );
  });

  it("deletes a permission after confirmation and reloads the list", async () => {
    const deletes = vi.fn();
    let current = [threadsRead, usersDelete];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(collection(current)),
      ),
      http.delete(apiUrl("/v1/permissions/2"), () => {
        deletes();
        current = [threadsRead];
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("users:delete");

    await userEvent.click(
      within(rowFor("users:delete")).getByRole("button", { name: "Delete" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(await screen.findByText("Permission deleted")).toBeInTheDocument();
    expect(deletes).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByText("users:delete")).not.toBeInTheDocument();
    });
  });

  it("shows the API message when a permission cannot be deleted", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(collection([threadsRead])),
      ),
      jsonHandler(
        "delete",
        "/v1/permissions/1",
        errorBody("conflict", "A role still grants this permission."),
        409,
      ),
    );
    renderPage(<AdminPermissionsPage />);
    await screen.findByText("threads:read");

    await userEvent.click(
      within(rowFor("threads:read")).getByRole("button", { name: "Delete" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(
      await screen.findByText("A role still grants this permission."),
    ).toBeInTheDocument();
    expect(screen.getByText("threads:read")).toBeInTheDocument();
  });

  it("shows only the table to users who can read but not change permissions", async () => {
    const { handler } = permissionsHandler({ "0": [threadsRead] });
    server.use(...signInWith(["permissions:read"]), handler);
    renderPage(<AdminPermissionsPage />);

    expect(await screen.findByText("threads:read")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "New permission" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Edit/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("offers a retry when the list fails to load", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/permissions"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "Permissions are unavailable."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([threadsRead]));
      }),
    );
    renderPage(<AdminPermissionsPage />);

    expect(
      await screen.findByText("Permissions are unavailable."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByText("threads:read")).toBeInTheDocument();
    expect(attempts).toBe(2);
  });
});
