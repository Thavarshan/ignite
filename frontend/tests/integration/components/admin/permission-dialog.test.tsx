import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { PermissionDialog } from "@/components/admin/permission-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makePermission } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const permission = makePermission({
  id: 7,
  name: "threads:read",
  description: "Read threads.",
});

function renderDialog(
  props: Partial<Parameters<typeof PermissionDialog>[0]> = {},
) {
  const onSaved = vi.fn();
  render(
    <>
      <PermissionDialog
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

describe("PermissionDialog", () => {
  it("creates a permission, sends null for a blank description, and reports it", async () => {
    const created = makePermission({ id: 9, name: "threads:create" });
    let body: unknown;
    let authorization: string | null = null;
    server.use(
      http.post(apiUrl("/v1/permissions"), async ({ request }) => {
        body = await request.json();
        authorization = request.headers.get("Authorization");
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("New permission");
    await userEvent.type(screen.getByLabelText("Name"), " threads:create ");
    await userEvent.click(
      screen.getByRole("button", { name: "Create permission" }),
    );

    expect(await screen.findByText("Permission created")).toBeInTheDocument();
    expect(body).toEqual({ name: "threads:create", description: null });
    expect(authorization).toBe(`Bearer ${TOKEN}`);
    expect(onSaved).toHaveBeenCalledWith(created);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("keeps the create button disabled until the name looks like resource:action", async () => {
    renderDialog();
    await openDialog();
    const submit = screen.getByRole("button", { name: "Create permission" });
    expect(submit).toBeDisabled();

    const name = screen.getByLabelText("Name");
    await userEvent.type(name, "Threads Create");

    expect(
      screen.getByText(
        "Use lowercase letters and underscores on both sides of the colon.",
      ),
    ).toBeInTheDocument();
    expect(name).toHaveAttribute("aria-invalid", "true");
    expect(submit).toBeDisabled();

    await userEvent.clear(name);
    await userEvent.type(name, "threads:create");
    expect(submit).toBeEnabled();
    expect(name).toHaveAttribute("aria-invalid", "false");
    expect(
      screen.queryByText(
        "Use lowercase letters and underscores on both sides of the colon.",
      ),
    ).not.toBeInTheDocument();
  });

  it("edits an existing permission with the values it was opened with", async () => {
    const saved = makePermission({
      ...permission,
      description: "Read every thread.",
    });
    let body: unknown;
    let url = "";
    server.use(
      http.put(
        apiUrl(`/v1/permissions/${permission.id}`),
        async ({ request }) => {
          url = request.url;
          body = await request.json();
          return HttpResponse.json(saved);
        },
      ),
    );
    const { onSaved } = renderDialog({ permission });

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("Edit permission");
    expect(screen.getByLabelText("Name")).toHaveValue("threads:read");
    expect(screen.getByLabelText("Description")).toHaveValue("Read threads.");

    const description = screen.getByLabelText("Description");
    await userEvent.clear(description);
    await userEvent.type(description, "Read every thread.");
    await userEvent.click(
      screen.getByRole("button", { name: "Save permission" }),
    );

    expect(await screen.findByText("Permission updated")).toBeInTheDocument();
    expect(url).toBe(apiUrl(`/v1/permissions/${permission.id}`));
    expect(body).toEqual({
      name: "threads:read",
      description: "Read every thread.",
    });
    expect(onSaved).toHaveBeenCalledWith(saved);
  });

  it("resets unsaved edits when the dialog is reopened", async () => {
    renderDialog({ permission });
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), ":changed");
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByLabelText("Name")).toHaveValue("threads:read");
  });

  it("shows the API error as a toast and keeps the dialog open", async () => {
    server.use(
      jsonHandler(
        "post",
        "/v1/permissions",
        errorBody("duplicate", "That permission already exists."),
        409,
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), "threads:read");
    await userEvent.click(
      screen.getByRole("button", { name: "Create permission" }),
    );

    expect(
      await screen.findByText("That permission already exists."),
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
      http.post(apiUrl("/v1/permissions"), async () => {
        await finished;
        return HttpResponse.json(makePermission({ id: 10 }), { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();
    await userEvent.type(screen.getByLabelText("Name"), "threads:read");
    await userEvent.click(
      screen.getByRole("button", { name: "Create permission" }),
    );

    expect(
      await screen.findByRole("button", { name: "Create permission" }),
    ).toBeDisabled();

    release();
    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
  });
});
