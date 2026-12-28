import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { WorkflowRun } from "@/lib/api";
import { isTerminal, STATUS_LABEL } from "@/lib/workflow-status";

type Filter = "all" | "active" | "completed" | "failed";

interface RunHistoryCardProps {
  runs: WorkflowRun[];
  selectedRunId: string | null;
  onSelect: (run: WorkflowRun) => void;
}

function matches(run: WorkflowRun, filter: Filter): boolean {
  switch (filter) {
    case "active":
      return !isTerminal(run.status);
    case "completed":
      return run.status === "completed";
    case "failed":
      return run.status === "failed";
    default:
      return true;
  }
}

/**
 * Card listing the user's earlier runs, newest first. Tabs narrow the list to
 * runs that are still going, completed, or failed, each with its count.
 * Pressing a run shows it in the run panel.
 */
export function RunHistoryCard({
  runs,
  selectedRunId,
  onSelect,
}: RunHistoryCardProps) {
  const [filter, setFilter] = useState<Filter>("all");
  const visible = runs.filter((run) => matches(run, filter));
  const count = (value: Filter) =>
    runs.filter((run) => matches(run, value)).length;

  return (
    <Card className="lg:col-span-5">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle className="text-base">Your runs</CardTitle>
        {runs.length > 0 ? (
          <Tabs
            value={filter}
            onValueChange={(value) => {
              setFilter(value as Filter);
            }}
          >
            <TabsList>
              <TabsTrigger value="all">All ({count("all")})</TabsTrigger>
              <TabsTrigger value="active">
                In progress ({count("active")})
              </TabsTrigger>
              <TabsTrigger value="completed">
                Completed ({count("completed")})
              </TabsTrigger>
              <TabsTrigger value="failed">
                Failed ({count("failed")})
              </TabsTrigger>
            </TabsList>
          </Tabs>
        ) : null}
      </CardHeader>
      <CardContent>
        {runs.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Runs you start will appear here.
          </p>
        ) : visible.length === 0 ? (
          <p className="text-sm text-muted-foreground">No runs in this view.</p>
        ) : (
          <ul className="divide-y">
            {visible.map((run) => (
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
                  <span className="flex min-w-0 flex-1 flex-col items-start gap-1">
                    <span className="line-clamp-1 w-full text-sm">
                      {run.prompt}
                    </span>
                    {run.purpose || run.ticket_id != null ? (
                      <span className="flex flex-wrap gap-1.5">
                        {run.purpose ? (
                          <Badge
                            variant="secondary"
                            className="h-4 px-1.5 text-[10px]"
                          >
                            {run.purpose.replaceAll("_", " ")}
                          </Badge>
                        ) : null}
                        {run.ticket_id != null ? (
                          <Badge
                            variant="outline"
                            className="h-4 px-1.5 text-[10px]"
                          >
                            Ticket linked
                          </Badge>
                        ) : null}
                      </span>
                    ) : null}
                  </span>
                  {run.model ? (
                    <span className="hidden font-mono text-xs text-muted-foreground sm:inline">
                      {run.model}
                    </span>
                  ) : null}
                </Button>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
