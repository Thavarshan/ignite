import { RotateCw } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { RunSteps } from "@/components/workflows/run-steps";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { WorkflowRun } from "@/lib/api";
import { isTerminal, STATUS_LABEL } from "@/lib/workflow-status";

interface RunPanelProps {
  run: WorkflowRun | null;
  pollError: unknown;
  cancelling: boolean;
  canCancel?: boolean;
  onRetry: (runId: string) => void;
  onCancel: () => void;
}

/**
 * Card showing the latest workflow run: its status, the model's response or
 * error, and a button to check again when polling failed.
 */
export function RunPanel({
  run,
  pollError,
  cancelling,
  canCancel = false,
  onRetry,
  onCancel,
}: RunPanelProps) {
  return (
    <Card className="lg:col-span-2">
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">Run</CardTitle>
        {run ? (
          <Badge
            variant={run.status === "failed" ? "destructive" : "secondary"}
          >
            {run.status ? STATUS_LABEL[run.status] : "Queued"}
          </Badge>
        ) : null}
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <p
          className="sr-only"
          role="status"
          aria-live="polite"
          aria-atomic="true"
        >
          {run
            ? `Run status: ${run.status ? STATUS_LABEL[run.status] : "Queued"}.`
            : ""}
        </p>
        {run ? (
          <RunDetails
            run={run}
            pollError={pollError}
            cancelling={cancelling}
            canCancel={canCancel}
            onRetry={onRetry}
            onCancel={onCancel}
          />
        ) : (
          <p className="text-muted-foreground">
            Start a run to see its progress here.
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function RunDetails({
  run,
  pollError,
  cancelling,
  canCancel,
  onRetry,
  onCancel,
}: {
  run: WorkflowRun;
  pollError: unknown;
  cancelling: boolean;
  canCancel: boolean;
  onRetry: (runId: string) => void;
  onCancel: () => void;
}) {
  return (
    <>
      <RunSteps status={run.status} />
      <div className="flex items-center justify-between gap-2">
        <p className="font-mono text-xs text-muted-foreground break-all">
          {run.run_id}
        </p>
        <CopyButton value={run.run_id} label="Copy run ID" />
      </div>
      <RunMetadata run={run} />
      <RunStatusActions
        run={run}
        cancelling={cancelling}
        canCancel={canCancel}
        onCancel={onCancel}
      />
      <RunResponse run={run} />
      <RunFailure run={run} />
      <RunUsage run={run} />
      <RunRetry run={run} pollError={pollError} onRetry={onRetry} />
    </>
  );
}

function RunMetadata({ run }: { run: WorkflowRun }) {
  return (
    <>
      {run.model ? (
        <p className="text-xs text-muted-foreground">
          Model <Badge variant="outline">{run.model}</Badge>
        </p>
      ) : null}
      {run.purpose || run.provider ? (
        <div className="flex flex-wrap items-center gap-2">
          {run.purpose ? (
            <Badge variant="outline">{run.purpose.replaceAll("_", " ")}</Badge>
          ) : null}
          {run.provider ? (
            <span className="text-xs text-muted-foreground">
              Provider: {run.provider}
            </span>
          ) : null}
        </div>
      ) : null}
    </>
  );
}

function RunStatusActions({
  run,
  cancelling,
  canCancel,
  onCancel,
}: {
  run: WorkflowRun;
  cancelling: boolean;
  canCancel: boolean;
  onCancel: () => void;
}) {
  const progressMessage =
    run.status === "running"
      ? "The workflow is processing your prompt."
      : run.status === null || run.status === "queued"
        ? "Waiting for a worker to start this run."
        : null;

  return (
    <>
      {!isTerminal(run.status) && progressMessage ? (
        <p className="text-muted-foreground">{progressMessage}</p>
      ) : null}
      {canCancel && run.status === "queued" ? (
        <Button
          variant="outline"
          size="sm"
          disabled={cancelling}
          onClick={onCancel}
        >
          {cancelling ? "Cancelling…" : "Cancel run"}
        </Button>
      ) : null}
    </>
  );
}

function RunResponse({ run }: { run: WorkflowRun }) {
  if (!run.response) return null;
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium text-muted-foreground">Response</p>
        <CopyButton value={run.response} label="Copy response" />
      </div>
      <p className="whitespace-pre-wrap leading-6">{run.response}</p>
    </div>
  );
}

function RunFailure({ run }: { run: WorkflowRun }) {
  if (!run.error) return null;
  return (
    <div className="space-y-1">
      <p className="whitespace-pre-wrap text-destructive">{run.error}</p>
      {run.error_code ? (
        <p className="font-mono text-xs text-muted-foreground">
          {run.error_code}
        </p>
      ) : null}
    </div>
  );
}

function RunUsage({ run }: { run: WorkflowRun }) {
  if (!hasUsageDetails(run)) return null;
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 border-t pt-3 text-xs text-muted-foreground">
      {run.input_tokens != null ? (
        <span>{run.input_tokens.toLocaleString()} input tokens</span>
      ) : null}
      {run.output_tokens != null ? (
        <span>{run.output_tokens.toLocaleString()} output tokens</span>
      ) : null}
      {run.duration_ms != null ? (
        <span>{formatDuration(run.duration_ms)}</span>
      ) : null}
      {run.attempt_count != null && run.attempt_count > 1 ? (
        <span>{run.attempt_count} attempts</span>
      ) : null}
    </div>
  );
}

function RunRetry({
  run,
  pollError,
  onRetry,
}: {
  run: WorkflowRun;
  pollError: unknown;
  onRetry: (runId: string) => void;
}) {
  if (!pollError) return null;
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={() => {
        onRetry(run.run_id);
      }}
    >
      <RotateCw />
      Check again
    </Button>
  );
}

function hasUsageDetails(run: WorkflowRun): boolean {
  return (
    run.input_tokens != null ||
    run.output_tokens != null ||
    run.duration_ms != null ||
    run.attempt_count != null
  );
}

function formatDuration(duration: number): string {
  return duration < 1000
    ? `${duration} ms`
    : `${(duration / 1000).toFixed(1)} s`;
}
