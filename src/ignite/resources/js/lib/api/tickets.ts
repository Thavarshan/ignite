import { apiRequest, withQuery } from "./client";
import type {
  Collection,
  Page,
  Ticket,
  TicketMessage,
  TicketPriority,
  TicketStatus,
  TicketStatusHistory,
} from "./types";

export interface TicketFilters extends Page {
  status?: TicketStatus;
  priority?: TicketPriority;
  search?: string;
}

export interface CreateTicketInput {
  title: string;
  body: string;
  category?: string | null;
}

export interface UpdateTicketInput {
  status?: TicketStatus;
  priority?: TicketPriority;
  category?: string | null;
  team?: string | null;
  assigned_to_id?: number | null;
  reason?: string | null;
}

export interface AddTicketMessageInput {
  body: string;
  is_internal?: boolean;
}

export const ticketsApi = {
  list(
    token: string,
    filters: TicketFilters = {},
  ): Promise<Collection<Ticket>> {
    return apiRequest<Collection<Ticket>>(
      withQuery("/v1/tickets", { ...filters }),
      { token },
    );
  },

  get(token: string, ticketId: number): Promise<Ticket> {
    return apiRequest<Ticket>(`/v1/tickets/${ticketId}`, { token });
  },

  create(token: string, input: CreateTicketInput): Promise<Ticket> {
    return apiRequest<Ticket>("/v1/tickets", {
      method: "POST",
      token,
      body: input,
    });
  },

  update(
    token: string,
    ticketId: number,
    input: UpdateTicketInput,
  ): Promise<Ticket> {
    return apiRequest<Ticket>(`/v1/tickets/${ticketId}`, {
      method: "PATCH",
      token,
      body: input,
    });
  },

  messages(
    token: string,
    ticketId: number,
  ): Promise<Collection<TicketMessage>> {
    return apiRequest<Collection<TicketMessage>>(
      `/v1/tickets/${ticketId}/messages`,
      { token },
    );
  },

  addMessage(
    token: string,
    ticketId: number,
    input: AddTicketMessageInput,
  ): Promise<TicketMessage> {
    return apiRequest<TicketMessage>(`/v1/tickets/${ticketId}/messages`, {
      method: "POST",
      token,
      body: input,
    });
  },

  history(
    token: string,
    ticketId: number,
  ): Promise<Collection<TicketStatusHistory>> {
    return apiRequest<Collection<TicketStatusHistory>>(
      `/v1/tickets/${ticketId}/history`,
      { token },
    );
  },
};
