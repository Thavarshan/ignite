import { act, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  PageLoadingBar,
  RouteProgressBar,
} from "@/components/common/page-loading-bar";

afterEach(() => {
  vi.useRealTimers();
});

describe("PageLoadingBar", () => {
  it("announces page loading and renders a fixed top progress indicator", () => {
    render(<PageLoadingBar />);
    const progress = screen.getByRole("progressbar", { name: "Loading page" });

    expect(progress).toHaveAttribute("aria-valuetext", "Loading page");
    expect(progress).toHaveClass("fixed", "inset-x-0", "top-0");
  });

  it("delays, trickles, and completes the route progress indicator", () => {
    vi.useFakeTimers();
    const { rerender } = render(<RouteProgressBar pending />);

    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(120);
    });
    const progress = screen.getByRole("progressbar", { name: "Loading page" });
    expect(progress).toHaveAttribute("aria-valuenow", "8");

    act(() => {
      vi.advanceTimersByTime(360);
    });
    expect(Number(progress.getAttribute("aria-valuenow"))).toBeGreaterThan(8);

    rerender(<RouteProgressBar pending={false} />);
    expect(progress).toHaveAttribute("aria-valuenow", "100");

    act(() => {
      vi.advanceTimersByTime(180);
    });
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });

  it("does not show a bar when idle and cancels a short-lived navigation", () => {
    vi.useFakeTimers();
    const { rerender } = render(<RouteProgressBar pending={false} />);

    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();

    rerender(<RouteProgressBar pending />);
    rerender(<RouteProgressBar pending={false} />);
    act(() => {
      vi.advanceTimersByTime(120);
    });

    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });
});
