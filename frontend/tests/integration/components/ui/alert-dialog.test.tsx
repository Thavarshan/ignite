import { createRef, useState } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogMedia,
  AlertDialogOverlay,
  AlertDialogPortal,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";

function DeleteConfirm({
  onConfirm,
  onCancel,
  size,
}: {
  onConfirm?: () => void;
  onCancel?: () => void;
  size?: "default" | "sm";
}) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <button type="button">Delete</button>
      </AlertDialogTrigger>
      <AlertDialogContent size={size}>
        <AlertDialogHeader>
          <AlertDialogMedia>
            <svg aria-hidden="true" />
          </AlertDialogMedia>
          <AlertDialogTitle>Delete this file?</AlertDialogTitle>
          <AlertDialogDescription>
            This cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel onClick={onCancel}>Keep it</AlertDialogCancel>
          <AlertDialogAction variant="destructive" onClick={onConfirm}>
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

describe("AlertDialog", () => {
  it("opens from the trigger as an alert dialog with its title and description", async () => {
    render(<DeleteConfirm />);

    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));

    const dialog = await screen.findByRole("alertdialog", {
      name: "Delete this file?",
    });
    expect(dialog).toHaveAttribute("data-slot", "alert-dialog-content");
    expect(dialog).toHaveAttribute("data-size", "default");
    expect(dialog).toHaveAccessibleDescription("This cannot be undone.");
  });

  it("renders the slot attributes on each part", async () => {
    render(<DeleteConfirm />);

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await screen.findByRole("alertdialog");

    expect(screen.getByText("Delete this file?")).toHaveAttribute(
      "data-slot",
      "alert-dialog-title",
    );
    expect(screen.getByText("This cannot be undone.")).toHaveAttribute(
      "data-slot",
      "alert-dialog-description",
    );
    expect(screen.getByText("Delete this file?").parentElement).toHaveAttribute(
      "data-slot",
      "alert-dialog-header",
    );
    expect(screen.getByRole("button", { name: "Keep it" })).toHaveAttribute(
      "data-slot",
      "alert-dialog-cancel",
    );
    expect(screen.getByRole("button", { name: "Delete" })).toHaveAttribute(
      "data-slot",
      "alert-dialog-action",
    );
  });

  it("closes without confirming when the cancel button is pressed", async () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(<DeleteConfirm onConfirm={onConfirm} onCancel={onCancel} />);

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Keep it" }),
    );

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(onConfirm).not.toHaveBeenCalled();
  });

  it("runs the action handler and closes when confirmed", async () => {
    const onConfirm = vi.fn();
    render(<DeleteConfirm onConfirm={onConfirm} />);

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete" }),
    );

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("closes on Escape without an explicit button press", async () => {
    render(<DeleteConfirm />);

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await screen.findByRole("alertdialog");

    await userEvent.keyboard("{Escape}");

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
  });

  it("uses the small size when requested", async () => {
    render(<DeleteConfirm size="sm" />);

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));

    expect(await screen.findByRole("alertdialog")).toHaveAttribute(
      "data-size",
      "sm",
    );
  });

  it("styles the action and cancel buttons with the button variants", () => {
    render(
      <AlertDialog defaultOpen>
        <AlertDialogContent>
          <AlertDialogTitle>Styles</AlertDialogTitle>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction>Confirm</AlertDialogAction>
            <AlertDialogAction variant="ghost" size="sm" className="action-x">
              Ghost
            </AlertDialogAction>
            <AlertDialogCancel
              variant="secondary"
              size="lg"
              className="cancel-x"
            >
              Secondary
            </AlertDialogCancel>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>,
    );

    const cancel = screen.getByRole("button", { name: "Cancel" });
    expect(cancel).toHaveAttribute("data-variant", "outline");
    expect(cancel).toHaveAttribute("data-size", "default");

    const confirm = screen.getByRole("button", { name: "Confirm" });
    expect(confirm).toHaveAttribute("data-variant", "default");

    const ghost = screen.getByRole("button", { name: "Ghost" });
    expect(ghost).toHaveAttribute("data-variant", "ghost");
    expect(ghost).toHaveAttribute("data-size", "sm");
    expect(ghost).toHaveClass("action-x");

    const secondary = screen.getByRole("button", { name: "Secondary" });
    expect(secondary).toHaveAttribute("data-variant", "secondary");
    expect(secondary).toHaveAttribute("data-size", "lg");
    expect(secondary).toHaveClass("cancel-x");
  });

  it("merges custom classes on the header, footer, title, description and media", () => {
    render(
      <AlertDialog defaultOpen>
        <AlertDialogContent className="content-x">
          <AlertDialogHeader className="header-x" data-testid="header">
            <AlertDialogMedia className="media-x" data-testid="media">
              <svg aria-hidden="true" />
            </AlertDialogMedia>
            <AlertDialogTitle className="title-x">Title</AlertDialogTitle>
            <AlertDialogDescription className="desc-x">
              Desc
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter className="footer-x" data-testid="footer" />
        </AlertDialogContent>
      </AlertDialog>,
    );

    expect(screen.getByRole("alertdialog")).toHaveClass("content-x");
    expect(screen.getByTestId("header")).toHaveClass("header-x");
    expect(screen.getByTestId("media")).toHaveAttribute(
      "data-slot",
      "alert-dialog-media",
    );
    expect(screen.getByTestId("media")).toHaveClass("media-x", "size-10");
    expect(screen.getByText("Title")).toHaveClass("title-x");
    expect(screen.getByText("Desc")).toHaveClass("desc-x");
    expect(screen.getByTestId("footer")).toHaveClass("footer-x", "border-t");
  });

  it("renders the overlay through the portal, controlled by the parent", async () => {
    function Controlled() {
      const [open, setOpen] = useState(false);
      return (
        <>
          <button
            type="button"
            onClick={() => {
              setOpen(true);
            }}
          >
            Open controlled
          </button>
          <AlertDialog open={open} onOpenChange={setOpen}>
            <AlertDialogPortal>
              <AlertDialogOverlay className="overlay-x" data-testid="overlay" />
              <AlertDialogContent>
                <AlertDialogTitle>Controlled alert</AlertDialogTitle>
                <AlertDialogFooter>
                  <AlertDialogCancel>Dismiss</AlertDialogCancel>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialogPortal>
          </AlertDialog>
        </>
      );
    }
    render(<Controlled />);

    await userEvent.click(
      screen.getByRole("button", { name: "Open controlled" }),
    );

    const overlay = await screen.findByTestId("overlay");
    expect(overlay).toHaveAttribute("data-slot", "alert-dialog-overlay");
    expect(overlay).toHaveClass("overlay-x", "fixed");

    await userEvent.click(screen.getByRole("button", { name: "Dismiss" }));

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    });
  });

  it("forwards refs to the trigger, content and action elements", () => {
    const triggerRef = createRef<HTMLButtonElement>();
    const contentRef = createRef<HTMLDivElement>();
    const actionRef = createRef<HTMLButtonElement>();
    render(
      <AlertDialog defaultOpen>
        <AlertDialogTrigger ref={triggerRef}>Open</AlertDialogTrigger>
        <AlertDialogContent ref={contentRef}>
          <AlertDialogTitle>Refs</AlertDialogTitle>
          <AlertDialogAction ref={actionRef}>Go</AlertDialogAction>
        </AlertDialogContent>
      </AlertDialog>,
    );

    expect(triggerRef.current).toHaveAttribute(
      "data-slot",
      "alert-dialog-trigger",
    );
    expect(contentRef.current).toBe(screen.getByRole("alertdialog"));
    expect(actionRef.current).toBe(screen.getByRole("button", { name: "Go" }));
  });
});
