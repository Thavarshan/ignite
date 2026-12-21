import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { UserRolesDialog } from "@/components/admin/user-roles-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody, getJson, jsonHandler } from "../../../support/api";
import { makeRole, makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const user = makeUser({ name: "Ada Lovelace", username: "ada-lovelace" });
const admin = makeRole({
  id: 1,
  name: "Admin",
  slug: "admin",
  description: "Everything.",
});
const editor = makeRole({
  id: 2,
  name: "Editor",
  slug: "editor",
  description: null,
});
const viewer = makeRole({ id: 3, name: "Viewer", slug: "viewer" });

function renderDialog(
  props: Partial<Parameters<typeof UserRolesDialog>[0]> = {},
) {
  const onSaved = vi.fn();
  render(
    <>
      <UserRolesDialog
        token={TOKEN}
        user={user}
        trigger={<button type="button">Roles</button>}
        onSaved={onSaved}
        {...props}
      />
      <Toaster />
    </>,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(screen.getByRole("button", { name: "Roles" }));
  return screen.findByRole("dialog");
}

describe("UserRolesDialog", () => {
  it("loads every role and checks the ones the user already has", async () => {
    const requested: string[] = [];
    server.use(
      http.get(apiUrl("/v1/roles"), ({ request }) => {
        requested.push(request.url);
        return HttpResponse.json({ data: [admin, editor, viewer] });
      }),
      getJson(`/v1/users/${user.username}/roles`, { data: [editor] }),
    );
    renderDialog();

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("Roles for Ada Lovelace");
    expect(
      await screen.findByRole("checkbox", { name: "Editor" }),
    ).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Admin" })).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Viewer" })).not.toBeChecked();
    expect(screen.getByText("Everything.")).toBeInTheDocument();
    expect(new URL(requested[0] ?? "").searchParams.get("limit")).toBe("100");
  });

  it("replaces the user's roles with the checked ones and reports the save", async () => {
    let body: unknown;
    let url = "";
    server.use(
      getJson("/v1/roles", { data: [admin, editor, viewer] }),
      getJson(`/v1/users/${user.username}/roles`, { data: [editor] }),
      http.put(
        apiUrl(`/v1/users/${user.username}/roles`),
        async ({ request }) => {
          url = request.url;
          body = await request.json();
          return HttpResponse.json({ data: [viewer] });
        },
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.click(
      await screen.findByRole("checkbox", { name: "Editor" }),
    );
    await userEvent.click(screen.getByRole("checkbox", { name: "Viewer" }));
    await userEvent.click(screen.getByRole("button", { name: "Save roles" }));

    expect(
      await screen.findByText("Roles updated for Ada Lovelace"),
    ).toBeInTheDocument();
    expect(url).toBe(apiUrl(`/v1/users/${user.username}/roles`));
    expect(body).toEqual({ role_ids: [viewer.id] });
    expect(onSaved).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("can remove every role, sending an empty list", async () => {
    let body: unknown;
    server.use(
      getJson("/v1/roles", { data: [editor] }),
      getJson(`/v1/users/${user.username}/roles`, { data: [editor] }),
      http.put(
        apiUrl(`/v1/users/${user.username}/roles`),
        async ({ request }) => {
          body = await request.json();
          return HttpResponse.json({ data: [] });
        },
      ),
    );
    renderDialog();
    await openDialog();

    await userEvent.click(
      await screen.findByRole("checkbox", { name: "Editor" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Save roles" }));

    await waitFor(() => {
      expect(body).toEqual({ role_ids: [] });
    });
  });

  it("shows an empty dialog when there are no roles to choose from", async () => {
    server.use(
      getJson("/v1/roles", { data: [] }),
      getJson(`/v1/users/${user.username}/roles`, { data: [] }),
      jsonHandler("put", `/v1/users/${user.username}/roles`, { data: [] }),
    );
    renderDialog();
    await openDialog();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Save roles" })).toBeEnabled();
    });
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  });

  it("closes and shows the error when the roles cannot be loaded", async () => {
    server.use(
      jsonHandler(
        "get",
        "/v1/roles",
        errorBody("server_error", "Roles are unavailable."),
        500,
      ),
      getJson(`/v1/users/${user.username}/roles`, { data: [] }),
    );
    const { onSaved } = renderDialog();

    await userEvent.click(screen.getByRole("button", { name: "Roles" }));

    expect(
      await screen.findByText("Roles are unavailable."),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(onSaved).not.toHaveBeenCalled();
  });

  it("keeps the dialog open and shows the error when the save fails", async () => {
    server.use(
      getJson("/v1/roles", { data: [admin, editor] }),
      getJson(`/v1/users/${user.username}/roles`, { data: [] }),
      jsonHandler(
        "put",
        `/v1/users/${user.username}/roles`,
        errorBody("validation_error", "Choose a valid role."),
        422,
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.click(
      await screen.findByRole("checkbox", { name: "Admin" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Save roles" }));

    expect(await screen.findByText("Choose a valid role.")).toBeInTheDocument();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(onSaved).not.toHaveBeenCalled();
  });

  it("disables the controls while the roles are loading and while saving", async () => {
    let releaseRoles!: () => void;
    const rolesLoaded = new Promise<void>((resolve) => {
      releaseRoles = resolve;
    });
    let releaseSave!: () => void;
    const saveFinished = new Promise<void>((resolve) => {
      releaseSave = resolve;
    });
    server.use(
      http.get(apiUrl("/v1/roles"), async () => {
        await rolesLoaded;
        return HttpResponse.json({ data: [editor] });
      }),
      getJson(`/v1/users/${user.username}/roles`, { data: [] }),
      http.put(apiUrl(`/v1/users/${user.username}/roles`), async () => {
        await saveFinished;
        return HttpResponse.json({ data: [] });
      }),
    );
    const { onSaved } = renderDialog();
    await userEvent.click(screen.getByRole("button", { name: "Roles" }));

    const save = await screen.findByRole("button", { name: "Save roles" });
    expect(save).toBeDisabled();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();

    releaseRoles();
    await userEvent.click(
      await screen.findByRole("checkbox", { name: "Editor" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Save roles" }));
    expect(
      await screen.findByRole("button", { name: "Save roles" }),
    ).toBeDisabled();

    releaseSave();
    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
  });

  it("closes without saving when the user cancels", async () => {
    let saves = 0;
    server.use(
      getJson("/v1/roles", { data: [editor] }),
      getJson(`/v1/users/${user.username}/roles`, { data: [] }),
      http.put(apiUrl(`/v1/users/${user.username}/roles`), () => {
        saves += 1;
        return HttpResponse.json({ data: [] });
      }),
    );
    renderDialog();
    await openDialog();

    await userEvent.click(
      await screen.findByRole("checkbox", { name: "Editor" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(saves).toBe(0);
  });
});
