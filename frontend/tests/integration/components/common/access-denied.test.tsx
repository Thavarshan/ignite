import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AccessDenied } from "@/components/common/access-denied";

describe("AccessDenied", () => {
  it("explains that the user cannot view the page", () => {
    render(<AccessDenied />);

    expect(
      screen.getByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Ask an administrator to grant the permission this page needs.",
      ),
    ).toBeInTheDocument();
  });
});
