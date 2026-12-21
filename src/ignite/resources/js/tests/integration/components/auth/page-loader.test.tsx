import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PageLoader } from "@/components/auth/page-loader";

describe("PageLoader", () => {
  it("announces the default loading message politely", () => {
    render(<PageLoader />);

    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Loading...");
    expect(status).toHaveAttribute("aria-live", "polite");
  });

  it("shows a custom message", () => {
    render(<PageLoader label="Checking your session..." />);

    expect(screen.getByRole("status")).toHaveTextContent(
      "Checking your session...",
    );
  });
});
