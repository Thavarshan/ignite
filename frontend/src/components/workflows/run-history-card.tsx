import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { WorkflowRun } from "@/lib/api";
import { STATUS_LABEL } from "@/lib/workflow-status";

interface RunHistoryCardProps {
  runs: WorkflowRun[];
  selectedRunId: string | null;
  onSelect: (run: WorkflowRun) => void;
}

/**
 * Card listing the user's earlier runs, newest first. Pressing a run shows it
 * in the run panel.
 */
export function RunHistoryCard({
  runs,
  selectedRunId,
  onSelect,
}: RunHistoryCardProps) {
  return (
    <Card className="lg:col-span-5">
      <CardHeader>
        <CardTitle className="text-base">Your runs</CardTitle>
      </CardHeader>
      <CardContent>
        {runs.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Runs you start will appear here.
          </p>
        ) : (
          <ul className="divide-y">
            {runs.map((run) => (
              <li key={run.run_id}>
                <Button
                  variant="ghost"
                  className="h-auto w-full justify-start gap-3 py-3 text-left font-normal"
                  aria-pressed={run.run_id === selectedRunId}
                  onClick={() => {
                    onSelect(run);
                  }}
                >
                  <Badge
                    variant={
                      run.status === "failed" ? "destructive" : "outline"
                    }
                  >
                    {run.status ? STATUS_LABEL[run.status] : "Queued"}
                  </Badge>
                  <span className="line-clamp-1 text-sm">{run.prompt}</span>
                </Button>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
