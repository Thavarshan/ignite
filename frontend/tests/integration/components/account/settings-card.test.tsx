import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SettingsCard } from "@/components/account/settings-card";

describe("SettingsCard", () => {
  it("shows the icon, title, description, and body", () => {
    render(
      <SettingsCard
        icon={<span data-testid="card-icon" />}
        title="Profile"
        description="Update your details."
      >
        <p>Form goes here</p>
      </SettingsCard>,
    );

    expect(screen.getByTestId("card-icon")).toBeInTheDocument();
    expect(screen.getByText("Profile")).toBeInTheDocument();
    expect(screen.getByText("Update your details.")).toBeInTheDocument();
    expect(screen.getByText("Form goes here")).toBeInTheDocument();
  });
});
