import { useState, type ReactNode, type SubmitEvent } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { LoadError } from "@/components/common/load-error";
import { RelativeTime } from "@/components/common/relative-time";
import type {
  Ticket,
  TicketMessage,
  TicketPriority,
  TicketStatus,
  TicketStatusHistory,
} from "@/lib/api";
import {
  TICKET_PRIORITY_LABEL,
  TICKET_STATUS_LABEL,
} from "@/lib/ticket-status";

export interface TicketDetailsProps {
  ticket: Ticket;
  messages: TicketMessage[] | undefined;
  messagesError: unknown;
  messagesLoading: boolean;
  onRetryMessages: () => void;
  history: TicketStatusHistory[] | undefined;
  historyError: unknown;
  onRetryHistory: () => void;
  canReply: boolean;
  canUpdate: boolean;
  message: string;
  sending: boolean;
  updating: boolean;
  onMessageChange: (message: string) => void;
  onSend: (event: SubmitEvent<HTMLFormElement>) => void;
  onUpdate: (status: TicketStatus, priority: TicketPriority) => void;
}

/** Conversation and operations panels for an authorized support ticket. */
export function TicketDetails({
  ticket,
  messages,
  messagesError,
  messagesLoading,
  onRetryMessages,
  history,
  historyError,
  onRetryHistory,
  canReply,
  canUpdate,
  message,
  sending,
  updating,
  onMessageChange,
  onSend,
  onUpdate,
}: TicketDetailsProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
      <TicketConversation
        ticket={ticket}
        messages={messages}
        error={messagesError}
        loading={messagesLoading}
        onRetry={onRetryMessages}
        canReply={canReply}
        message={message}
        sending={sending}
        onMessageChange={onMessageChange}
        onSend={onSend}
      />
      <TicketSidebar
        ticket={ticket}
        history={history}
        historyError={historyError}
        onRetryHistory={onRetryHistory}
        canUpdate={canUpdate}
        updating={updating}
        onUpdate={onUpdate}
      />
    </div>
  );
}

function TicketConversation({
  ticket,
  messages,
  error,
  loading,
  onRetry,
  canReply,
  message,
  sending,
  onMessageChange,
  onSend,
}: {
  ticket: Ticket;
  messages: TicketMessage[] | undefined;
  error: unknown;
  loading: boolean;
  onRetry: () => void;
  canReply: boolean;
  message: string;
  sending: boolean;
  onMessageChange: (message: string) => void;
  onSend: (event: SubmitEvent<HTMLFormElement>) => void;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-4">
        <div>
          <CardTitle className="text-base">Conversation</CardTitle>
          <CardDescription>
            Replies are visible to you and the support team.
          </CardDescription>
        </div>
        <Badge variant={ticket.status === "open" ? "default" : "secondary"}>
          {TICKET_STATUS_LABEL[ticket.status]}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <TicketMessages
          messages={messages}
          error={error}
          loading={loading}
          onRetry={onRetry}
        />
        {canReply ? (
          <form onSubmit={onSend} className="space-y-3 border-t pt-4">
            <Label htmlFor="ticket-reply">Add a reply</Label>
            <Textarea
              id="ticket-reply"
              value={message}
              onChange={(event) => {
                onMessageChange(event.currentTarget.value);
              }}
              placeholder="Write a message..."
              maxLength={10000}
              required
              rows={4}
            />
            <div className="flex justify-end">
              <Button
                type="submit"
                size="sm"
                disabled={sending || !message.trim()}
              >
                {sending ? "Sending…" : "Send reply"}
              </Button>
            </div>
          </form>
        ) : null}
      </CardContent>
    </Card>
  );
}

