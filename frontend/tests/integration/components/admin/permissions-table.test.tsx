import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { PermissionsTable } from "@/components/admin/permissions-table";
import { apiUrl } from "../../../support/api";
import { makePermission } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const readThreads = makePermission({
  id: 1,
  name: "threads:read",
  resource: "threads",
  action: "read",
  description: "Read threads.",
});
const createThreads = makePermission({
  id: 2,
  name: "threads:create",
  resource: "threads",
  action: "create",
  description: null,
});

function renderTable(
  props: Partial<Parameters<typeof PermissionsTable>[0]> = {},
) {
  const onDelete = vi.fn(() => Promise.resolve());
  const onSaved = vi.fn();
  render(
    <PermissionsTable
      permissions={[readThreads, createThreads]}
      token={TOKEN}
      canUpdate={false}
      canDelete={false}
      onDelete={onDelete}
      onSaved={onSaved}
      {...props}
    />,
  );
  return { onDelete, onSaved };
}

describe("PermissionsTable", () => {
  it("lists each permission with its resource, action, and description", () => {
    renderTable();

    expect(screen.getAllByRole("row")).toHaveLength(3);
    const row = screen.getByRole("row", { name: /threads:read/ });
    expect(within(row).getByText("threads:read")).toBeInTheDocument();
    expect(within(row).getByText("Read threads.")).toBeInTheDocument();
    expect(within(row).getByText("read")).toBeInTheDocument();
    const emptyRow = screen.getByRole("row", { name: /threads:create/ });
    expect(within(emptyRow).getByText("—")).toBeInTheDocument();
  });

  it("hides row actions when the user cannot update or delete", () => {
    renderTable({ canUpdate: false, canDelete: false });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("renders only the header when there are no permissions", () => {
    renderTable({ permissions: [] });

    expect(screen.getAllByRole("row")).toHaveLength(1);
  });

  it("edits a permission from its row and reports the save", async () => {
    let body: unknown;
    server.use(
      http.put(
        apiUrl(`/v1/permissions/${readThreads.id}`),
        async ({ request }) => {
          body = await request.json();
          return HttpResponse.json({ ...readThreads, description: "Read." });
        },
      ),
    );
    const { onSaved } = renderTable({ canUpdate: true });

    const row = screen.getByRole("row", { name: /threads:read/ });
    await userEvent.click(within(row).getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveAccessibleName("Edit permission");

    const description = within(dialog).getByLabelText("Description");
    await userEvent.clear(description);
    await userEvent.type(description, "Read.");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save permission" }),
    );

    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
    expect(body).toEqual({ name: "threads:read", description: "Read." });
  });

  it("deletes a permission only after the user confirms", async () => {
    const { onDelete } = renderTable({ canDelete: true });

    const row = screen.getByRole("row", { name: /threads:create/ });
    await userEvent.click(within(row).getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(
      within(confirm).getByText("Delete threads:create?"),
    ).toBeInTheDocument();
    expect(
      within(confirm).getByText(
        "Roles that grant this permission will no longer grant it.",
      ),
    ).toBeInTheDocument();

    await userEvent.click(
      within(confirm).getByRole("button", { name: "Cancel" }),
    );
    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
    expect(onDelete).not.toHaveBeenCalled();

    await userEvent.click(within(row).getByRole("button", { name: "Delete" }));
    await userEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Delete",
      }),
    );
    await waitFor(() => {
      expect(onDelete).toHaveBeenCalledWith(createThreads.id);
    });
  });
});
