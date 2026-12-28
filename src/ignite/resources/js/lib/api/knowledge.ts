import { apiRequest } from "./client";
import type {
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeSource,
} from "./types";

export interface KnowledgeSourceInput {
  name: string;
  source_type?: "manual" | "upload" | "url";
  content?: string | null;
  content_type?: string | null;
  origin_uri?: string | null;
}

export const knowledgeApi = {
  base(token: string): Promise<KnowledgeBase> {
    return apiRequest<KnowledgeBase>("/v1/knowledge/base", { token });
  },

  updateBase(
    token: string,
    input: Pick<KnowledgeBase, "name" | "description">,
  ): Promise<KnowledgeBase> {
    return apiRequest<KnowledgeBase>("/v1/knowledge/base", {
      method: "PUT",
      token,
      body: input,
    });
  },

  sources(token: string): Promise<{ data: KnowledgeSource[] }> {
    return apiRequest<{ data: KnowledgeSource[] }>("/v1/knowledge/sources", {
      token,
    });
  },

  createSource(
    token: string,
    input: KnowledgeSourceInput,
  ): Promise<KnowledgeSource> {
    return apiRequest<KnowledgeSource>("/v1/knowledge/sources", {
      method: "POST",
      token,
      body: input,
    });
  },

  updateSource(
    token: string,
    sourceId: number,
    input: Partial<KnowledgeSourceInput>,
  ): Promise<KnowledgeSource> {
    return apiRequest<KnowledgeSource>(`/v1/knowledge/sources/${sourceId}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  setEnabled(
    token: string,
    sourceId: number,
    enabled: boolean,
  ): Promise<KnowledgeSource> {
    return apiRequest<KnowledgeSource>(
      `/v1/knowledge/sources/${sourceId}/enabled`,
      { method: "PUT", token, body: { enabled } },
    );
  },

  refresh(token: string, sourceId: number): Promise<KnowledgeSource> {
    return apiRequest<KnowledgeSource>(
      `/v1/knowledge/sources/${sourceId}/refresh`,
      { method: "POST", token },
    );
  },

  documents(
    token: string,
    sourceId: number,
  ): Promise<{ data: KnowledgeDocument[] }> {
    return apiRequest<{ data: KnowledgeDocument[] }>(
      `/v1/knowledge/sources/${sourceId}/documents`,
      { token },
    );
  },

  remove(token: string, sourceId: number): Promise<void> {
    return apiRequest<undefined>(`/v1/knowledge/sources/${sourceId}`, {
      method: "DELETE",
      token,
    });
  },
};
