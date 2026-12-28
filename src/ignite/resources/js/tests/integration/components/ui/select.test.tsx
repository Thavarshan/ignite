import { createRef, useState } from "react";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectScrollDownButton,
  SelectScrollUpButton,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

class ResizeObserverStub {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}

beforeAll(() => {
  vi.stubGlobal("ResizeObserver", ResizeObserverStub);
  Element.prototype.hasPointerCapture = vi.fn(() => false);
  Element.prototype.setPointerCapture = vi.fn();
  Element.prototype.releasePointerCapture = vi.fn();
  Element.prototype.scrollIntoView = vi.fn();
});

afterAll(() => {
  vi.unstubAllGlobals();
});

function FruitSelect({
  onValueChange,
  defaultValue,
  size,
}: {
  onValueChange?: (value: string) => void;
  defaultValue?: string;
  size?: "sm" | "default";
}) {
  return (
    <Select defaultValue={defaultValue} onValueChange={onValueChange}>
      <SelectTrigger aria-label="Fruit" size={size}>
        <SelectValue placeholder="Pick a fruit" />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          <SelectLabel>Fruits</SelectLabel>
          <SelectItem value="apple">Apple</SelectItem>
          <SelectItem value="banana">Banana</SelectItem>
        </SelectGroup>
        <SelectSeparator />
        <SelectItem value="cherry" disabled>
          Cherry
        </SelectItem>
      </SelectContent>
    </Select>
  );
}

async function openSelect(name = "Fruit") {
  await userEvent.click(screen.getByRole("combobox", { name }));
  return screen.findByRole("listbox");
}

