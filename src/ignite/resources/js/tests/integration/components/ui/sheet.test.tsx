import { createRef, useState } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";

function FiltersSheet({
  side,
  showCloseButton,
  onClose,
}: {
  side?: "top" | "right" | "bottom" | "left";
  showCloseButton?: boolean;
  onClose?: () => void;
}) {
  return (
    <Sheet>
      <SheetTrigger asChild>
        <button type="button">Filters</button>
      </SheetTrigger>
      <SheetContent side={side} showCloseButton={showCloseButton}>
        <SheetHeader>
          <SheetTitle>Filter results</SheetTitle>
          <SheetDescription>Narrow the list down.</SheetDescription>
        </SheetHeader>
        <SheetFooter>
          <SheetClose asChild>
            <button type="button" onClick={onClose}>
              Apply
            </button>
          </SheetClose>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}

describe("Sheet", () => {
  it("opens from the trigger into a dialog with a title and description", async () => {
    render(<FiltersSheet />);

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));

    const sheet = await screen.findByRole("dialog", { name: "Filter results" });
    expect(sheet).toHaveAttribute("data-slot", "sheet-content");
    expect(sheet).toHaveAccessibleDescription("Narrow the list down.");
    expect(screen.getByText("Filter results")).toHaveAttribute(
      "data-slot",
      "sheet-title",
    );
    expect(screen.getByText("Narrow the list down.")).toHaveAttribute(
      "data-slot",
      "sheet-description",
    );
  });

  it("slides in from the right by default", async () => {
    render(<FiltersSheet />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));

    const sheet = await screen.findByRole("dialog");
    expect(sheet).toHaveAttribute("data-side", "right");
  });

  it.each([
    ["top", "border-b"],
    ["bottom", "border-t"],
    ["left", "border-r"],
  ] as const)("slides in from the %s edge", async (side, expectedClass) => {
    render(<FiltersSheet side={side} />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));

    const sheet = await screen.findByRole("dialog");
    expect(sheet).toHaveAttribute("data-side", side);
    expect(sheet.className).toContain(`data-[side=${side}]:${expectedClass}`);
  });

  it("shows a corner close button that dismisses the sheet", async () => {
    render(<FiltersSheet />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));
    const close = await screen.findByRole("button", { name: "Close" });
    expect(close).toHaveAttribute("data-slot", "sheet-close");
    expect(close).toHaveClass("absolute", "top-3", "right-3");

    await userEvent.click(close);

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("omits the corner close button when showCloseButton is false", async () => {
    render(<FiltersSheet showCloseButton={false} />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));
    await screen.findByRole("dialog");

    expect(
      screen.queryByRole("button", { name: "Close" }),
    ).not.toBeInTheDocument();
  });

  it("closes when a SheetClose inside the content is clicked", async () => {
    const onClose = vi.fn();
    render(<FiltersSheet showCloseButton={false} onClose={onClose} />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));
    await userEvent.click(await screen.findByRole("button", { name: "Apply" }));

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("closes on Escape", async () => {
    render(<FiltersSheet />);

    await userEvent.click(screen.getByRole("button", { name: "Filters" }));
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
            Open panel
          </button>
          <p>{open ? "panel open" : "panel closed"}</p>
          <Sheet open={open} onOpenChange={setOpen}>
            <SheetContent showCloseButton={false}>
              <SheetTitle>Controlled panel</SheetTitle>
            </SheetContent>
          </Sheet>
        </>
      );
    }
    render(<Controlled />);

    await userEvent.click(screen.getByRole("button", { name: "Open panel" }));

    expect(
      await screen.findByRole("dialog", { name: "Controlled panel" }),
    ).toBeInTheDocument();
    expect(screen.getByText("panel open")).toBeInTheDocument();

    await userEvent.keyboard("{Escape}");

    await waitFor(() => {
      expect(screen.getByText("panel closed")).toBeInTheDocument();
    });
  });

  it("renders an overlay with its own slot and classes", () => {
    render(
      <Sheet defaultOpen>
        <SheetContent showCloseButton={false}>
          <SheetTitle>Overlay</SheetTitle>
        </SheetContent>
      </Sheet>,
    );

    const overlay = document.querySelector('[data-slot="sheet-overlay"]');
    expect(overlay).toBeInTheDocument();
    expect(overlay).toHaveClass("fixed", "inset-0");
  });

  it("merges custom classes on the content, header, footer, title and description", () => {
    render(
      <Sheet defaultOpen>
        <SheetContent className="content-x" showCloseButton={false}>
          <SheetHeader className="header-x" data-testid="header">
            <SheetTitle className="title-x">Title</SheetTitle>
            <SheetDescription className="desc-x">Desc</SheetDescription>
          </SheetHeader>
          <SheetFooter className="footer-x" data-testid="footer" />
        </SheetContent>
      </Sheet>,
    );

    expect(screen.getByRole("dialog")).toHaveClass("content-x", "z-50");
    expect(screen.getByTestId("header")).toHaveClass("header-x", "p-4");
    expect(screen.getByText("Title")).toHaveClass("title-x", "font-medium");
    expect(screen.getByText("Desc")).toHaveClass("desc-x");
    expect(screen.getByTestId("footer")).toHaveClass("footer-x", "mt-auto");
  });

  it("forwards refs to the trigger and content", async () => {
    const triggerRef = createRef<HTMLButtonElement>();
    const contentRef = createRef<HTMLDivElement>();
    render(
      <Sheet>
        <SheetTrigger ref={triggerRef} className="trigger-x">
          Open
        </SheetTrigger>
        <SheetContent ref={contentRef}>
          <SheetTitle>Refs</SheetTitle>
        </SheetContent>
      </Sheet>,
    );

    const trigger = screen.getByRole("button", { name: "Open" });
    expect(triggerRef.current).toBe(trigger);
    expect(trigger).toHaveAttribute("data-slot", "sheet-trigger");
    expect(trigger).toHaveClass("trigger-x");

    await userEvent.click(trigger);

    await screen.findByRole("dialog");
    expect(contentRef.current).toBe(screen.getByRole("dialog"));
  });
});
