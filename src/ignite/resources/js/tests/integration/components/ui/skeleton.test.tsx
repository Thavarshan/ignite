import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Skeleton } from "@/components/ui/skeleton";

describe("Skeleton", () => {
  it("renders a pulsing placeholder block", () => {
    const { container } = render(<Skeleton />);

    const skeleton = container.querySelector('[data-slot="skeleton"]');
    expect(skeleton).toBeInTheDocument();
    expect(skeleton).toHaveClass("animate-pulse", "rounded-md", "bg-muted");
  });

  it("takes its size and shape from className", () => {
    render(<Skeleton data-testid="avatar" className="size-10 rounded-full" />);

    const skeleton = screen.getByTestId("avatar");
    expect(skeleton).toHaveClass("size-10", "rounded-full", "animate-pulse");
  });

  it("passes other props through to the element", () => {
    render(<Skeleton aria-hidden="true" data-testid="line" />);

    expect(screen.getByTestId("line")).toHaveAttribute("aria-hidden", "true");
  });
});
