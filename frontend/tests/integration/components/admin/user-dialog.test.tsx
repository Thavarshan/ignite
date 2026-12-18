import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { UserDialog } from "@/components/admin/user-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

const user = makeUser({
  id: 4,
  name: "Ada Lovelace",
  username: "ada-lovelace",
  email: "ada@example.com",
});

function renderDialog(props: Partial<Parameters<typeof UserDialog>[0]> = {}) {
  const onSaved = vi.fn();
  render(
    <>
      <UserDialog
        token={TOKEN}
        user={user}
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

describe("UserDialog", () => {
  it("starts from the user's current name and email", async () => {
    renderDialog();
    const dialog = await openDialog();

    expect(dialog).toHaveAccessibleName("Edit Ada Lovelace");
    expect(screen.getByLabelText("Name")).toHaveValue("Ada Lovelace");
    expect(screen.getByLabelText("Email")).toHaveValue("ada@example.com");
  });

  it("saves trimmed values, toasts, and closes", async () => {
    let body: unknown;
    let url = "";
    server.use(
      http.put(apiUrl(`/v1/users/${user.username}`), async ({ request }) => {
        url = request.url;
        body = await request.json();
        return HttpResponse.json({
          ...user,
          name: "Ada King",
          email: "ada.king@example.com",
        });
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "  Ada King ");
    await userEvent.clear(screen.getByLabelText("Email"));
    await userEvent.type(
      screen.getByLabelText("Email"),
      " ada.king@example.com ",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save user" }));

    expect(await screen.findByText("Updated ada-lovelace")).toBeInTheDocument();
    expect(url).toBe(apiUrl(`/v1/users/${user.username}`));
    expect(body).toEqual({
      name: "Ada King",
      email: "ada.king@example.com",
    });
    expect(onSaved).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("discards unsaved changes when the dialog is cancelled", async () => {
    renderDialog();
    await openDialog();

    await userEvent.type(screen.getByLabelText("Name"), " Lovelace");
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByLabelText("Name")).toHaveValue("Ada Lovelace");
  });

  it("keeps save disabled while the name or email is blank", async () => {
    renderDialog();
    await openDialog();
    const submit = screen.getByRole("button", { name: "Save user" });
    expect(submit).toBeEnabled();

    await userEvent.clear(screen.getByLabelText("Name"));
    expect(submit).toBeDisabled();

    await userEvent.type(screen.getByLabelText("Name"), "Ada");
    await userEvent.clear(screen.getByLabelText("Email"));
    expect(submit).toBeDisabled();

    await userEvent.type(screen.getByLabelText("Email"), "ada@example.com");
    expect(submit).toBeEnabled();
  });

  it("shows the API error as a toast and keeps the dialog open", async () => {
    server.use(
      jsonHandler(
        "put",
        `/v1/users/${user.username}`,
        errorBody("validation_error", "That email is already in use."),
        422,
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.click(screen.getByRole("button", { name: "Save user" }));

    expect(
      await screen.findByText("That email is already in use."),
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
      http.put(apiUrl(`/v1/users/${user.username}`), async () => {
        await finished;
        return HttpResponse.json(user);
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await userEvent.click(screen.getByRole("button", { name: "Save user" }));

    expect(
      await screen.findByRole("button", { name: "Save user" }),
    ).toBeDisabled();

    release();
    await waitFor(() => {
      expect(onSaved).toHaveBeenCalledTimes(1);
    });
  });
});
