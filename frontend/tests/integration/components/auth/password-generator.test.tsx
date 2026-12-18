import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { PasswordGenerator } from "@/components/auth/password-generator";
import { Toaster } from "@/components/ui/sonner";

function Harness({ error, disabled }: { error?: string; disabled?: boolean }) {
  const [value, setValue] = useState("starting-password");
  return (
    <>
      <PasswordGenerator
        id="password"
        label="Password"
        value={value}
        onChange={setValue}
        error={error}
        disabled={disabled}
      />
      <Toaster />
    </>
  );
}

function stubClipboard(writeText: (text: string) => Promise<void>) {
  const mock = vi.fn(writeText);
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText: mock },
  });
  return mock;
}

describe("PasswordGenerator", () => {
  it("shows the current value in a labelled field", () => {
    render(<Harness />);

    expect(screen.getByLabelText("Password")).toHaveValue("starting-password");
  });

  it("replaces the value with a generated password", async () => {
    render(<Harness />);

    await userEvent.click(
      screen.getByRole("button", { name: "Generate password" }),
    );

    const value = screen.getByLabelText<HTMLInputElement>("Password").value;
    expect(value).not.toBe("starting-password");
    expect(value).toHaveLength(20);
  });

  it("copies the value and confirms it", async () => {
    const writeText = stubClipboard(() => Promise.resolve());
    render(<Harness />);

    await userEvent.click(
      screen.getByRole("button", { name: "Copy password" }),
    );

    expect(writeText).toHaveBeenCalledWith("starting-password");
    expect(await screen.findByText("Password copied")).toBeInTheDocument();
  });

  it("says so when the clipboard refuses the copy", async () => {
    stubClipboard(() => Promise.reject(new Error("denied")));
    render(<Harness />);

    await userEvent.click(
      screen.getByRole("button", { name: "Copy password" }),
    );

    expect(
      await screen.findByText("The password could not be copied."),
    ).toBeInTheDocument();
  });

  it("disables copying when the field is empty", async () => {
    function Empty() {
      const [value, setValue] = useState("");
      return (
        <PasswordGenerator
          id="password"
          label="Password"
          value={value}
          onChange={setValue}
        />
      );
    }
    render(<Empty />);

    expect(
      screen.getByRole("button", { name: "Copy password" }),
    ).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Password"), "a");
    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Copy password" }),
      ).toBeEnabled();
    });
  });

  it("links the error message to the field", () => {
    render(<Harness error="Password must be at least 8 characters." />);

    const field = screen.getByLabelText("Password");
    expect(field).toHaveAttribute("aria-invalid", "true");
    expect(field).toHaveAccessibleDescription(
      "Password must be at least 8 characters.",
    );
  });

  it("turns every control off while disabled", () => {
    render(<Harness disabled />);

    expect(screen.getByLabelText("Password")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Generate password" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Copy password" }),
    ).toBeDisabled();
  });
});
