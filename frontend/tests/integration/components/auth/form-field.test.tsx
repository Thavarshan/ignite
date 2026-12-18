import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { FormField } from "@/components/auth/form-field";

describe("FormField", () => {
  it("labels the input", () => {
    render(<FormField id="username" label="Username" />);

    expect(screen.getByLabelText("Username")).toHaveAttribute("id", "username");
  });

  it("passes input props through to the control", async () => {
    const onChange = vi.fn();
    render(
      <FormField
        id="username"
        label="Username"
        placeholder="ada"
        onChange={onChange}
      />,
    );

    const input = screen.getByLabelText("Username");
    expect(input).toHaveAttribute("placeholder", "ada");

    await userEvent.type(input, "a");

    expect(onChange).toHaveBeenCalledTimes(1);
  });

  it("shows the hint and links it to the input", () => {
    render(<FormField id="slug" label="Slug" hint="Lowercase, no spaces." />);

    const input = screen.getByLabelText("Slug");
    expect(screen.getByText("Lowercase, no spaces.")).toHaveAttribute(
      "id",
      "slug-hint",
    );
    expect(input).toHaveAccessibleDescription("Lowercase, no spaces.");
    expect(input).not.toHaveAttribute("aria-invalid");
  });

  it("shows the error, marks the input invalid and hides the hint", () => {
    render(
      <FormField
        id="slug"
        label="Slug"
        hint="Lowercase, no spaces."
        error="Slug is already taken."
      />,
    );

    const input = screen.getByLabelText("Slug");
    expect(screen.getByText("Slug is already taken.")).toHaveAttribute(
      "id",
      "slug-error",
    );
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Slug is already taken.");
    expect(screen.queryByText("Lowercase, no spaces.")).not.toBeInTheDocument();
  });

  it("has no description when there is neither hint nor error", () => {
    render(<FormField id="nickname" label="Nickname" />);

    const input = screen.getByLabelText("Nickname");
    expect(input).not.toHaveAttribute("aria-describedby");
    expect(input).not.toHaveAttribute("aria-invalid");
  });

  it("clears the error once the field is corrected", async () => {
    function Harness() {
      const [value, setValue] = useState("");
      return (
        <FormField
          id="code"
          label="Code"
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
          }}
          error={value.length < 3 ? "Code must be 3 characters." : undefined}
        />
      );
    }
    render(<Harness />);

    const input = screen.getByLabelText("Code");
    expect(input).toHaveAttribute("aria-invalid", "true");

    await userEvent.type(input, "abc");

    expect(input).not.toHaveAttribute("aria-invalid");
    expect(
      screen.queryByText("Code must be 3 characters."),
    ).not.toBeInTheDocument();
  });
});
