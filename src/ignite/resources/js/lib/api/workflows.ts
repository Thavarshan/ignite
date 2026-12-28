import { apiRequest, withQuery } from "./client";
import type {
  Collection,
  ModelCatalog,
  Page,
  WorkflowPurpose,
  WorkflowRun,
} from "./types";

export interface RunWorkflowInput {
  prompt: string;
  model?: string | null;
  purpose?: WorkflowPurpose;
  input_data?: Record<string, unknown>;
  ticket_id?: number;
  prompt_version?: string;
}

export const workflowsApi = {
  models(token: string): Promise<ModelCatalog> {
    return apiRequest<ModelCatalog>("/v1/models", { token });
  },

  list(token: string, page: Page = {}): Promise<Collection<WorkflowRun>> {
    return apiRequest<Collection<WorkflowRun>>(
      withQuery("/v1/workflows/runs", page),
      { token },
    );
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

  forTicket(token: string, ticketId: number): Promise<Collection<WorkflowRun>> {
    return apiRequest<Collection<WorkflowRun>>(
      `/v1/tickets/${ticketId}/workflow-runs`,
      { token },
    );
  },

  cancel(token: string, runId: string): Promise<WorkflowRun> {
    return apiRequest<WorkflowRun>(`/v1/workflows/runs/${runId}/cancel`, {
      method: "POST",
      token,
    });
  },
};
