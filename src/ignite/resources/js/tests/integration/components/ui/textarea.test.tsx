import { createRef, useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Textarea } from "@/components/ui/textarea";

describe("Textarea", () => {
  it("renders a multi-line text field with the slot attribute", () => {
    render(<Textarea aria-label="Notes" />);

    const textarea = screen.getByRole("textbox", { name: "Notes" });
    expect(textarea.tagName).toBe("TEXTAREA");
    expect(textarea).toHaveAttribute("data-slot", "textarea");
    expect(textarea).toHaveClass("min-h-16", "w-full", "bg-card");
  });

  it("accepts typed text including newlines", async () => {
    const onChange = vi.fn();
    render(<Textarea aria-label="Notes" onChange={onChange} />);

    await userEvent.type(
      screen.getByRole("textbox", { name: "Notes" }),
      "line one{Enter}line two",
    );

    expect(screen.getByRole("textbox", { name: "Notes" })).toHaveValue(
      "line one\nline two",
    );
    expect(onChange).toHaveBeenCalled();
  });

  it("supports controlled values", async () => {
    function Controlled() {
      const [value, setValue] = useState("start");
      return (
        <>
          <Textarea
            aria-label="Bio"
            value={value}
            onChange={(event) => {
              setValue(event.target.value);
            }}
          />
          <p>Length: {value.length}</p>
        </>
      );
    }
    render(<Controlled />);

    const textarea = screen.getByRole("textbox", { name: "Bio" });
    await userEvent.type(textarea, "!");

    expect(textarea).toHaveValue("start!");
    expect(screen.getByText("Length: 6")).toBeInTheDocument();
  });

  it("cannot be edited when disabled", async () => {
    render(<Textarea aria-label="Locked" disabled defaultValue="fixed" />);

    const textarea = screen.getByRole("textbox", { name: "Locked" });
    expect(textarea).toBeDisabled();

    await userEvent.type(textarea, "more");
    expect(textarea).toHaveValue("fixed");
  });

  it("merges a custom className and passes rows through", () => {
    render(<Textarea aria-label="Log" rows={6} className="font-mono" />);

    const textarea = screen.getByRole("textbox", { name: "Log" });
    expect(textarea).toHaveAttribute("rows", "6");
    expect(textarea).toHaveClass("font-mono", "rounded-lg");
  });

  it("forwards the ref to the textarea element", () => {
    const ref = createRef<HTMLTextAreaElement>();
    render(<Textarea aria-label="Ref" ref={ref} />);

    expect(ref.current).toBe(screen.getByRole("textbox", { name: "Ref" }));
    ref.current?.focus();
    expect(ref.current).toHaveFocus();
  });
});
