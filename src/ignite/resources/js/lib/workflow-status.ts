import type { WorkflowStatus } from "@/lib/api";

export const STATUS_LABEL: Record<WorkflowStatus, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
};

/**
 * Returns true when a workflow run has finished, whether it succeeded or
 * failed, so polling can stop.
 */
export function isTerminal(status: WorkflowStatus | null): boolean {
  return (
    status === "completed" || status === "failed" || status === "cancelled"
  );
}
