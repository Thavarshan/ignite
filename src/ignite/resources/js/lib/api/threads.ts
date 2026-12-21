import { apiRequest, withQuery } from "./client";
import type { Collection, Page, Thread } from "./types";

interface ThreadInput {
  title: string;
  body: string;
}

export const threadsApi = {
  listForChannel(
    token: string,
    channelSlug: string,
    page: Page = {},
  ): Promise<Collection<Thread>> {
    return apiRequest<Collection<Thread>>(
      withQuery(`/v1/channels/${channelSlug}/threads`, page),
      { token },
    );
  },

  get(token: string, slug: string): Promise<Thread> {
    return apiRequest<Thread>(`/v1/threads/${slug}`, { token });
  },

  create(
    token: string,
    channelSlug: string,
    input: ThreadInput,
  ): Promise<Thread> {
    return apiRequest<Thread>(`/v1/channels/${channelSlug}/threads`, {
      method: "POST",
      token,
      body: input,
    });
  },

  update(
    token: string,
    slug: string,
    input: Partial<ThreadInput>,
  ): Promise<Thread> {
    return apiRequest<Thread>(`/v1/threads/${slug}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  remove(token: string, slug: string): Promise<void> {
    return apiRequest<undefined>(`/v1/threads/${slug}`, {
      method: "DELETE",
      token,
    });
  },
};