describe("Select", () => {
  it("shows the placeholder until a value is chosen", () => {
    render(<FruitSelect />);

    const trigger = screen.getByRole("combobox", { name: "Fruit" });
    expect(trigger).toHaveAttribute("data-slot", "select-trigger");
    expect(trigger).toHaveAttribute("data-size", "default");
    expect(trigger).toHaveTextContent("Pick a fruit");
    expect(trigger).toHaveClass("bg-card");
    expect(
      trigger.querySelector('[data-slot="select-value"]'),
    ).toHaveTextContent("Pick a fruit");
  });

  it("opens the listbox from the trigger with its groups and options", async () => {
    render(<FruitSelect />);

    const listbox = await openSelect();

    expect(listbox).toHaveAttribute("data-slot", "select-content");
    expect(within(listbox).getByText("Fruits")).toHaveAttribute(
      "data-slot",
      "select-label",
    );
    expect(within(listbox).getAllByRole("option")).toHaveLength(3);
    expect(
      within(listbox).getByRole("option", { name: "Cherry" }),
    ).toHaveAttribute("data-disabled");
    expect(
      within(listbox).getByRole("option", { name: "Apple" }),
    ).toHaveAttribute("data-slot", "select-item");
  });

  it("selects an option by click, shows it in the trigger and closes", async () => {
    const onValueChange = vi.fn();
    render(<FruitSelect onValueChange={onValueChange} />);

    const listbox = await openSelect();
    await userEvent.click(
      within(listbox).getByRole("option", { name: "Banana" }),
    );

    expect(onValueChange).toHaveBeenCalledWith("banana");
    expect(screen.getByRole("combobox", { name: "Fruit" })).toHaveTextContent(
      "Banana",
    );
    await waitFor(() => {
      expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    });
  });

  it("marks the selected option with a check mark", async () => {
    render(<FruitSelect defaultValue="apple" />);

    const listbox = await openSelect();
    const apple = within(listbox).getByRole("option", { name: "Apple" });

    expect(apple).toHaveAttribute("aria-selected", "true");
    expect(apple.querySelector("svg")).toBeInTheDocument();
    expect(
      within(listbox).getByRole("option", { name: "Banana" }),
    ).toHaveAttribute("aria-selected", "false");
  });

  it("does not select a disabled option", async () => {
    const onValueChange = vi.fn();
    render(<FruitSelect onValueChange={onValueChange} />);

    const listbox = await openSelect();
    await userEvent.click(
      within(listbox).getByRole("option", { name: "Cherry" }),
    );

    expect(onValueChange).not.toHaveBeenCalled();
    expect(screen.getByRole("listbox")).toBeInTheDocument();
  });

  it("can be operated with the keyboard", async () => {
    const onValueChange = vi.fn();
    render(<FruitSelect onValueChange={onValueChange} />);

    const trigger = screen.getByRole("combobox", { name: "Fruit" });
    trigger.focus();
    await userEvent.keyboard("{ArrowDown}");
    await screen.findByRole("listbox");
    await userEvent.keyboard("{ArrowDown}{Enter}");

    expect(onValueChange).toHaveBeenCalledWith("banana");
  });

  it("reflects a controlled value and updates it through the parent", async () => {
    function Controlled() {
      const [value, setValue] = useState("apple");
      return (
        <>
          <Select value={value} onValueChange={setValue}>
            <SelectTrigger aria-label="Controlled fruit">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="apple">Apple</SelectItem>
              <SelectItem value="banana">Banana</SelectItem>
            </SelectContent>
          </Select>
          <p>Value: {value}</p>
        </>
      );
    }
    render(<Controlled />);

    expect(
      screen.getByRole("combobox", { name: "Controlled fruit" }),
    ).toHaveTextContent("Apple");

    const listbox = await openSelect("Controlled fruit");
    await userEvent.click(
      within(listbox).getByRole("option", { name: "Banana" }),
    );

    expect(screen.getByText("Value: banana")).toBeInTheDocument();
  });

  it("renders a disabled trigger that cannot be opened", async () => {
    render(
      <Select disabled>
        <SelectTrigger aria-label="Locked">
          <SelectValue placeholder="Nope" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="x">X</SelectItem>
        </SelectContent>
      </Select>,
    );

    const trigger = screen.getByRole("combobox", { name: "Locked" });
    expect(trigger).toBeDisabled();

    await userEvent.click(trigger);
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("uses the small trigger size", () => {
    render(<FruitSelect size="sm" />);

    const trigger = screen.getByRole("combobox", { name: "Fruit" });
    expect(trigger).toHaveAttribute("data-size", "sm");
    expect(trigger).toHaveClass("w-fit");
  });

  it("renders the popper position without scroll arrows when the options fit", async () => {
    render(
      <Select defaultOpen>
        <SelectTrigger aria-label="Popper">
          <SelectValue />
        </SelectTrigger>
        <SelectContent position="popper" align="start" className="content-x">
          <SelectScrollUpButton className="up-x" />
          <SelectItem value="a">A</SelectItem>
          <SelectScrollDownButton className="down-x" />
        </SelectContent>
      </Select>,
    );

    const listbox = await screen.findByRole("listbox");
    expect(listbox).toHaveClass("content-x", "min-w-36");
    expect(listbox).toHaveAttribute("data-slot", "select-content");
    expect(listbox).toHaveAttribute("data-align-trigger", "false");
    expect(
      document.querySelector('[data-slot="select-scroll-up-button"]'),
    ).not.toBeInTheDocument();
    expect(
      document.querySelector('[data-slot="select-scroll-down-button"]'),
    ).not.toBeInTheDocument();
  });

  it("renders the item-aligned viewport by default", async () => {
    render(<FruitSelect defaultValue="apple" />);

    const listbox = await openSelect();
    const viewport = listbox.querySelector('[data-position="item-aligned"]');
    expect(viewport).toBeInTheDocument();
  });

  it("forwards refs to the trigger and to an item", async () => {
    const triggerRef = createRef<HTMLButtonElement>();
    const itemRef = createRef<HTMLDivElement>();
    render(
      <Select>
        <SelectTrigger ref={triggerRef} aria-label="Refs">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem ref={itemRef} value="r">
            Ref item
          </SelectItem>
        </SelectContent>
      </Select>,
    );

    expect(triggerRef.current).toBe(
      screen.getByRole("combobox", { name: "Refs" }),
    );

    await openSelect("Refs");

    expect(itemRef.current).toBe(
      await screen.findByRole("option", { name: "Ref item" }),
    );
  });

  it("merges custom class names on the trigger, group, label, item and separator", async () => {
    render(
      <Select>
        <SelectTrigger aria-label="Classes" className="trigger-x">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectGroup className="group-x" data-testid="group">
            <SelectLabel className="label-x">Label</SelectLabel>
            <SelectItem value="c" className="item-x">
              Item
            </SelectItem>
          </SelectGroup>
          <SelectSeparator className="sep-x" data-testid="sep" />
        </SelectContent>
      </Select>,
    );

    expect(screen.getByRole("combobox", { name: "Classes" })).toHaveClass(
      "trigger-x",
    );

    await openSelect("Classes");

    expect(screen.getByTestId("group")).toHaveAttribute(
      "data-slot",
      "select-group",
    );
    expect(screen.getByTestId("group")).toHaveClass("group-x", "p-1");
    expect(screen.getByText("Label")).toHaveClass("label-x");
    expect(screen.getByRole("option", { name: "Item" })).toHaveClass("item-x");
    expect(screen.getByTestId("sep")).toHaveAttribute(
      "data-slot",
      "select-separator",
    );
    expect(screen.getByTestId("sep")).toHaveClass("sep-x");
  });
});
