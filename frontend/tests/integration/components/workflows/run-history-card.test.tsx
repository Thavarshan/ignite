import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { RunHistoryCard } from "@/components/workflows/run-history-card";
import { makeRun } from "../../../support/fixtures";

const completed = makeRun({
  run_id: "run-completed",
  status: "completed",
  prompt: "Summarize Ignite",
});
const failed = makeRun({
  run_id: "run-failed",
  status: "failed",
  prompt: "Broken prompt",
  error: "Model timed out.",
});
const running = makeRun({
  run_id: "run-running",
  status: "running",
  prompt: "Still going",
});
const queued = makeRun({
  run_id: "run-queued",
  status: null,
  prompt: "Waiting in line",
});

describe("RunHistoryCard", () => {
  it("explains that runs will appear when there are none yet", () => {
    render(
      <RunHistoryCard runs={[]} selectedRunId={null} onSelect={vi.fn()} />,
    );

    expect(screen.getByText("Your runs")).toBeInTheDocument();
    expect(
      screen.getByText("Runs you start will appear here."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("lists each run with its status and prompt", () => {
    render(
      <RunHistoryCard
        runs={[completed, failed, running, queued]}
        selectedRunId={null}
        onSelect={vi.fn()}
      />,
    );

    expect(screen.getAllByRole("listitem")).toHaveLength(4);
    const completedButton = screen.getByRole("button", {
      name: /Summarize Ignite/,
    });
    expect(within(completedButton).getByText("Completed")).toBeInTheDocument();
    expect(
      within(screen.getByRole("button", { name: /Broken prompt/ })).getByText(
        "Failed",
      ),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("button", { name: /Still going/ })).getByText(
        "Running",
      ),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("button", { name: /Waiting in line/ })).getByText(
        "Queued",
      ),
    ).toBeInTheDocument();
  });

  it("marks the selected run as pressed", () => {
    render(
      <RunHistoryCard
        runs={[completed, failed]}
        selectedRunId={failed.run_id}
        onSelect={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("button", { name: /Broken prompt/ }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("button", { name: /Summarize Ignite/ }),
    ).toHaveAttribute("aria-pressed", "false");
  });

  it("passes the pressed run to onSelect", async () => {
    const onSelect = vi.fn();
    render(
      <RunHistoryCard
        runs={[completed, failed]}
        selectedRunId={null}
        onSelect={onSelect}
      />,
    );

    await userEvent.click(
      screen.getByRole("button", { name: /Broken prompt/ }),
    );

    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith(failed);
  });
});
