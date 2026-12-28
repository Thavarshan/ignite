import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ListSkeleton } from "@/components/common/list-skeleton";

function placeholders(container: HTMLElement) {
  return container.querySelectorAll<HTMLElement>('[data-slot="skeleton"]');
}

describe("ListSkeleton", () => {
  it("renders one placeholder row per requested row", () => {
    const { container, getByRole } = render(
      <ListSkeleton rows={3} rowClassName="h-12" />,
    );

    const rows = placeholders(container);
    expect(rows).toHaveLength(3);
    rows.forEach((row) => {
      expect(row).toHaveClass("h-12");
      expect(row).toHaveAttribute("aria-hidden", "true");
    });
    expect(getByRole("status", { name: "Loading results" })).toHaveAttribute(
      "aria-busy",
      "true",
    );
  });

  it("renders nothing inside the container when there are no rows", () => {
    const { container } = render(<ListSkeleton rows={0} rowClassName="h-12" />);

    expect(placeholders(container)).toHaveLength(0);
    expect(container.firstChild).toBeEmptyDOMElement();
  });

  it("uses the default container spacing", () => {
    const { container } = render(<ListSkeleton rows={1} rowClassName="h-12" />);

    expect(container.firstChild).toHaveClass("space-y-2");
  });

  it("uses a custom container class when given", () => {
    const { container } = render(
      <ListSkeleton
        rows={1}
        rowClassName="h-12"
        containerClassName="grid gap-4"
      />,
    );

    expect(container.firstChild).toHaveClass("grid", "gap-4");
    expect(container.firstChild).not.toHaveClass("space-y-2");
  });
});
