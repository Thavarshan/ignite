import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DeleteButton } from "@/components/common/delete-button";

describe("DeleteButton", () => {
  it("opens a confirmation dialog before deleting", async () => {
    const onConfirm = vi.fn(() => Promise.resolve());
    render(
      <DeleteButton
        title="Delete role?"
        description="Users with this role will lose its access."
        onConfirm={onConfirm}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));

    const dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("Delete role?");
    expect(dialog).toHaveTextContent(
      "Users with this role will lose its access.",
    );
    expect(onConfirm).not.toHaveBeenCalled();
  });

  it("runs onConfirm once the user confirms", async () => {
    const onConfirm = vi.fn(() => Promise.resolve());
    render(
      <DeleteButton
        title="Delete role?"
        description="Gone."
        onConfirm={onConfirm}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Delete" }),
    );

    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("does not run onConfirm when the user cancels", async () => {
    const onConfirm = vi.fn(() => Promise.resolve());
    render(
      <DeleteButton
        title="Delete role?"
        description="Gone."
        onConfirm={onConfirm}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Cancel" }),
    );

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
    expect(onConfirm).not.toHaveBeenCalled();
  });
});
