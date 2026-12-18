import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { UserCreateDialog } from "@/components/admin/user-create-dialog";
import { Toaster } from "@/components/ui/sonner";
import { apiUrl, errorBody } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";

function renderDialog() {
  const onSaved = vi.fn();
  render(
    <>
      <UserCreateDialog
        token={TOKEN}
        trigger={<button type="button">Open</button>}
        onSaved={onSaved}
      />
      <Toaster />
    </>,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(screen.getByRole("button", { name: "Open" }));
  return screen.findByRole("dialog", { name: "New user" });
}

async function fill(name: string, email: string, password: string) {
  await userEvent.type(screen.getByLabelText("Name"), name);
  await userEvent.type(screen.getByLabelText("Email"), email);
  await userEvent.type(screen.getByLabelText("Password"), password);
}

describe("UserCreateDialog", () => {
  it("keeps Create user disabled until every field is valid", async () => {
    renderDialog();
    await openDialog();
    const submit = screen.getByRole("button", { name: "Create user" });
    expect(submit).toBeDisabled();

    await fill("Grace", "grace@example.com", "short");
    expect(submit).toBeDisabled();

    await userEvent.type(screen.getByLabelText("Password"), "-long-enough");
    expect(submit).toBeEnabled();
  });

  it("posts trimmed details, toasts, and reports the new user", async () => {
    const created = makeUser({
      id: 7,
      name: "Grace Hopper",
      username: "grace-hopper",
      email: "grace@example.com",
    });
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/users"), async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await fill("  Grace Hopper ", " grace@example.com ", "password123");
    await userEvent.click(screen.getByRole("button", { name: "Create user" }));

    expect(await screen.findByText("User created")).toBeInTheDocument();
    expect(body).toEqual({
      name: "Grace Hopper",
      email: "grace@example.com",
      password: "password123",
    });
    expect(onSaved).toHaveBeenCalledWith(created);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("shows the API message and stays open when the email is taken", async () => {
    server.use(
      http.post(apiUrl("/v1/users"), () =>
        HttpResponse.json(
          errorBody("validation_error", "The email has already been taken."),
          { status: 422 },
        ),
      ),
    );
    const { onSaved } = renderDialog();
    await openDialog();

    await fill("Grace", "ada@example.com", "password123");
    await userEvent.click(screen.getByRole("button", { name: "Create user" }));

    expect(
      await screen.findByText("The email has already been taken."),
    ).toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "New user" })).toBeVisible();
    expect(onSaved).not.toHaveBeenCalled();
  });
});
