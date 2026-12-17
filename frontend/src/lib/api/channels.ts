import { apiRequest, withQuery } from "./client";
import type { Channel, Collection, Page } from "./types";

interface ChannelInput {
  name: string;
  description?: string | null;
}

export const channelsApi = {
  list(token: string, page: Page = {}): Promise<Collection<Channel>> {
    return apiRequest<Collection<Channel>>(withQuery("/v1/channels", page), {
      token,
    });
  },

  get(token: string, slug: string): Promise<Channel> {
    return apiRequest<Channel>(`/v1/channels/${slug}`, { token });
  },

  create(token: string, input: ChannelInput): Promise<Channel> {
    return apiRequest<Channel>("/v1/channels", {
      method: "POST",
      token,
      body: input,
    });
  },

  update(
    token: string,
    slug: string,
    input: Partial<ChannelInput>,
  ): Promise<Channel> {
    return apiRequest<Channel>(`/v1/channels/${slug}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  remove(token: string, slug: string): Promise<void> {
    return apiRequest<undefined>(`/v1/channels/${slug}`, {
      method: "DELETE",
      token,
    });
  },
};
