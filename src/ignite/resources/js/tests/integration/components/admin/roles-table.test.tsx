import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { RolesTable } from "@/components/admin/roles-table";
import { makeRole } from "../../../support/fixtures";
import { TOKEN } from "../../../support/session";

const editor = makeRole({
  id: 2,
  name: "Editor",
  slug: "editor",
  description: "Edits content.",
});
const viewer = makeRole({
  id: 3,
  name: "Viewer",
  slug: "viewer",
  description: null,
});

function renderTable(props: Partial<Parameters<typeof RolesTable>[0]> = {}) {
  const onDelete = vi.fn(() => Promise.resolve());
  const onSaved = vi.fn();
  render(
    <RolesTable
      roles={[editor, viewer]}
      token={TOKEN}
      canUpdate={false}
      canReadPermissions={false}
      canDelete={false}
      onDelete={onDelete}
      onSaved={onSaved}
      {...props}
    />,
  );
  return { onDelete, onSaved };
}

describe("RolesTable", () => {
  it("lists each role with its slug and description", () => {
    renderTable({ canReadPermissions: true });

    const editorRow = screen.getByRole("row", { name: /Editor/ });
    expect(within(editorRow).getByText("Editor")).toBeInTheDocument();
    expect(within(editorRow).getByText("editor")).toBeInTheDocument();
    expect(within(editorRow).getByText("Edits content.")).toBeInTheDocument();

    const viewerRow = screen.getByRole("row", { name: /Viewer/ });
    expect(within(viewerRow).getByText("—")).toBeInTheDocument();
  });

  it("hides edit, permissions, and delete actions without permission", () => {
    renderTable({ canUpdate: false, canDelete: false });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Permissions" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("shows edit and permission links only when each capability is available", () => {
    renderTable({ canUpdate: true, canReadPermissions: true });

    const row = screen.getByRole("row", { name: /Editor/ });
    expect(
      within(row).getByRole("button", { name: "Edit" }),
    ).toBeInTheDocument();
    expect(
      within(row).getByRole("link", { name: "Permissions" }),
    ).toHaveAttribute("href", "/admin/roles/2");
    expect(
      within(row).queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("keeps permission links hidden without permission-catalog access", () => {
    renderTable({ canUpdate: true, canReadPermissions: false });

    expect(screen.getAllByRole("button", { name: "Edit" })).toHaveLength(2);
    expect(
      screen.queryByRole("link", { name: "Permissions" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Editor" }),
    ).not.toBeInTheDocument();
  });

  it("deletes a role only after the user confirms", async () => {
    const { onDelete } = renderTable({ canDelete: true });

    const row = screen.getByRole("row", { name: /Viewer/ });
    await userEvent.click(within(row).getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(within(confirm).getByText("Delete Viewer?")).toBeInTheDocument();
    expect(
      within(confirm).getByText(
        "Users who hold this role lose the permissions it grants.",
      ),
    ).toBeInTheDocument();
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    await waitFor(() => {
      expect(onDelete).toHaveBeenCalledWith(viewer.id);
    });
  });

  it("renders only the header when there are no roles", () => {
    renderTable({ roles: [] });

    expect(screen.getAllByRole("row")).toHaveLength(1);
  });
});
