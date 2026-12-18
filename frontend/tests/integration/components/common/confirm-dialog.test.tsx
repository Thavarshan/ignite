import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ConfirmDialog } from "@/components/common/confirm-dialog";

function renderDialog(
  props: Partial<Parameters<typeof ConfirmDialog>[0]> = {},
) {
  const onConfirm = vi.fn();
  render(
    <ConfirmDialog
      trigger={<button type="button">Remove channel</button>}
      title="Remove this channel?"
      description="All threads in it will be lost."
      onConfirm={onConfirm}
      {...props}
    />,
  );
  return { onConfirm };
}

describe("ConfirmDialog", () => {
  it("shows nothing until the trigger is pressed", () => {
    renderDialog();

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("opens with the title, description and default Delete label", async () => {
    renderDialog();

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );

    const dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("Remove this channel?");
    expect(dialog).toHaveTextContent("All threads in it will be lost.");
    expect(screen.getByRole("button", { name: "Delete" })).toBeEnabled();
  });

  it("uses a custom confirm label", async () => {
    renderDialog({ confirmLabel: "Leave" });

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );

    expect(await screen.findByRole("button", { name: "Leave" })).toBeEnabled();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("closes without confirming when cancelled", async () => {
    const { onConfirm } = renderDialog();

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Cancel" }),
    );

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
    expect(onConfirm).not.toHaveBeenCalled();
  });

  it("calls onConfirm when the confirm button is pressed", async () => {
    const { onConfirm } = renderDialog();

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("accepts an async onConfirm", async () => {
    const onConfirm = vi.fn(() => Promise.resolve());
    render(
      <ConfirmDialog
        trigger={<button type="button">Remove channel</button>}
        title="Remove this channel?"
        description="All threads in it will be lost."
        onConfirm={onConfirm}
      />,
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("disables both buttons while a request is pending", async () => {
    const { onConfirm } = renderDialog({ pending: true });

    await userEvent.click(
      screen.getByRole("button", { name: "Remove channel" }),
    );

    expect(
      await screen.findByRole("button", { name: "Cancel" }),
    ).toBeDisabled();
    expect(screen.getByRole("button", { name: "Delete" })).toBeDisabled();
    expect(onConfirm).not.toHaveBeenCalled();
  });
});
