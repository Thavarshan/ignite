import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FormAlert } from "@/components/auth/form-alert";

describe("FormAlert", () => {
  it("shows an error message by default", () => {
    render(<FormAlert message="Email or password is wrong." />);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Email or password is wrong.");
    expect(alert).toHaveClass("text-destructive");
  });

  it("shows a success message when kind is success", () => {
    render(<FormAlert kind="success" message="Password updated." />);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Password updated.");
    expect(alert).not.toHaveClass("text-destructive");
  });
});
