import Head from "@/lib/head";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { PageLoader } from "@/components/auth/page-loader";
import { PAGE_SIZE } from "@/components/common/page-size";
import { AppShell } from "@/components/layout/app-shell";
import {
  DEFAULT_MODEL,
  NewRunCard,
  type WorkflowDraft,
} from "@/components/workflows/new-run-card";
import { RunHistoryCard } from "@/components/workflows/run-history-card";
import { RunPanel } from "@/components/workflows/run-panel";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { errorMessage } from "@/lib/errors";
import { workflowsApi, type WorkflowRun } from "@/lib/api";
import { isTerminal } from "@/lib/workflow-status";

const POLL_INTERVAL_MS = 2000;

/**
 * Page for queueing an AI workflow run. Polls the run's status until it
 * completes or fails.
 */
export default function WorkflowsPage() {
  const { status, token } = useRequireAuth();
  const models = useApiResource(token ? `models:${token}` : null, () =>
    workflowsApi.models(token ?? ""),
  );
  const history = useApiResource(token ? `workflow-runs:${token}` : null, () =>
    workflowsApi.list(token ?? "", { limit: PAGE_SIZE }),
  );
  const [submitting, setSubmitting] = useState(false);
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<WorkflowRun | null>(null);
  const [pollError, setPollError] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    if (!token || !runId) {
      return;
    }
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function poll() {
      try {
        const next = await workflowsApi.get(token ?? "", runId ?? "");
        if (!active) {
          return;
        }
        setRun(next);
        setPollError(null);
        if (!isTerminal(next.status)) {
          timer = setTimeout(() => void poll(), POLL_INTERVAL_MS);
        }
      } catch (error) {
        if (active) {
          setPollError(error);
        }
      }
    }

    void poll();
    return () => {
      active = false;
      if (timer !== undefined) {
        clearTimeout(timer);
      }
    };
  }, [token, runId, attempt]);

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading workflows..." />;
  }

  async function handleSubmit({ prompt, model }: WorkflowDraft) {
    setSubmitting(true);
    setPollError(null);
    try {
      const started = await workflowsApi.start(
        token ?? "",
        {
          prompt: prompt.trim(),
          model: model === DEFAULT_MODEL ? null : model,
        },
        crypto.randomUUID(),
      );
      setRun(started);
      setRunId(started.run_id);
      history.reload();
      toast.success("Workflow queued");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  function handleRetry(nextRunId: string) {
    setPollError(null);
    setRunId(nextRunId);
    setAttempt((current) => current + 1);
  }

  function handleSelect(selected: WorkflowRun) {
    setPollError(null);
    setRun(selected);
    setRunId(selected.run_id);
  }

  async function handleCancel() {
    if (!runId) return;
    setCancelling(true);
    try {
      const cancelled = await workflowsApi.cancel(token ?? "", runId);
      setRun(cancelled);
      history.reload();
      toast.success("Workflow cancelled");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setCancelling(false);
    }
  }

  return (
    <>
      <Head>
        <title>AI workflows · Ignite</title>
      </Head>
      <AppShell
        title="AI workflows"
        description="Send a prompt to a model. Runs are queued and tracked until they finish."
      >
        <div className="grid gap-6 lg:grid-cols-5">
          <NewRunCard
            models={models}
            submitting={submitting}
            onSubmit={handleSubmit}
          />
          <RunPanel
            run={run}
            pollError={pollError}
            cancelling={cancelling}
            onRetry={handleRetry}
            onCancel={() => void handleCancel()}
          />
          <RunHistoryCard
            runs={history.data?.data ?? []}
            selectedRunId={runId}
            onSelect={handleSelect}
          />
        </div>
      </AppShell>
    </>
  );
}
