import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatCard } from "@/components/common/stat-card";

describe("StatCard", () => {
  it("shows the value, label and detail", () => {
    render(
      <StatCard icon={<span />} label="Channels" value={12} detail="3 new" />,
    );

    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("Channels")).toBeInTheDocument();
    expect(screen.getByText("3 new")).toBeInTheDocument();
  });

  it("shows a placeholder instead of the value while loading", () => {
    const { container } = render(
      <StatCard icon={<span />} label="Channels" value={12} loading />,
    );

    expect(screen.queryByText("12")).not.toBeInTheDocument();
    expect(container.querySelector('[data-slot="skeleton"]')).not.toBeNull();
  });
});
