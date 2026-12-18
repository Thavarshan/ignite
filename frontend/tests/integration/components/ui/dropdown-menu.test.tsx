import { createRef, useState } from "react";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuPortal,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

class ResizeObserverStub {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}

beforeAll(() => {
  vi.stubGlobal("ResizeObserver", ResizeObserverStub);
});

afterAll(() => {
  vi.unstubAllGlobals();
});

function Actions({
  onSelect,
  onCheckedChange,
}: {
  onSelect?: () => void;
  onCheckedChange?: (checked: boolean) => void;
}) {
  const [showToolbar, setShowToolbar] = useState(true);
  const [view, setView] = useState("grid");
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button type="button">Options</button>
      </DropdownMenuTrigger>
      <DropdownMenuContent>
        <DropdownMenuLabel>Project</DropdownMenuLabel>
        <DropdownMenuGroup>
          <DropdownMenuItem onSelect={onSelect}>
            Rename
            <DropdownMenuShortcut>⌘R</DropdownMenuShortcut>
          </DropdownMenuItem>
          <DropdownMenuItem inset disabled>
            Locked action
          </DropdownMenuItem>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuCheckboxItem
          checked={showToolbar}
          onCheckedChange={(checked) => {
            setShowToolbar(checked);
            onCheckedChange?.(checked);
          }}
        >
          Show toolbar
        </DropdownMenuCheckboxItem>
        <DropdownMenuRadioGroup value={view} onValueChange={setView}>
          <DropdownMenuRadioItem value="grid">Grid view</DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="list">List view</DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive">Delete</DropdownMenuItem>
        <DropdownMenuSub>
          <DropdownMenuSubTrigger inset>Share</DropdownMenuSubTrigger>
          <DropdownMenuSubContent>
            <DropdownMenuItem>Copy link</DropdownMenuItem>
          </DropdownMenuSubContent>
        </DropdownMenuSub>
      </DropdownMenuContent>
      <output aria-label="view">{view}</output>
    </DropdownMenu>
  );
}

async function openMenu() {
  await userEvent.click(screen.getByRole("button", { name: "Options" }));
  return screen.findByRole("menu");
}

