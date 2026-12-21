import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { LoadError } from "@/components/common/load-error";
import { ApiError } from "@/lib/api";

describe("LoadError", () => {
  it("shows the API error message", () => {
    render(
      <LoadError
        error={new ApiError(500, "server_error", "The server is busy.")}
        onRetry={vi.fn()}
      />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "We could not load this",
    );
    expect(screen.getByText("The server is busy.")).toBeInTheDocument();
  });

  it("shows the message of a plain Error", () => {
    render(<LoadError error={new Error("Network down")} onRetry={vi.fn()} />);

    expect(screen.getByText("Network down")).toBeInTheDocument();
  });

  it("falls back to a generic message for unknown errors", () => {
    render(<LoadError error="boom" onRetry={vi.fn()} />);

    expect(
      screen.getByText("Something went wrong. Please try again."),
    ).toBeInTheDocument();
  });

  it("calls onRetry when Try again is pressed", async () => {
    const onRetry = vi.fn();
    render(<LoadError error={new Error("Network down")} onRetry={onRetry} />);

    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