function TicketMessages({
  messages,
  error,
  loading,
  onRetry,
}: {
  messages: TicketMessage[] | undefined;
  error: unknown;
  loading: boolean;
  onRetry: () => void;
}) {
  if (error) return <LoadError error={error} onRetry={onRetry} />;
  if (loading && !messages) {
    return (
      <p className="text-sm text-muted-foreground">Loading conversation…</p>
    );
  }
  if (!messages?.length) {
    return (
      <p className="text-sm text-muted-foreground">
        No messages in this ticket yet.
      </p>
    );
  }
  return (
    <div className="space-y-4">
      {messages.map((entry) => (
        <article key={entry.id} className="space-y-2 rounded-lg border p-4">
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span className="font-medium text-foreground">
              {entry.author?.name ?? "Support"}
            </span>
            <RelativeTime value={entry.created_at} />
            {entry.is_internal ? (
              <Badge variant="outline">Internal note</Badge>
            ) : null}
          </div>
          <p className="whitespace-pre-wrap leading-6">{entry.body}</p>
        </article>
      ))}
    </div>
  );
}

function TicketSidebar({
  ticket,
  history,
  historyError,
  onRetryHistory,
  canUpdate,
  updating,
  onUpdate,
}: {
  ticket: Ticket;
  history: TicketStatusHistory[] | undefined;
  historyError: unknown;
  onRetryHistory: () => void;
  canUpdate: boolean;
  updating: boolean;
  onUpdate: (status: TicketStatus, priority: TicketPriority) => void;
}) {
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Ticket details</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <Detail label="Priority">
            {TICKET_PRIORITY_LABEL[ticket.priority]}
          </Detail>
          <Detail label="Category">{ticket.category ?? "—"}</Detail>
          <Detail label="Assigned to">
            {ticket.assigned_to?.name ?? "Unassigned"}
          </Detail>
          <Detail label="Created">
            <RelativeTime value={ticket.created_at} />
          </Detail>
        </CardContent>
      </Card>
      {canUpdate ? (
        <TicketControls
          status={ticket.status}
          priority={ticket.priority}
          updating={updating}
          onSave={onUpdate}
        />
      ) : null}
      <TicketHistory
        history={history}
        error={historyError}
        onRetry={onRetryHistory}
      />
    </div>
  );
}

function TicketHistory({
  history,
  error,
  onRetry,
}: {
  history: TicketStatusHistory[] | undefined;
  error: unknown;
  onRetry: () => void;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Status history</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {error ? (
          <LoadError error={error} onRetry={onRetry} />
        ) : history?.length ? (
          history.map((entry) => (
            <div key={entry.id} className="text-xs">
              <p>
                {entry.from_status
                  ? `${TICKET_STATUS_LABEL[entry.from_status]} → `
                  : ""}
                {TICKET_STATUS_LABEL[entry.to_status]}
              </p>
              <p className="text-muted-foreground">
                {entry.actor?.name ?? "System"} ·{" "}
                <RelativeTime value={entry.created_at} />
              </p>
            </div>
          ))
        ) : (
          <p className="text-sm text-muted-foreground">No changes yet.</p>
        )}
      </CardContent>
    </Card>
  );
}

function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex justify-between gap-3">
      <span className="text-muted-foreground">{label}</span>
      <span className="text-right">{children}</span>
    </div>
  );
}

function TicketControls({
  status,
  priority,
  updating,
  onSave,
}: {
  status: TicketStatus;
  priority: TicketPriority;
  updating: boolean;
  onSave: (status: TicketStatus, priority: TicketPriority) => void;
}) {
  const [nextStatus, setNextStatus] = useState(status);
  const [nextPriority, setNextPriority] = useState(priority);
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Update ticket</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <Label htmlFor="ticket-status">Status</Label>
        <Select
          value={nextStatus}
          onValueChange={(value) => {
            setNextStatus(value as TicketStatus);
          }}
        >
          <SelectTrigger id="ticket-status" className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {Object.entries(TICKET_STATUS_LABEL).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Label htmlFor="ticket-priority">Priority</Label>
        <Select
          value={nextPriority}
          onValueChange={(value) => {
            setNextPriority(value as TicketPriority);
          }}
        >
          <SelectTrigger id="ticket-priority" className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {Object.entries(TICKET_PRIORITY_LABEL).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          size="sm"
          className="w-full"
          disabled={
            updating || (nextStatus === status && nextPriority === priority)
          }
          onClick={() => {
            onSave(nextStatus, nextPriority);
          }}
        >
          {updating ? "Saving…" : "Save changes"}
        </Button>
      </CardContent>
    </Card>
  );
}
