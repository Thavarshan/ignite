import { createRef, useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Input } from "@/components/ui/input";

describe("Input", () => {
  it("renders a text input by default with the slot attribute", () => {
    render(<Input aria-label="Name" />);

    const input = screen.getByRole("textbox", { name: "Name" });
    expect(input.tagName).toBe("INPUT");
    expect(input).toHaveAttribute("data-slot", "input");
    expect(input).toHaveClass("h-8", "w-full", "bg-card");
  });

  it("passes the type through to the element", () => {
    render(<Input type="email" aria-label="Email" />);

    expect(screen.getByRole("textbox", { name: "Email" })).toHaveAttribute(
      "type",
      "email",
    );
  });

  it("accepts typed input from the user", async () => {
    const onChange = vi.fn();
    render(<Input aria-label="Search" onChange={onChange} />);

    await userEvent.type(
      screen.getByRole("textbox", { name: "Search" }),
      "ada",
    );

    expect(screen.getByRole("textbox", { name: "Search" })).toHaveValue("ada");
    expect(onChange).toHaveBeenCalledTimes(3);
  });

  it("supports controlled values", async () => {
    function Controlled() {
      const [value, setValue] = useState("");
      return (
        <>
          <Input
            aria-label="Title"
            value={value}
            onChange={(event) => {
              setValue(event.target.value.toUpperCase());
            }}
          />
          <p>Echo: {value}</p>
        </>
      );
    }
    render(<Controlled />);

    await userEvent.type(screen.getByRole("textbox", { name: "Title" }), "hi");

    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("HI");
    expect(screen.getByText("Echo: HI")).toBeInTheDocument();
  });

  it("cannot be typed into when disabled", async () => {
    render(<Input aria-label="Locked" disabled />);

    const input = screen.getByRole("textbox", { name: "Locked" });
    expect(input).toBeDisabled();

    await userEvent.type(input, "nope");
    expect(input).toHaveValue("");
  });

  it("reflects aria-invalid", () => {
    render(<Input aria-label="Email" aria-invalid="true" />);

    expect(screen.getByRole("textbox", { name: "Email" })).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });

  it("merges a custom className with the base classes", () => {
    render(<Input aria-label="Wide" className="max-w-md" />);

    const input = screen.getByRole("textbox", { name: "Wide" });
    expect(input).toHaveClass("max-w-md", "rounded-lg");
  });

  it("forwards the ref to the input element", () => {
    const ref = createRef<HTMLInputElement>();
    render(<Input aria-label="Focus" ref={ref} />);

    expect(ref.current).toBe(screen.getByRole("textbox", { name: "Focus" }));
    ref.current?.focus();
    expect(ref.current).toHaveFocus();
  });
});
