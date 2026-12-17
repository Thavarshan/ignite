import { apiRequest, withQuery } from "./client";
import type { Collection, Page, Reply } from "./types";

export const repliesApi = {
  listForThread(
    token: string,
    threadSlug: string,
    page: Page = {},
  ): Promise<Collection<Reply>> {
    return apiRequest<Collection<Reply>>(
      withQuery(`/v1/threads/${threadSlug}/replies`, page),
      { token },
    );
  },

  create(token: string, threadSlug: string, body: string): Promise<Reply> {
    return apiRequest<Reply>(`/v1/threads/${threadSlug}/replies`, {
      method: "POST",
      token,
      body: { body },
    });
  },

  update(token: string, replyId: number, body: string): Promise<Reply> {
    return apiRequest<Reply>(`/v1/replies/${replyId}`, {
      method: "PUT",
      token,
      body: { body },
    });
  },

  remove(token: string, replyId: number): Promise<void> {
    return apiRequest<undefined>(`/v1/replies/${replyId}`, {
      method: "DELETE",
      token,
    });
  },
};
