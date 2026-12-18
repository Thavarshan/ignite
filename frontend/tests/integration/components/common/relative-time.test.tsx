import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { RelativeTime } from "@/components/common/relative-time";
import { formatDateTime } from "@/lib/format";

describe("RelativeTime", () => {
  it("shows the relative time in a time element with the machine date", () => {
    const { container } = render(<RelativeTime value="2020-01-02T03:04:05Z" />);

    expect(container.querySelector("time")).toHaveAttribute(
      "datetime",
      "2020-01-02T03:04:05Z",
    );
    expect(container.querySelector("time")?.textContent).toMatch(/ago/);
  });

  it("shows the exact date in a tooltip on hover", async () => {
    render(<RelativeTime value="2020-01-02T03:04:05Z" />);

    await userEvent.hover(screen.getByText(/ago/));

    expect(
      (await screen.findAllByText(formatDateTime("2020-01-02T03:04:05Z")))
        .length,
    ).toBeGreaterThan(0);
  });
});
