import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { RoleDialog } from "@/components/admin/role-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makeRole } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const editor = makeRole({
  id: 2,
  name: "Editor",
  slug: "editor",
  description: "Edits content.",
});

function renderDialog(props: Partial<Parameters<typeof RoleDialog>[0]> = {}) {
  const onSaved = vi.fn();
  render(
    <>
      <RoleDialog
        token={TOKEN}
        trigger={<button type="button">Open</button>}
        onSaved={onSaved}
        {...props}
      />
      <Toaster />
    </>,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(screen.getByRole("button", { name: "Open" }));
  return screen.findByRole("dialog");
}

describe("RoleDialog", () => {
  it("creates a role with trimmed values and reports it", async () => {
    const created = makeRole({ id: 5, name: "Moderator", slug: "moderator" });
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/roles"), async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("New role");
    expect(
      screen.getByText(
        "Roles bundle permissions. Assign permissions on the role page.",
      ),
    ).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Name"), "  Moderator  ");
    await userEvent.click(screen.getByRole("button", { name: "Create role" }));

    expect(await screen.findByText("Role created")).toBeInTheDocument();
    expect(body).toEqual({ name: "Moderator", description: null });
    expect(onSaved).toHaveBeenCalledWith(created);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("sends the description when one is entered", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/roles"), async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(makeRole({ id: 6 }), { status: 201 });
      }),
    );
    renderDialog();
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), "Moderator");
    await userEvent.type(
      screen.getByLabelText("Description"),
      "  Keeps threads tidy.  ",
    );
    await userEvent.click(screen.getByRole("button", { name: "Create role" }));

    await waitFor(() => {
      expect(body).toEqual({
        name: "Moderator",
        description: "Keeps threads tidy.",
      });
    });
  });

  it("keeps submit disabled while the name is blank", async () => {
    renderDialog();
    await openDialog();

    const submit = screen.getByRole("button", { name: "Create role" });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Name"), "   ");
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Name"), "Moderator");
    expect(submit).toBeEnabled();
  });

  it("discards unsaved changes when the dialog is cancelled", async () => {
    renderDialog({ role: editor });
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), " Plus");
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByLabelText("Name")).toHaveValue("Editor");
  });

  it("edits an existing role and reports the save", async () => {
    const saved = makeRole({ ...editor, name: "Senior editor" });
    let body: unknown;
    let url = "";
    server.use(
      http.put(apiUrl(`/v1/roles/${editor.id}`), async ({ request }) => {
        url = request.url;
        body = await request.json();
        return HttpResponse.json(saved);
      }),
    );
    const { onSaved } = renderDialog({ role: editor });

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("Edit role");
    expect(
      screen.getByText(
        "Change the name or description. Permissions are set on the role page.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Name")).toHaveValue("Editor");
    expect(screen.getByLabelText("Description")).toHaveValue("Edits content.");

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "Senior editor");
    await userEvent.clear(screen.getByLabelText("Description"));
    await userEvent.click(screen.getByRole("button", { name: "Save role" }));

    expect(await screen.findByText("Role updated")).toBeInTheDocument();
    expect(url).toBe(apiUrl(`/v1/roles/${editor.id}`));
    expect(body).toEqual({ name: "Senior editor", description: null });
    expect(onSaved).toHaveBeenCalledWith(saved);
  });

  it("shows the API error as a toast and keeps the dialog open", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/roles",
        errorBody("duplicate", "A role with that name already exists."),
        409,
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), "Editor");
    await userEvent.click(screen.getByRole("button", { name: "Create role" }));

    expect(
      await screen.findByText("A role with that name already exists."),
    ).toBeInTheDocument();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(onSaved).not.toHaveBeenCalled();
  });

  it("disables submit while the save is in progress", async () => {
    let release!: () => void;
    const finished = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      http.post(apiUrl("/v1/roles"), async () => {
        await finished;
        return HttpResponse.json(makeRole({ id: 8 }), { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();
    await userEvent.type(screen.getByLabelText("Name"), "Moderator");
    await userEvent.click(screen.getByRole("button", { name: "Create role" }));

    expect(
      await screen.findByRole("button", { name: "Create role" }),
    ).toBeDisabled();

    release();
    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
  });
});
