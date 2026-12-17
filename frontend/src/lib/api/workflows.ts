import { apiRequest } from "./client";
import type { ModelCatalog, WorkflowRun } from "./types";

interface RunWorkflowInput {
  prompt: string;
  model?: string | null;
}

export const workflowsApi = {
  models(token: string): Promise<ModelCatalog> {
    return apiRequest<ModelCatalog>("/v1/models", { token });
  },

  start(
    token: string,
    input: RunWorkflowInput,
    idempotencyKey: string,
  ): Promise<WorkflowRun> {
    return apiRequest<WorkflowRun>("/v1/workflows/runs", {
      method: "POST",
      token,
      body: input,
      headers: { "Idempotency-Key": idempotencyKey },
    });
  },

  get(token: string, runId: string): Promise<WorkflowRun> {
    return apiRequest<WorkflowRun>(`/v1/workflows/runs/${runId}`, { token });
  },
};
