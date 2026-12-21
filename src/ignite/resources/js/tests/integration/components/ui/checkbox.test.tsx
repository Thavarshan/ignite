import { createRef, useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

describe("Checkbox", () => {
  it("renders an unchecked checkbox with no indicator", () => {
    const { container } = render(<Checkbox aria-label="Accept" />);

    const checkbox = screen.getByRole("checkbox", { name: "Accept" });
    expect(checkbox).toHaveAttribute("data-slot", "checkbox");
    expect(checkbox).toHaveAttribute("aria-checked", "false");
    expect(checkbox).toHaveAttribute("data-state", "unchecked");
    expect(
      container.querySelector('[data-slot="checkbox-indicator"]'),
    ).not.toBeInTheDocument();
  });

  it("toggles on click when uncontrolled and shows the check mark", async () => {
    const onCheckedChange = vi.fn();
    const { container } = render(
      <Checkbox aria-label="Accept" onCheckedChange={onCheckedChange} />,
    );

    const checkbox = screen.getByRole("checkbox", { name: "Accept" });
    await userEvent.click(checkbox);

    expect(checkbox).toHaveAttribute("aria-checked", "true");
    expect(checkbox).toHaveAttribute("data-state", "checked");
    expect(onCheckedChange).toHaveBeenCalledWith(true);
    const indicator = container.querySelector(
      '[data-slot="checkbox-indicator"]',
    );
    expect(indicator?.querySelector("svg")).toBeInTheDocument();

    await userEvent.click(checkbox);
    expect(checkbox).toHaveAttribute("aria-checked", "false");
    expect(onCheckedChange).toHaveBeenLastCalledWith(false);
  });

  it("starts checked when defaultChecked is set", () => {
    render(<Checkbox aria-label="Subscribed" defaultChecked />);

    expect(
      screen.getByRole("checkbox", { name: "Subscribed" }),
    ).toHaveAttribute("aria-checked", "true");
  });

  it("follows the checked prop when controlled", async () => {
    function Controlled() {
      const [checked, setChecked] = useState(false);
      return (
        <>
          <Checkbox
            aria-label="Terms"
            checked={checked}
            onCheckedChange={(value) => {
              setChecked(value === true);
            }}
          />
          <p>{checked ? "agreed" : "not agreed"}</p>
        </>
      );
    }
    render(<Controlled />);

    await userEvent.click(screen.getByRole("checkbox", { name: "Terms" }));

    expect(screen.getByText("agreed")).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "Terms" })).toBeChecked();
  });

  it("does not change when disabled", async () => {
    const onCheckedChange = vi.fn();
    render(
      <Checkbox
        aria-label="Locked"
        disabled
        onCheckedChange={onCheckedChange}
      />,
    );

    const checkbox = screen.getByRole("checkbox", { name: "Locked" });
    expect(checkbox).toBeDisabled();

    await userEvent.click(checkbox);
    expect(onCheckedChange).not.toHaveBeenCalled();
    expect(checkbox).toHaveAttribute("aria-checked", "false");
  });

  it("toggles from the keyboard with the space bar", async () => {
    render(<Checkbox aria-label="Keyboard" />);

    const checkbox = screen.getByRole("checkbox", { name: "Keyboard" });
    await userEvent.tab();
    expect(checkbox).toHaveFocus();

    await userEvent.keyboard(" ");
    expect(checkbox).toHaveAttribute("aria-checked", "true");
  });

  it("is toggled by a label that points at it", async () => {
    render(
      <>
        <Checkbox id="newsletter" />
        <Label htmlFor="newsletter">Send me updates</Label>
      </>,
    );

    await userEvent.click(screen.getByText("Send me updates"));

    expect(
      screen.getByRole("checkbox", { name: "Send me updates" }),
    ).toHaveAttribute("aria-checked", "true");
  });

  it("reflects the indeterminate state", () => {
    render(<Checkbox aria-label="Some" checked="indeterminate" />);

    const checkbox = screen.getByRole("checkbox", { name: "Some" });
    expect(checkbox).toHaveAttribute("aria-checked", "mixed");
    expect(checkbox).toHaveAttribute("data-state", "indeterminate");
  });

  it("merges a custom className and forwards the ref", () => {
    const ref = createRef<HTMLButtonElement>();
    render(<Checkbox aria-label="Styled" className="ring-2" ref={ref} />);

    const checkbox = screen.getByRole("checkbox", { name: "Styled" });
    expect(checkbox).toHaveClass("ring-2", "size-4");
    expect(ref.current).toBe(checkbox);
  });
});
