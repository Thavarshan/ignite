import { act, renderHook, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { Toaster } from "sonner";
import type { ReactNode } from "react";
import { useRolePermissions } from "@/hooks/use-role-permissions";
import { ApiError } from "@/lib/api";
import { apiUrl, errorBody } from "../../support/api";
import { collection, makePermission, makeRole } from "../../support/fixtures";
import { server } from "../../support/server";

const threadsRead = makePermission({ id: 1, name: "threads:read" });
const threadsWrite = makePermission({
  id: 2,
  name: "threads:write",
  resource: "threads",
  action: "write",
});
const usersManage = makePermission({
  id: 5,
  name: "users:manage",
  resource: "users",
  action: "manage",
});

const wrapper = ({ children }: { children: ReactNode }) => (
  <>
    {children}
    <Toaster />
  </>
);

interface State {
  granted: number[];
  role?: ReturnType<typeof makeRole>;
  roleStatus?: number;
  catalogStatus?: number;
}

function serveRole(state: State) {
  let granted = [...state.granted];
  const counts = { role: 0, catalog: 0, granted: 0 };
  const bodies: unknown[] = [];
  server.use(
    http.get(apiUrl("/v1/roles/3"), () => {
      counts.role += 1;
      if (state.roleStatus) {
        return HttpResponse.json(errorBody("not_found", "Role not found."), {
          status: state.roleStatus,
        });
      }
      return HttpResponse.json(
        state.role ?? makeRole({ id: 3, slug: "editor" }),
      );
    }),
    http.get(apiUrl("/v1/permissions"), () => {
      counts.catalog += 1;
      if (state.catalogStatus) {
        return HttpResponse.json(errorBody("server", "Down."), {
          status: state.catalogStatus,
        });
      }
      return HttpResponse.json(
        collection([usersManage, threadsWrite, threadsRead]),
      );
    }),
    http.get(apiUrl("/v1/roles/3/permissions"), () => {
      counts.granted += 1;
      return HttpResponse.json(
        collection(
          [threadsRead, threadsWrite, usersManage].filter((permission) =>
            granted.includes(permission.id),
          ),
        ),
      );
    }),
    http.put(apiUrl("/v1/roles/3/permissions"), async ({ request }) => {
      const body = (await request.json()) as { permission_ids: number[] };
      bodies.push(body);
      granted = body.permission_ids;
      return HttpResponse.json(collection([]));
    }),
  );
  return { counts, bodies };
}

function renderRolePermissions(
  overrides: Partial<{
    token: string | null;
    roleId: number;
    allowed: boolean;
  }> = {},
) {
  return renderHook(
    (props: { token: string | null; roleId: number; allowed: boolean }) =>
      useRolePermissions(props),
    {
      initialProps: {
        token: "tok",
        roleId: 3,
        allowed: true,
        ...overrides,
      },
      wrapper,
    },
  );
}

describe("useRolePermissions", () => {
  it("loads the role, the catalog grouped by resource, and the grants", async () => {
    serveRole({ granted: [1, 5] });

    const { result } = renderRolePermissions();

    expect(result.current.loading).toBe(true);
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    expect(result.current.role.data).toMatchObject({ id: 3, slug: "editor" });
    expect(result.current.groups).toEqual([
      ["threads", [threadsWrite, threadsRead]],
      ["users", [usersManage]],
    ]);
    expect([...result.current.selected].sort()).toEqual([1, 5]);
    expect(result.current.error).toBeUndefined();
    expect(result.current.saveDisabled).toBe(true);
  });

  it.each([
    ["the caller is not allowed", { allowed: false }],
    ["there is no token", { token: null }],
    ["the role id is not a positive integer", { roleId: 0 }],
  ])("loads nothing when %s", async (_label, overrides) => {
    const { counts } = serveRole({ granted: [] });

    const { result } = renderRolePermissions(overrides);

    expect(result.current.loading).toBe(false);
    expect(result.current.role.data).toBeUndefined();
    expect(result.current.groups).toEqual([]);
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 20));
    });
    expect(counts).toEqual({ role: 0, catalog: 0, granted: 0 });
  });

  it("treats a non-integer role id as not loadable", () => {
    const { counts } = serveRole({ granted: [] });

    const { result } = renderRolePermissions({ roleId: 2.5 });

    expect(result.current.loading).toBe(false);
    expect(counts.role).toBe(0);
  });

  it("drafts changes with toggle and enables save", async () => {
    serveRole({ granted: [1, 5] });
    const { result } = renderRolePermissions();
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    act(() => {
      result.current.toggle(2, true);
    });
    expect([...result.current.selected].sort()).toEqual([1, 2, 5]);
    expect(result.current.saveDisabled).toBe(false);

    act(() => {
      result.current.toggle(5, false);
    });
    expect([...result.current.selected].sort()).toEqual([1, 2]);
  });

  it("saves the drafted permission ids, shows a toast, and reloads the grants", async () => {
    const { counts, bodies } = serveRole({ granted: [1, 5] });
    const { result } = renderRolePermissions();
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    act(() => {
      result.current.toggle(2, true);
    });

    await act(async () => {
      await result.current.save();
    });

    expect(bodies).toEqual([{ permission_ids: [1, 5, 2] }]);
    expect(await screen.findByText("Permissions saved")).toBeInTheDocument();
    await waitFor(() => {
      expect([...result.current.selected].sort()).toEqual([1, 2, 5]);
    });
    expect(result.current.saveDisabled).toBe(true);
    expect(counts.granted).toBe(2);
  });

  it("keeps the draft and shows the error when saving fails", async () => {
    serveRole({ granted: [1] });
    server.use(
      http.put(apiUrl("/v1/roles/3/permissions"), () =>
        HttpResponse.json(
          errorBody("forbidden", "You cannot change this role."),
          { status: 403 },
        ),
      ),
    );
    const { result } = renderRolePermissions();
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    act(() => {
      result.current.toggle(2, true);
    });

    await act(async () => {
      await result.current.save();
    });

    expect(
      await screen.findByText("You cannot change this role."),
    ).toBeInTheDocument();
    expect([...result.current.selected].sort()).toEqual([1, 2]);
    expect(result.current.saveDisabled).toBe(false);
  });

  it("disables save while the request is in flight", async () => {
    serveRole({ granted: [1] });
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      http.put(apiUrl("/v1/roles/3/permissions"), async () => {
        await gate;
        return HttpResponse.json(collection([]));
      }),
    );
    const { result } = renderRolePermissions();
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    act(() => {
      result.current.toggle(2, true);
    });

    let save: Promise<void> = Promise.resolve();
    act(() => {
      save = result.current.save();
    });
    await waitFor(() => {
      expect(result.current.saveDisabled).toBe(true);
    });

    await act(async () => {
      release();
      await save;
    });
    expect(result.current.saveDisabled).toBe(true);
  });

  it("reloads the role, catalog, and grants together", async () => {
    const { counts } = serveRole({ granted: [1] });
    const { result } = renderRolePermissions();
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    act(() => {
      result.current.reloadAll();
    });

    await waitFor(() => {
      expect(counts).toEqual({ role: 2, catalog: 2, granted: 2 });
    });
  });

  it("reports the first failing request as the error", async () => {
    serveRole({ granted: [], roleStatus: 404 });

    const { result } = renderRolePermissions();

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    expect(result.current.error).toBeInstanceOf(ApiError);
    expect(result.current.error).toMatchObject({
      status: 404,
      message: "Role not found.",
    });
  });

  it("reports a catalog failure when the role loads", async () => {
    serveRole({ granted: [], catalogStatus: 500 });

    const { result } = renderRolePermissions();

    await waitFor(() => {
      expect(result.current.error).toBeInstanceOf(ApiError);
    });
    expect(result.current.error).toMatchObject({ status: 500 });
    expect(result.current.groups).toEqual([]);
  });
});
