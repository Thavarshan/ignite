import { useState, type SubmitEvent } from "react";
import { toast } from "sonner";
import { ticketsApi, type TicketPriority, type TicketStatus } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

interface UseTicketActionsOptions {
  token: string;
  ticketId: number;
  onMessageSaved: () => void;
  onTicketUpdated: () => void;
}

/**
 * Mutations and form state for a support ticket's conversation and lifecycle.
 */
export function useTicketActions({
  token,
  ticketId,
  onMessageSaved,
  onTicketUpdated,
}: UseTicketActionsOptions) {
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [updating, setUpdating] = useState(false);

  async function send(event: SubmitEvent<HTMLFormElement>, isInternal = false) {
    event.preventDefault();
    if (!message.trim()) return;
    setSending(true);
    try {
      await ticketsApi.addMessage(token, ticketId, {
        body: message.trim(),
        ...(isInternal ? { is_internal: true } : {}),
      });
      setMessage("");
      onMessageSaved();
      toast.success(isInternal ? "Internal note added" : "Reply sent");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setSending(false);
    }
  }

  async function claim(assigneeId: number) {
    setUpdating(true);
    try {
      await ticketsApi.update(token, ticketId, {
        assigned_to_id: assigneeId,
      });
      onTicketUpdated();
      toast.success("Ticket assigned to you");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setUpdating(false);
    }
  }

  async function update(status: TicketStatus, priority: TicketPriority) {
    setUpdating(true);
    try {
      await ticketsApi.update(token, ticketId, { status, priority });
      onTicketUpdated();
      toast.success("Ticket updated");
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setUpdating(false);
    }
  }

  return { message, setMessage, sending, updating, send, update, claim };
}
