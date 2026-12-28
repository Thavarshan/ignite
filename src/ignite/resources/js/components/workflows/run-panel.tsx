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
        {run ? (
          <RunDetails
            run={run}
            pollError={pollError}
            cancelling={cancelling}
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
  onRetry,
  onCancel,
}: {
  run: WorkflowRun;
  pollError: unknown;
  cancelling: boolean;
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
      {run.model ? (
        <p className="text-xs text-muted-foreground">
          Model <Badge variant="outline">{run.model}</Badge>
        </p>
      ) : null}
      {!isTerminal(run.status) ? (
        <p className="text-muted-foreground">Waiting for the model...</p>
      ) : null}
      {run.status === "queued" ? (
        <Button
          variant="outline"
          size="sm"
          disabled={cancelling}
          onClick={onCancel}
        >
          {cancelling ? "Cancelling…" : "Cancel run"}
        </Button>
      ) : null}
      {run.response ? (
        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium text-muted-foreground">
              Response
            </p>
            <CopyButton value={run.response} label="Copy response" />
          </div>
          <p className="whitespace-pre-wrap leading-6">{run.response}</p>
        </div>
      ) : null}
      {run.error ? (
        <p className="whitespace-pre-wrap text-destructive">{run.error}</p>
      ) : null}
      {pollError ? (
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
      ) : null}
    </>
  );
}
