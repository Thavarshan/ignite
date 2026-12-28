import Head from "@/lib/head";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useAuth } from "@/contexts/auth-context";
import { PageLoader } from "@/components/auth/page-loader";
import { AccessDenied } from "@/components/common/access-denied";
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
import { ticketsApi, workflowsApi, type WorkflowRun } from "@/lib/api";
import { isTerminal } from "@/lib/workflow-status";

const POLL_INTERVAL_MS = 2000;

/**
 * Page for queueing an AI workflow run. Polls the run's status until it
 * completes or fails.
 */
export default function WorkflowsPage() {
  const { status, token } = useRequireAuth();
  const { can } = useAuth();
  const canCreate = can("workflows:create");
  const canRead = can("workflows:read");
  const models = useApiResource(
    workflowResourceKey(token, canCreate, "models"),
    () => workflowsApi.models(token ?? ""),
  );
  const tickets = useApiResource(
    workflowResourceKey(token, can("tickets:read"), "workflow-tickets"),
    () => ticketsApi.list(token ?? "", { limit: 100 }),
  );
  const history = useApiResource(
    workflowResourceKey(token, canRead, "workflow-runs"),
    () => workflowsApi.list(token ?? "", { limit: PAGE_SIZE }),
  );
  const [submitting, setSubmitting] = useState(false);
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<WorkflowRun | null>(null);
  const [pollError, setPollError] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    if (!token || !runId || !canRead) {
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
  }, [token, runId, attempt, canRead]);

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading workflows..." />;
  }

  async function handleSubmit(draft: WorkflowDraft) {
    setSubmitting(true);
    setPollError(null);
    try {
      const started = await workflowsApi.start(
        token ?? "",
        {
          prompt: draft.prompt.trim(),
          model: draft.model === DEFAULT_MODEL ? null : draft.model,
          ...(draft.ticketId ? { ticket_id: draft.ticketId } : {}),
          ...(draft.purpose !== "prompt" ? { purpose: draft.purpose } : {}),
          ...(draft.inputData ? { input_data: draft.inputData } : {}),
          ...(draft.promptVersion && draft.promptVersion !== "1"
            ? { prompt_version: draft.promptVersion }
            : {}),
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
        {canCreate || canRead ? (
          <div className="grid gap-6 lg:grid-cols-5">
            {canCreate ? (
              <NewRunCard
                models={models}
                tickets={can("tickets:read") ? tickets : undefined}
                submitting={submitting}
                onSubmit={handleSubmit}
              />
            ) : null}
            <RunPanel
              run={run}
              pollError={pollError}
              cancelling={cancelling}
              canCancel={canCreate}
              onRetry={handleRetry}
              onCancel={() => void handleCancel()}
            />
            {canRead ? (
              <RunHistoryCard
                runs={history.data?.data ?? []}
                selectedRunId={runId}
                onSelect={handleSelect}
              />
            ) : null}
          </div>
        ) : (
          <AccessDenied />
        )}
      </AppShell>
    </>
  );
}

function workflowResourceKey(
  token: string | null,
  allowed: boolean,
  resource: string,
): string | null {
  return token && allowed ? `${resource}:${token}` : null;
}
