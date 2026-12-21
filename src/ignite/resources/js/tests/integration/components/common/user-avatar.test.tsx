import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { UserAvatar } from "@/components/common/user-avatar";

function fallbackFor(name: string) {
  const { container, unmount } = render(<UserAvatar name={name} />);
  const fallback = container.querySelector<HTMLElement>(
    '[data-slot="avatar-fallback"]',
  );
  const classes = fallback?.className ?? "";
  unmount();
  return classes;
}

describe("UserAvatar", () => {
  it("shows the initials of the name", () => {
    render(<UserAvatar name="Ada Lovelace" />);

    expect(screen.getByText("AL")).toBeInTheDocument();
  });

  it("applies a custom class to the avatar", () => {
    const { container } = render(
      <UserAvatar name="Ada Lovelace" className="ring-2" />,
    );

    expect(container.querySelector('[data-slot="avatar"]')).toHaveClass(
      "size-8",
      "ring-2",
    );
  });

  it("gives the same name the same colour every time", () => {
    expect(fallbackFor("Grace Hopper")).toBe(fallbackFor("Grace Hopper"));
  });

  it("picks its colour from a fixed palette", () => {
    const names = ["Ada", "Grace", "Linus", "Margaret", "Alan", "Barbara"];
    const palette = new Set(names.map(fallbackFor));

    names.forEach((name) => {
      expect(fallbackFor(name)).toMatch(/\bbg-[a-z]+-100\b/);
    });
    expect(palette.size).toBeGreaterThan(1);
  });
});
