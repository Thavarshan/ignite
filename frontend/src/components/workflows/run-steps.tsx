import { Check, CircleAlert, Loader2 } from "lucide-react";
import type { WorkflowStatus } from "@/lib/api";
import { cn } from "@/lib/utils";

const STEPS = ["Accepted", "Working", "Finished"] as const;

type StepState = "done" | "active" | "failed" | "pending";

function activeStep(status: WorkflowStatus | null): number {
  if (status === "running") {
    return 1;
  }
  if (status === "completed" || status === "failed") {
    return 2;
  }
  return 0;
}

function stateOf(index: number, current: number, failed: boolean): StepState {
  if (index === 2 && current === 2) {
    return failed ? "failed" : "done";
  }
  if (index < current) {
    return "done";
  }
  return index === current ? "active" : "pending";
}

const MARKER: Record<StepState, string> = {
  done: "border-primary bg-primary text-primary-foreground",
  failed: "border-destructive bg-destructive text-white",
  active: "border-primary text-primary",
  pending: "",
};

function StepMarker({ state, number }: { state: StepState; number: number }) {
  return (
    <span
      className={cn(
        "flex size-6 shrink-0 items-center justify-center rounded-full border text-xs",
        Object.entries(MARKER).find(([key]) => key === state)?.[1],
      )}
    >
      {state === "active" ? (
        <Loader2 className="size-3.5 animate-spin" />
      ) : null}
      {state === "failed" ? <CircleAlert className="size-3.5" /> : null}
      {state === "done" ? <Check className="size-3.5" /> : null}
      {state === "pending" ? number : null}
    </span>
  );
}

/**
 * Three-step progress line for a workflow run: accepted, working, finished.
 * The last step is marked with an alert icon when the run failed.
 */
export function RunSteps({ status }: { status: WorkflowStatus | null }) {
  const current = activeStep(status);
  const failed = status === "failed";

  return (
    <ol className="flex items-center gap-2" aria-label="Run progress">
      {STEPS.map((step, index) => {
        const state = stateOf(index, current, failed);
        return (
          <li key={step} className="flex flex-1 items-center gap-2">
            <StepMarker state={state} number={index + 1} />
            <span
              className={cn(
                "text-xs",
                state === "pending" ? "text-muted-foreground" : "font-medium",
              )}
              aria-current={state === "active" ? "step" : undefined}
            >
              {step}
            </span>
            {index < STEPS.length - 1 ? (
              <span
                aria-hidden
                className={cn(
                  "h-px flex-1 bg-border",
                  index < current && "bg-primary",
                )}
              />
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}
