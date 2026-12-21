import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AuthShell } from "@/components/auth/auth-shell";

describe("AuthShell", () => {
  it("shows the title, description and content", () => {
    render(
      <AuthShell title="Create account" description="It takes a minute.">
        <p>Form goes here</p>
      </AuthShell>,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Create account" }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("It takes a minute.")[0]).toBeVisible();
    expect(screen.getByText("Form goes here")).toBeInTheDocument();
  });

  it("links the brand back to the home page", () => {
    render(
      <AuthShell title="Sign in" description="Welcome.">
        <p>Form</p>
      </AuthShell>,
    );

    expect(screen.getByRole("link", { name: "Ignite" })).toHaveAttribute(
      "href",
      "/",
    );
  });

  it("renders the footer when one is given", () => {
    render(
      <AuthShell
        title="Sign in"
        description="Welcome."
        footer={<span>Need an account?</span>}
      >
        <p>Form</p>
      </AuthShell>,
    );

    expect(screen.getByText("Need an account?")).toBeInTheDocument();
  });

  it("omits the footer when none is given", () => {
    const { container } = render(
      <AuthShell title="Sign in" description="Welcome.">
        <p>Form</p>
      </AuthShell>,
    );

    expect(container.querySelector("p.text-center")).toBeNull();
  });
});
