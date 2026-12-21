import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Badge, badgeVariants } from "@/components/ui/badge";

describe("Badge", () => {
  it("renders a span with the default variant", () => {
    render(<Badge>New</Badge>);

    const badge = screen.getByText("New");
    expect(badge.tagName).toBe("SPAN");
    expect(badge).toHaveAttribute("data-slot", "badge");
    expect(badge).toHaveAttribute("data-variant", "default");
    expect(badge).toHaveClass("bg-primary");
  });

  it.each([
    ["secondary", "bg-secondary"],
    ["destructive", "bg-destructive/10"],
    ["outline", "border-border"],
    ["ghost", "hover:bg-muted"],
    ["link", "underline-offset-4"],
  ] as const)("applies the %s variant", (variant, expectedClass) => {
    render(<Badge variant={variant}>Tag</Badge>);

    const badge = screen.getByText("Tag");
    expect(badge).toHaveAttribute("data-variant", variant);
    expect(badge).toHaveClass(expectedClass);
  });

  it("merges a custom className", () => {
    render(<Badge className="rounded-none">Flat</Badge>);

    expect(screen.getByText("Flat")).toHaveClass("rounded-none", "bg-primary");
  });

  it("renders its child element when asChild is set", () => {
    render(
      <Badge asChild variant="secondary">
        <a href="/tags/urgent">urgent</a>
      </Badge>,
    );

    const link = screen.getByRole("link", { name: "urgent" });
    expect(link.tagName).toBe("A");
    expect(link).toHaveAttribute("href", "/tags/urgent");
    expect(link).toHaveAttribute("data-slot", "badge");
    expect(link).toHaveAttribute("data-variant", "secondary");
    expect(link).toHaveClass("bg-secondary");
  });

  it("forwards the ref and passes through data attributes", () => {
    const ref = createRef<HTMLSpanElement>();
    render(
      <Badge ref={ref} data-testid="status">
        Live
      </Badge>,
    );

    expect(ref.current).toBe(screen.getByTestId("status"));
    expect(ref.current).toHaveTextContent("Live");
  });

  it("builds class names through badgeVariants", () => {
    expect(badgeVariants({ variant: "outline" })).toContain("border-border");
    expect(badgeVariants()).toContain("bg-primary");
  });
});
