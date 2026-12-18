import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { CopyButton } from "@/components/common/copy-button";
import { renderWithToaster } from "../forum/helpers";

describe("CopyButton", () => {
  it("copies the value and confirms with a toast", async () => {
    const user = userEvent.setup();
    renderWithToaster(<CopyButton value="https://x/y" label="Copy link" />);

    await user.click(screen.getByRole("button", { name: "Copy link" }));

    expect(await screen.findByText("Copy link copied")).toBeInTheDocument();
    expect(await navigator.clipboard.readText()).toBe("https://x/y");
  });

  it("reports a failure to copy", async () => {
    const user = userEvent.setup();
    renderWithToaster(<CopyButton value="x" label="Copy id" />);
    vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(
      new Error("denied"),
    );

    await user.click(screen.getByRole("button", { name: "Copy id" }));

    expect(
      await screen.findByText("Copy id could not be copied."),
    ).toBeInTheDocument();
  });
});
