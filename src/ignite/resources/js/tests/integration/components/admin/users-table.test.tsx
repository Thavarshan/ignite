import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { UsersTable } from "@/components/admin/users-table";
import { apiUrl, getJson } from "../../../support/api";
import { makeRole, makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const ada = makeUser({
  id: 1,
  name: "Ada Lovelace",
  username: "ada-lovelace",
  email: "ada@example.com",
});
const grace = makeUser({
  id: 2,
  name: "Grace Hopper",
  username: "grace-hopper",
  email: "grace@example.com",
});

function renderTable(props: Partial<Parameters<typeof UsersTable>[0]> = {}) {
  const onDelete = vi.fn(() => Promise.resolve());
  const onResendInvitation = vi.fn(() => Promise.resolve());
  const onSaved = vi.fn();
  render(
    <UsersTable
      users={[ada, grace]}
      token={TOKEN}
      canUpdate={false}
      canDelete={false}
      canInvite={false}
      canManageRoles={false}
      onDelete={onDelete}
      onResendInvitation={onResendInvitation}
      onSaved={onSaved}
      {...props}
    />,
  );
  return { onDelete, onResendInvitation, onSaved };
}

describe("UsersTable", () => {
  it("flags users who have not accepted their invitation", () => {
    renderTable({
      users: [makeUser({ name: "Pending Pat", invitation_pending: true })],
    });

    expect(screen.getByText("Invitation pending")).toBeInTheDocument();
  });

  it("explains an action in a tooltip on hover", async () => {
    renderTable({ canManageRoles: true });

    await userEvent.hover(screen.getAllByRole("button", { name: "Roles" })[0]);

    expect(
      (await screen.findAllByText("Choose which roles this user holds")).length,
    ).toBeGreaterThan(0);
  });

  it("lists each user with a profile link, email, and join date", () => {
    renderTable();

    const row = screen.getByRole("row", { name: /Ada Lovelace/ });
    expect(
      within(row).getByRole("link", { name: "Ada Lovelace" }),
    ).toHaveAttribute("href", "/users/ada-lovelace");
    expect(within(row).getByText("@ada-lovelace")).toBeInTheDocument();
    expect(within(row).getAllByText("ada@example.com")).toHaveLength(2);
    expect(row.querySelector("time")).toHaveAttribute(
      "datetime",
      ada.created_at,
    );
  });

  it("hides every action when the user cannot update or delete", () => {
    renderTable({ canUpdate: false, canDelete: false });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Roles" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("renders only the header when there are no users", () => {
    renderTable({ users: [] });

    expect(screen.getAllByRole("row")).toHaveLength(1);
  });

  it("offers edit and roles actions when the user can update", () => {
    renderTable({ canUpdate: true, canManageRoles: true });

    const row = screen.getByRole("row", { name: /Grace Hopper/ });
    expect(
      within(row).getByRole("button", { name: "Edit" }),
    ).toBeInTheDocument();
    expect(
      within(row).getByRole("button", { name: "Roles" }),
    ).toBeInTheDocument();
    expect(
      within(row).queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("edits a user from the row and reports the save", async () => {
    let body: unknown;
    server.use(
      http.put(apiUrl(`/v1/users/${ada.username}`), async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ ...ada, name: "Ada King" });
      }),
    );
    const { onSaved } = renderTable({ canUpdate: true });

    const row = screen.getByRole("row", { name: /Ada Lovelace/ });
    await userEvent.click(within(row).getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.clear(within(dialog).getByLabelText("Name"));
    await userEvent.type(within(dialog).getByLabelText("Name"), "Ada King");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save user" }),
    );

    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
    expect(body).toEqual({ name: "Ada King", email: "ada@example.com" });
  });

  it("opens the user's roles from the row and saves them", async () => {
    const editor = makeRole({ id: 2, name: "Editor", slug: "editor" });
    let body: unknown;
    server.use(
      getJson("/v1/roles", { data: [editor] }),
      getJson(`/v1/users/${grace.username}/roles`, { data: [] }),
      http.put(
        apiUrl(`/v1/users/${grace.username}/roles`),
        async ({ request }) => {
          body = await request.json();
          return HttpResponse.json({ data: [editor] });
        },
      ),
    );
    const { onSaved } = renderTable({ canManageRoles: true });

    const row = screen.getByRole("row", { name: /Grace Hopper/ });
    await userEvent.click(within(row).getByRole("button", { name: "Roles" }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveAccessibleName("Roles for Grace Hopper");
    await userEvent.click(
      await within(dialog).findByRole("checkbox", { name: "Editor" }),
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save roles" }),
    );

    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
    expect(body).toEqual({ role_ids: [editor.id] });
  });

  it("deletes a user only after the user confirms", async () => {
    const { onDelete } = renderTable({ canDelete: true });

    const row = screen.getByRole("row", { name: /Ada Lovelace/ });
    await userEvent.click(within(row).getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(
      within(confirm).getByText("Delete Ada Lovelace?"),
    ).toBeInTheDocument();
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    await waitFor(() => {
      expect(onDelete).toHaveBeenCalledWith(ada.username);
    });
  });

  it("offers a fresh invitation only to users who have not set a password", async () => {
    const pending = makeUser({
      id: 3,
      name: "Linus Pending",
      username: "linus-pending",
      email: "linus@example.com",
      invitation_pending: true,
    });
    const { onResendInvitation } = renderTable({
      users: [pending, grace],
      canInvite: true,
    });

    const row = screen.getByRole("row", { name: /Linus Pending/ });
    await userEvent.click(
      within(row).getByRole("button", { name: "Resend invitation" }),
    );
    expect(onResendInvitation).toHaveBeenCalledWith(pending);
    expect(
      within(screen.getByRole("row", { name: /Grace Hopper/ })).queryByRole(
        "button",
        { name: "Resend invitation" },
      ),
    ).not.toBeInTheDocument();
  });

  it("hides the resend action when the caller cannot invite", () => {
    renderTable({
      users: [makeUser({ id: 3, invitation_pending: true })],
      canInvite: false,
    });

    expect(
      screen.queryByRole("button", { name: "Resend invitation" }),
    ).not.toBeInTheDocument();
  });
});
