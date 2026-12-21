import { createRef, useState } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogOverlay,
  DialogPortal,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

function RenameDialog({
  onOpenChange,
  showCloseButton,
}: {
  onOpenChange?: (open: boolean) => void;
  showCloseButton?: boolean;
}) {
  return (
    <Dialog onOpenChange={onOpenChange}>
      <DialogTrigger asChild>
        <button type="button">Rename</button>
      </DialogTrigger>
      <DialogContent showCloseButton={showCloseButton}>
        <DialogHeader>
          <DialogTitle>Rename project</DialogTitle>
          <DialogDescription>Pick a new name.</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <DialogClose asChild>
            <button type="button">Done</button>
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

describe("Dialog", () => {
  it("stays closed until the trigger is clicked", async () => {
    render(<RenameDialog />);

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));

    const dialog = await screen.findByRole("dialog", {
      name: "Rename project",
    });
    expect(dialog).toHaveAttribute("data-slot", "dialog-content");
    expect(dialog).toHaveAccessibleDescription("Pick a new name.");
  });

  it("renders the title, description and header/footer slots", async () => {
    render(<RenameDialog />);

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));

    expect(await screen.findByText("Rename project")).toHaveAttribute(
      "data-slot",
      "dialog-title",
    );
    expect(screen.getByText("Pick a new name.")).toHaveAttribute(
      "data-slot",
      "dialog-description",
    );
    expect(screen.getByText("Rename project").parentElement).toHaveAttribute(
      "data-slot",
      "dialog-header",
    );
    expect(
      screen.getByRole("button", { name: "Done" }).parentElement,
    ).toHaveAttribute("data-slot", "dialog-footer");
  });

  it("shows a close button by default that closes the dialog", async () => {
    const onOpenChange = vi.fn();
    render(<RenameDialog onOpenChange={onOpenChange} />);

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));
    const close = await screen.findByRole("button", { name: "Close" });
    expect(close).toHaveAttribute("data-slot", "dialog-close");
    expect(close).toHaveClass("absolute", "top-2", "right-2");

    await userEvent.click(close);

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(onOpenChange).toHaveBeenLastCalledWith(false);
  });

  it("omits the corner close button when showCloseButton is false", async () => {
    render(<RenameDialog showCloseButton={false} />);

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));
    await screen.findByRole("dialog");

    expect(
      screen.queryByRole("button", { name: "Close" }),
    ).not.toBeInTheDocument();
  });

  it("closes when a DialogClose inside the content is clicked", async () => {
    render(<RenameDialog showCloseButton={false} />);

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));
    await userEvent.click(await screen.findByRole("button", { name: "Done" }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("closes when Escape is pressed", async () => {
    render(<RenameDialog />);

    await userEvent.click(screen.getByRole("button", { name: "Rename" }));
    await screen.findByRole("dialog");

    await userEvent.keyboard("{Escape}");

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("supports a controlled open state", async () => {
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
            Open from outside
          </button>
          <p>{open ? "open" : "closed"}</p>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogContent showCloseButton={false}>
              <DialogTitle>Controlled</DialogTitle>
            </DialogContent>
          </Dialog>
        </>
      );
    }
    render(<Controlled />);

    await userEvent.click(
      screen.getByRole("button", { name: "Open from outside" }),
    );

    expect(
      await screen.findByRole("dialog", { name: "Controlled" }),
    ).toBeInTheDocument();
    expect(screen.getByText("open")).toBeInTheDocument();

    await userEvent.keyboard("{Escape}");

    await waitFor(() => {
      expect(screen.getByText("closed")).toBeInTheDocument();
    });
  });

  it("renders the overlay, content and portal outside the container", async () => {
    const { container } = render(
      <Dialog defaultOpen>
        <DialogPortal>
          <DialogOverlay className="overlay-x" data-testid="overlay" />
          <DialogContent className="content-x" showCloseButton={false}>
            <DialogTitle>Portalled</DialogTitle>
          </DialogContent>
        </DialogPortal>
      </Dialog>,
    );

    const overlay = await screen.findByTestId("overlay");
    expect(overlay).toHaveAttribute("data-slot", "dialog-overlay");
    expect(overlay).toHaveClass("overlay-x", "fixed", "inset-0");
    expect(container).toBeEmptyDOMElement();
    expect(screen.getByRole("dialog")).toHaveClass("content-x", "fixed");
  });

  it("merges custom classes on the title, description, header and footer", () => {
    render(
      <Dialog defaultOpen>
        <DialogContent showCloseButton={false}>
          <DialogHeader className="header-x" data-testid="header">
            <DialogTitle className="title-x">T</DialogTitle>
            <DialogDescription className="desc-x">D</DialogDescription>
          </DialogHeader>
          <DialogFooter className="footer-x" data-testid="footer" />
        </DialogContent>
      </Dialog>,
    );

    expect(screen.getByTestId("header")).toHaveClass("header-x", "flex");
    expect(screen.getByText("T")).toHaveClass("title-x", "font-medium");
    expect(screen.getByText("D")).toHaveClass("desc-x");
    expect(screen.getByTestId("footer")).toHaveClass("footer-x", "border-t");
  });

  it("renders a Close button in the footer when showCloseButton is set", async () => {
    render(
      <Dialog defaultOpen>
        <DialogContent showCloseButton={false}>
          <DialogTitle>Footer close</DialogTitle>
          <DialogFooter showCloseButton />
        </DialogContent>
      </Dialog>,
    );

    await userEvent.click(await screen.findByRole("button", { name: "Close" }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("forwards refs and passes props to the trigger and content", async () => {
    const triggerRef = createRef<HTMLButtonElement>();
    const contentRef = createRef<HTMLDivElement>();
    render(
      <Dialog>
        <DialogTrigger ref={triggerRef} className="trigger-x">
          Open
        </DialogTrigger>
        <DialogContent ref={contentRef}>
          <DialogTitle>Refs</DialogTitle>
        </DialogContent>
      </Dialog>,
    );

    const trigger = screen.getByRole("button", { name: "Open" });
    expect(triggerRef.current).toBe(trigger);
    expect(trigger).toHaveAttribute("data-slot", "dialog-trigger");
    expect(trigger).toHaveClass("trigger-x");

    await userEvent.click(trigger);

    await screen.findByRole("dialog");
    expect(contentRef.current).toBe(screen.getByRole("dialog"));
  });
});
