import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { PermissionDialog } from "@/components/admin/permission-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makePermission, permissionOptions } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const permission = makePermission({
  id: 7,
  name: "threads:read",
  description: "Read threads.",
});

function optionsHandler() {
  return http.get(apiUrl("/v1/permissions/options"), () =>
    HttpResponse.json(permissionOptions),
  );
}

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

async function chooseOption(field: string, option: string) {
  await userEvent.click(screen.getByRole("combobox", { name: field }));
  await userEvent.click(await screen.findByRole("option", { name: option }));
}

describe("PermissionDialog", () => {
  it("creates a permission from a chosen resource and action, and reports it", async () => {
    const created = makePermission({ id: 9, name: "threads:create" });
    let body: unknown;
    let authorization: string | null = null;
    server.use(
      optionsHandler(),
      http.post(apiUrl("/v1/permissions"), async ({ request }) => {
        body = await request.json();
        authorization = request.headers.get("Authorization");
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();

    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("New permission");
    await chooseOption("Resource", "threads");
    await chooseOption("Action", "Create");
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

  it("offers only the resources and actions the API lists", async () => {
    server.use(optionsHandler());
    renderDialog();
    await openDialog();

    await userEvent.click(screen.getByRole("combobox", { name: "Resource" }));
    const resources = await screen.findByRole("listbox");
    expect(
      within(resources)
        .getAllByRole("option")
        .map((option) => option.textContent),
    ).toEqual(permissionOptions.resources);
    await userEvent.keyboard("{Escape}");

    await userEvent.click(screen.getByRole("combobox", { name: "Action" }));
    const actions = await screen.findByRole("listbox");
    expect(
      within(actions)
        .getAllByRole("option")
        .map((option) => option.textContent),
    ).toEqual(["Read", "Create", "Edit", "Delete"]);
    await userEvent.keyboard("{Escape}");

    expect(screen.queryByLabelText("Name")).not.toBeInTheDocument();
  });

  it("keeps the create button disabled until both a resource and an action are chosen", async () => {
    server.use(optionsHandler());
    renderDialog();
    await openDialog();
    const submit = screen.getByRole("button", { name: "Create permission" });
    expect(submit).toBeDisabled();

    await chooseOption("Resource", "threads");
    expect(submit).toBeDisabled();

    await chooseOption("Action", "Read");
    expect(submit).toBeEnabled();
  });

  it("edits an existing permission with the resource and action it was opened with", async () => {
    const saved = makePermission({
      ...permission,
      description: "Read every thread.",
    });
    let body: unknown;
    let url = "";
    server.use(
      optionsHandler(),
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
    expect(
      screen.getByRole("combobox", { name: "Resource" }),
    ).toHaveTextContent("threads");
    expect(screen.getByRole("combobox", { name: "Action" })).toHaveTextContent(
      "Read",
    );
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
    server.use(optionsHandler());
    renderDialog({ permission });
    await openDialog();

    await chooseOption("Action", "Delete");
    await userEvent.type(screen.getByLabelText("Description"), " Changed.");
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: "Open" }));
    await screen.findByRole("dialog");
    expect(screen.getByRole("combobox", { name: "Action" })).toHaveTextContent(
      "Read",
    );
    expect(screen.getByLabelText("Description")).toHaveValue("Read threads.");
  });

  it("shows the API error as a toast and keeps the dialog open", async () => {
    server.use(
      optionsHandler(),
      jsonHandler(
        "post",
        "/v1/permissions",
        errorBody("duplicate", "That permission already exists."),
        409,
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await chooseOption("Resource", "threads");
    await chooseOption("Action", "Read");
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
      optionsHandler(),
      http.post(apiUrl("/v1/permissions"), async () => {
        await finished;
        return HttpResponse.json(makePermission({ id: 10 }), { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();
    await chooseOption("Resource", "threads");
    await chooseOption("Action", "Read");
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
