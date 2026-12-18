import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

describe("Label", () => {
  it("renders a label element with the slot attribute", () => {
    render(<Label htmlFor="email">Email</Label>);

    const label = screen.getByText("Email");
    expect(label.tagName).toBe("LABEL");
    expect(label).toHaveAttribute("data-slot", "label");
    expect(label).toHaveAttribute("for", "email");
    expect(label).toHaveClass("text-sm", "font-medium");
  });

  it("associates with its control so the control gets the accessible name", () => {
    render(
      <>
        <Label htmlFor="email">Email address</Label>
        <Input id="email" />
      </>,
    );

    expect(
      screen.getByRole("textbox", { name: "Email address" }),
    ).toBeInTheDocument();
  });

  it("moves focus to the associated control when clicked", async () => {
    render(
      <>
        <Label htmlFor="nickname">Nickname</Label>
        <Input id="nickname" />
      </>,
    );

    await userEvent.click(screen.getByText("Nickname"));

    expect(screen.getByRole("textbox", { name: "Nickname" })).toHaveFocus();
  });

  it("merges a custom className", () => {
    render(<Label className="text-red-500">Required</Label>);

    expect(screen.getByText("Required")).toHaveClass(
      "text-red-500",
      "select-none",
    );
  });

  it("forwards the ref to the label element", () => {
    const ref = createRef<HTMLLabelElement>();
    render(<Label ref={ref}>Forwarded</Label>);

    expect(ref.current).toBe(screen.getByText("Forwarded"));
  });
});
