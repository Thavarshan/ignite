import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { RunPanel } from "@/components/workflows/run-panel";
import { makeRun } from "../../../support/fixtures";

describe("RunPanel", () => {
  it("shows the steps, the model, and copy buttons for the run", () => {
    render(
      <RunPanel
        run={makeRun({
          run_id: "run-1",
          status: "completed",
          model: "gpt-test",
          response: "All done.",
        })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("list", { name: "Run progress" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Finished")).toBeInTheDocument();
    expect(screen.getByText("gpt-test")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy run ID" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy response" }),
    ).toBeInTheDocument();
  });

  it("asks the user to start a run when none is selected", () => {
    render(
      <RunPanel
        run={null}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(
      screen.getByText("Start a run to see its progress here."),
    ).toBeInTheDocument();
    expect(screen.getByText("Run")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Check again" }),
    ).not.toBeInTheDocument();
  });

  it("shows the response of a completed run", () => {
    const run = makeRun({
      run_id: "run-42",
      status: "completed",
      response: "Ignite is a forum.\nIt is open.",
    });
    render(
      <RunPanel
        run={run}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("Completed")).toBeInTheDocument();
    expect(screen.getByText("run-42")).toBeInTheDocument();
    expect(screen.getByText("Response")).toBeInTheDocument();
    expect(screen.getByText(/Ignite is a forum\./)).toBeInTheDocument();
    expect(
      screen.queryByText("Waiting for a worker to start this run."),
    ).not.toBeInTheDocument();
  });

  it("announces a running status and describes the current work", () => {
    render(
      <RunPanel
        run={makeRun({ status: "running", response: null })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("Running")).toBeInTheDocument();
    expect(
      screen.getByText("The workflow is processing your prompt."),
    ).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Run status: Running.");
  });

  it("treats a run without a status as queued and waiting for a worker", () => {
    render(
      <RunPanel
        run={makeRun({ status: null, response: null })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("Queued")).toBeInTheDocument();
    expect(
      screen.getByText("Waiting for a worker to start this run."),
    ).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Run status: Queued.");
  });

  it("shows the error of a failed run instead of a response", () => {
    render(
      <RunPanel
        run={makeRun({
          status: "failed",
          response: null,
          error: "The model timed out.",
        })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.getByText("The model timed out.")).toBeInTheDocument();
    expect(screen.queryByText("Response")).not.toBeInTheDocument();
    expect(
      screen.queryByText("The workflow is processing your prompt."),
    ).not.toBeInTheDocument();
  });

  it("offers to check again when polling failed and retries the run", async () => {
    const onRetry = vi.fn();
    render(
      <RunPanel
        run={makeRun({ run_id: "run-7", status: "running", response: null })}
        pollError={new Error("Network down")}
        cancelling={false}
        onRetry={onRetry}
        onCancel={vi.fn()}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Check again" }));

    expect(onRetry).toHaveBeenCalledWith("run-7");
  });

  it("allows a queued run to be cancelled", async () => {
    const onCancel = vi.fn();
    render(
      <RunPanel
        run={makeRun({ status: "queued", response: null })}
        pollError={null}
        cancelling={false}
        canCancel
        onRetry={vi.fn()}
        onCancel={onCancel}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Cancel run" }));

    expect(onCancel).toHaveBeenCalledOnce();
  });

  it("shows provider metadata, token usage, and cancelling state", () => {
    render(
      <RunPanel
        run={makeRun({
          status: "queued",
          model: null,
          purpose: "draft_reply",
          provider: "openai",
          response: "A draft response.",
          input_tokens: 1200,
          output_tokens: 340,
          duration_ms: 2400,
          attempt_count: 2,
        })}
        pollError={null}
        cancelling
        canCancel
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("draft reply")).toBeVisible();
    expect(screen.getByText("Provider: openai")).toBeVisible();
    expect(screen.getByText("A draft response.")).toBeVisible();
    expect(screen.getByText("1,200 input tokens")).toBeVisible();
    expect(screen.getByText("340 output tokens")).toBeVisible();
    expect(screen.getByText("2.4 s")).toBeVisible();
    expect(screen.getByText("2 attempts")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Cancelling…" }),
    ).toBeDisabled();
  });

  it("shows a provider error code with a failed run", () => {
    render(
      <RunPanel
        run={makeRun({
          status: "failed",
          error: "The provider timed out.",
          error_code: "provider_timeout",
          response: null,
        })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("provider_timeout")).toBeVisible();
  });

  it("shows a provider without a workflow purpose", () => {
    render(
      <RunPanel
        run={makeRun({
          status: "running",
          purpose: null,
          provider: "openai",
          response: null,
        })}
        pollError={null}
        cancelling={false}
        onRetry={vi.fn()}
        onCancel={vi.fn()}
      />,
    );

    expect(screen.getByText("Provider: openai")).toBeVisible();
  });
});
