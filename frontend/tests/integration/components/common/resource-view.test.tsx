import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ResourceView } from "@/components/common/resource-view";

interface Options {
  allowed?: boolean;
  error?: unknown;
  loading?: boolean;
  loaded?: boolean;
  onRetry?: () => void;
}

function renderView({
  allowed = true,
  error = null,
  loading = false,
  loaded = true,
  onRetry = vi.fn(),
}: Options = {}) {
  return render(
    <ResourceView
      allowed={allowed}
      error={error}
      loading={loading}
      loaded={loaded}
      onRetry={onRetry}
      skeleton={<p>Loading rows</p>}
    >
      <p>Channel list</p>
    </ResourceView>,
  );
}

describe("ResourceView", () => {
  it("shows the children when data is ready", () => {
    renderView();

    expect(screen.getByText("Channel list")).toBeInTheDocument();
    expect(screen.queryByText("Loading rows")).not.toBeInTheDocument();
  });

  it("shows the access message instead of the data when not allowed", () => {
    renderView({ allowed: false, loading: true, loaded: false });

    expect(
      screen.getByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(screen.queryByText("Channel list")).not.toBeInTheDocument();
    expect(screen.queryByText("Loading rows")).not.toBeInTheDocument();
  });

  it("shows the error with a retry button when loading failed", async () => {
    const onRetry = vi.fn();
    renderView({
      error: new Error("Timed out"),
      loading: false,
      onRetry,
    });

    expect(screen.getByText("Timed out")).toBeInTheDocument();
    expect(screen.queryByText("Channel list")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("prefers the error over the skeleton", () => {
    renderView({
      error: new Error("Timed out"),
      loading: true,
      loaded: false,
    });

    expect(screen.getByText("Timed out")).toBeInTheDocument();
    expect(screen.queryByText("Loading rows")).not.toBeInTheDocument();
  });

  it("shows the skeleton during the first load", () => {
    renderView({ loading: true, loaded: false });

    expect(screen.getByText("Loading rows")).toBeInTheDocument();
    expect(screen.queryByText("Channel list")).not.toBeInTheDocument();
  });

  it("keeps showing the data while a refresh is in progress", () => {
    renderView({ loading: true, loaded: true });

    expect(screen.getByText("Channel list")).toBeInTheDocument();
    expect(screen.queryByText("Loading rows")).not.toBeInTheDocument();
  });
});
