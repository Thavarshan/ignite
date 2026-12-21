import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { SubmitEvent } from "react";
import { describe, expect, it, vi } from "vitest";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";

interface RenderOptions {
  open?: boolean;
  submitDisabled?: boolean;
  contentClassName?: string;
}

function renderDialog({
  open = true,
  submitDisabled = false,
  contentClassName,
}: RenderOptions = {}) {
  const onOpenChange = vi.fn();
  const onSubmit = vi.fn((event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
  });
  render(
    <FormDialog
      open={open}
      onOpenChange={onOpenChange}
      trigger={<button type="button">New role</button>}
      title="Create role"
      description="Roles group permissions."
      submitLabel="Create"
      submitDisabled={submitDisabled}
      contentClassName={contentClassName}
      onSubmit={onSubmit}
    >
      <DialogField id="role-name" label="Role name">
        <Input id="role-name" name="name" />
      </DialogField>
    </FormDialog>,
  );
  return { onOpenChange, onSubmit };
}

describe("FormDialog", () => {
  it("asks to open when the trigger is pressed", async () => {
    const { onOpenChange } = renderDialog({ open: false });

    await userEvent.click(screen.getByRole("button", { name: "New role" }));

    expect(onOpenChange).toHaveBeenCalledWith(true);
  });

  it("shows the title, description and fields while open", () => {
    renderDialog();

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("Create role");
    expect(dialog).toHaveTextContent("Roles group permissions.");
    expect(screen.getByLabelText("Role name")).toBeInTheDocument();
  });

  it("stays hidden while closed", () => {
    renderDialog({ open: false });

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("applies the content class to the dialog", () => {
    renderDialog({ contentClassName: "sm:max-w-lg" });

    expect(screen.getByRole("dialog")).toHaveClass("sm:max-w-lg");
  });

  it("submits the form through onSubmit", async () => {
    const { onSubmit } = renderDialog();

    await userEvent.type(screen.getByLabelText("Role name"), "editors");
    await userEvent.click(screen.getByRole("button", { name: "Create" }));

    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it("disables the submit button when submitDisabled is set", () => {
    renderDialog({ submitDisabled: true });

    expect(screen.getByRole("button", { name: "Create" })).toBeDisabled();
  });

  it("asks to close when Cancel is pressed", async () => {
    const { onOpenChange, onSubmit } = renderDialog();

    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

    expect(onOpenChange).toHaveBeenCalledWith(false);
    expect(onSubmit).not.toHaveBeenCalled();
  });
});

describe("DialogField", () => {
  it("links the label to its control", () => {
    render(
      <DialogField id="channel-slug" label="Slug">
        <Input id="channel-slug" />
      </DialogField>,
    );

    expect(screen.getByLabelText("Slug")).toHaveAttribute("id", "channel-slug");
  });
});
