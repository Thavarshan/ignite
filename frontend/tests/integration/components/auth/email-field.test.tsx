import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { EmailField } from "@/components/auth/email-field";

describe("EmailField", () => {
  it("renders a labelled email input with a placeholder", () => {
    render(<EmailField value="" onChange={vi.fn()} disabled={false} />);

    const input = screen.getByLabelText("Email");
    expect(input).toHaveAttribute("type", "email");
    expect(input).toHaveAttribute("name", "email");
    expect(input).toHaveAttribute("autocomplete", "email");
    expect(input).toHaveAttribute("placeholder", "you@example.com");
    expect(input).toBeEnabled();
  });

  it("shows the current value", () => {
    render(
      <EmailField
        value="ada@example.com"
        onChange={vi.fn()}
        disabled={false}
      />,
    );

    expect(screen.getByLabelText("Email")).toHaveValue("ada@example.com");
  });

  it("reports the new text as the user types", async () => {
    const onChange = vi.fn();
    function Harness() {
      const [value, setValue] = useState("");
      return (
        <EmailField
          value={value}
          onChange={(next) => {
            setValue(next);
            onChange(next);
          }}
          disabled={false}
        />
      );
    }
    render(<Harness />);

    await userEvent.type(screen.getByLabelText("Email"), "ada@x.io");

    expect(onChange).toHaveBeenLastCalledWith("ada@x.io");
    expect(screen.getByLabelText("Email")).toHaveValue("ada@x.io");
  });

  it("shows a validation error linked to the input", () => {
    render(
      <EmailField
        value="not-an-email"
        onChange={vi.fn()}
        error="Enter a valid email address."
        disabled={false}
      />,
    );

    const input = screen.getByLabelText("Email");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Enter a valid email address.");
  });

  it("disables the input when requested", () => {
    render(<EmailField value="" onChange={vi.fn()} disabled />);

    expect(screen.getByLabelText("Email")).toBeDisabled();
  });
});