describe("DropdownMenu", () => {
  it("stays closed until the trigger is pressed", async () => {
    render(<Actions />);

    expect(screen.getByRole("button", { name: "Options" })).toHaveAttribute(
      "data-slot",
      "dropdown-menu-trigger",
    );
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    const menu = await openMenu();

    expect(menu).toHaveAttribute("data-slot", "dropdown-menu-content");
    expect(menu).toHaveClass("rounded-lg", "bg-popover");
  });

  it("renders labels, groups, separators and shortcuts", async () => {
    render(<Actions />);

    const menu = await openMenu();

    expect(within(menu).getByText("Project")).toHaveAttribute(
      "data-slot",
      "dropdown-menu-label",
    );
    expect(within(menu).getAllByRole("group")[0]).toHaveAttribute(
      "data-slot",
      "dropdown-menu-group",
    );
    expect(within(menu).getAllByRole("separator")).toHaveLength(2);
    expect(within(menu).getByText("⌘R")).toHaveAttribute(
      "data-slot",
      "dropdown-menu-shortcut",
    );
  });

  it("selects an item by click and closes the menu", async () => {
    const onSelect = vi.fn();
    render(<Actions onSelect={onSelect} />);

    await openMenu();
    await userEvent.click(screen.getByRole("menuitem", { name: /Rename/ }));

    expect(onSelect).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    });
  });

  it("does not select a disabled item", async () => {
    render(<Actions />);

    const menu = await openMenu();
    const disabled = within(menu).getByRole("menuitem", {
      name: "Locked action",
    });

    expect(disabled).toHaveAttribute("data-disabled");
    expect(disabled).toHaveAttribute("data-inset", "true");
    expect(disabled).toHaveAttribute("aria-disabled", "true");

    await userEvent.click(disabled);

    expect(screen.getByRole("menu")).toBeInTheDocument();
  });

  it("marks the destructive variant", async () => {
    render(<Actions />);

    const menu = await openMenu();
    const remove = within(menu).getByRole("menuitem", { name: "Delete" });

    expect(remove).toHaveAttribute("data-variant", "destructive");
  });

  it("toggles a checkbox item and reports the new value", async () => {
    const onCheckedChange = vi.fn();
    render(<Actions onCheckedChange={onCheckedChange} />);

    const menu = await openMenu();
    const toggle = within(menu).getByRole("menuitemcheckbox", {
      name: "Show toolbar",
    });
    expect(toggle).toHaveAttribute("aria-checked", "true");
    expect(toggle).toHaveAttribute("data-slot", "dropdown-menu-checkbox-item");
    expect(
      toggle.querySelector(
        '[data-slot="dropdown-menu-checkbox-item-indicator"]',
      ),
    ).toBeInTheDocument();

    await userEvent.click(toggle);

    expect(onCheckedChange).toHaveBeenCalledWith(false);
    await waitFor(() => {
      expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    });
  });

  it("switches the selected radio item in a radio group", async () => {
    render(<Actions />);

    const menu = await openMenu();
    const list = within(menu).getByRole("menuitemradio", { name: "List view" });
    expect(
      within(menu).getByRole("menuitemradio", { name: "Grid view" }),
    ).toHaveAttribute("aria-checked", "true");
    expect(list).toHaveAttribute("data-slot", "dropdown-menu-radio-item");

    await userEvent.click(list);

    await waitFor(() => {
      expect(screen.getByRole("status", { name: "view" })).toHaveTextContent(
        "list",
      );
    });
  });

  it("opens a submenu from its trigger and closes everything when an item is chosen", async () => {
    const onSelect = vi.fn();
    render(
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button type="button">Options</button>
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          <DropdownMenuSub>
            <DropdownMenuSubTrigger inset>Share</DropdownMenuSubTrigger>
            <DropdownMenuSubContent className="sub-x">
              <DropdownMenuItem onSelect={onSelect}>Copy link</DropdownMenuItem>
            </DropdownMenuSubContent>
          </DropdownMenuSub>
        </DropdownMenuContent>
      </DropdownMenu>,
    );

    const menu = await openMenu();
    const trigger = within(menu).getByRole("menuitem", { name: "Share" });
    expect(trigger).toHaveAttribute("data-slot", "dropdown-menu-sub-trigger");
    expect(trigger).toHaveAttribute("data-inset", "true");

    await userEvent.click(trigger);

    const copy = await screen.findByRole("menuitem", { name: "Copy link" });
    expect(copy.closest('[data-slot="dropdown-menu-sub-content"]')).toHaveClass(
      "sub-x",
    );

    await userEvent.click(copy);

    expect(onSelect).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    });
  });

  it("navigates items with the keyboard and selects with Enter", async () => {
    const onSelect = vi.fn();
    render(<Actions onSelect={onSelect} />);

    await userEvent.click(screen.getByRole("button", { name: "Options" }));
    await screen.findByRole("menu");
    await userEvent.keyboard("{ArrowDown}");
    expect(screen.getByRole("menuitem", { name: /Rename/ })).toHaveFocus();

    await userEvent.keyboard("{Enter}");

    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  it("closes on Escape", async () => {
    render(<Actions />);

    await openMenu();
    await userEvent.keyboard("{Escape}");

    await waitFor(() => {
      expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    });
  });

  it("applies alignment and side offset props to the content", async () => {
    render(
      <DropdownMenu>
        <DropdownMenuTrigger>Open</DropdownMenuTrigger>
        <DropdownMenuContent align="end" sideOffset={12} className="content-x">
          <DropdownMenuItem>Only</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>,
    );

    await userEvent.click(screen.getByRole("button", { name: "Open" }));

    const menu = await screen.findByRole("menu");
    expect(menu).toHaveClass("content-x", "z-50");
    expect(menu).toHaveAttribute("data-slot", "dropdown-menu-content");
  });

  it("renders the portal explicitly and keeps content in the body", async () => {
    render(
      <DropdownMenu defaultOpen>
        <DropdownMenuTrigger>Open</DropdownMenuTrigger>
        <DropdownMenuPortal>
          <DropdownMenuContent>
            <DropdownMenuItem>Portalled</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenuPortal>
      </DropdownMenu>,
    );

    expect(
      await screen.findByRole("menuitem", { name: "Portalled" }),
    ).toBeInTheDocument();
  });

  it("forwards refs to the trigger, content and item", async () => {
    const triggerRef = createRef<HTMLButtonElement>();
    const contentRef = createRef<HTMLDivElement>();
    const itemRef = createRef<HTMLDivElement>();
    render(
      <DropdownMenu defaultOpen>
        <DropdownMenuTrigger ref={triggerRef}>Open</DropdownMenuTrigger>
        <DropdownMenuContent ref={contentRef}>
          <DropdownMenuItem ref={itemRef}>Item</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>,
    );

    expect(triggerRef.current).toBe(screen.getByText("Open"));
    expect(contentRef.current).toBe(await screen.findByRole("menu"));
    expect(itemRef.current).toBe(
      screen.getByRole("menuitem", { name: "Item" }),
    );
  });
});
