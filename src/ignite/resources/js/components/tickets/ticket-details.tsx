import { useState, type ReactNode, type SubmitEvent } from "react";
import { Send } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Kbd } from "@/components/ui/kbd";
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
  WorkflowRun,
} from "@/lib/api";
import {
  TICKET_PRIORITY_LABEL,
  TICKET_STATUS_LABEL,
} from "@/lib/ticket-status";
import { isTerminal, STATUS_LABEL } from "@/lib/workflow-status";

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
  canViewNotes: boolean;
  canAddNote: boolean;
  canUpdate: boolean;
  canClaim: boolean;
  claiming: boolean;
  message: string;
  sending: boolean;
  updating: boolean;
  onMessageChange: (message: string) => void;
  onSend: (event: SubmitEvent<HTMLFormElement>, isInternal: boolean) => void;
  onUpdate: (status: TicketStatus, priority: TicketPriority) => void;
  onClaim: () => void;
  canViewWorkflows: boolean;
  workflowRuns: WorkflowRun[] | undefined;
  workflowRunsError: unknown;
  workflowRunsLoading: boolean;
  onRetryWorkflowRuns: () => void;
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
  canViewNotes,
  canAddNote,
  canUpdate,
  canClaim,
  claiming,
  message,
  sending,
  updating,
  onMessageChange,
  onSend,
  onUpdate,
  onClaim,
  canViewWorkflows,
  workflowRuns,
  workflowRunsError,
  workflowRunsLoading,
  onRetryWorkflowRuns,
}: TicketDetailsProps) {
  const publicMessages = messages?.filter((entry) => !entry.is_internal);
  const internalNotes = canViewNotes
    ? messages?.filter((entry) => entry.is_internal)
    : undefined;

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
      <div className="space-y-4">
        <TicketConversation
          ticket={ticket}
          messages={publicMessages}
          error={messagesError}
          loading={messagesLoading}
          onRetry={onRetryMessages}
          canReply={canReply}
          message={message}
          sending={sending}
          onMessageChange={onMessageChange}
          onSend={(event) => {
            onSend(event, false);
          }}
        />
        {canViewNotes || canAddNote ? (
          <TicketInternalNotes
            notes={internalNotes}
            error={messagesError}
            loading={messagesLoading}
            onRetry={onRetryMessages}
            canViewNotes={canViewNotes}
            canAddNote={canAddNote}
            message={message}
            sending={sending}
            onMessageChange={onMessageChange}
            onSend={onSend}
          />
        ) : null}
      </div>
      <div className="space-y-4">
        <TicketSidebar
          ticket={ticket}
          history={history}
          historyError={historyError}
          onRetryHistory={onRetryHistory}
          canUpdate={canUpdate}
          canClaim={canClaim}
          claiming={claiming}
          onClaim={onClaim}
          updating={updating}
          onUpdate={onUpdate}
        />
        {canViewWorkflows ? (
          <TicketWorkflowHistory
            runs={workflowRuns}
            error={workflowRunsError}
            loading={workflowRunsLoading}
            onRetry={onRetryWorkflowRuns}
          />
        ) : null}
      </div>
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
  onSend: (event: SubmitEvent<HTMLFormElement>, isInternal: boolean) => void;
}) {
  return (
    <section aria-labelledby="ticket-conversation-title">
      <Card>
        <CardHeader className="flex flex-row items-center justify-between gap-4">
          <div>
            <CardTitle id="ticket-conversation-title" className="text-base">
              Conversation
            </CardTitle>
            <CardDescription>
              Customer-visible messages between you and the support team.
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
            <TicketMessageComposer
              label="Write a reply"
              placeholder="Reply to support"
              buttonLabel="Send reply"
              sendingLabel="Sending…"
              message={message}
              sending={sending}
              isInternal={false}
              onMessageChange={onMessageChange}
              onSend={onSend}
            />
          ) : null}
        </CardContent>
      </Card>
    </section>
  );
}

function TicketInternalNotes({
  notes,
  error,
  loading,
  onRetry,
  canViewNotes,
  canAddNote,
  message,
  sending,
  onMessageChange,
  onSend,
}: {
  notes: TicketMessage[] | undefined;
  error: unknown;
  loading: boolean;
  onRetry: () => void;
  canViewNotes: boolean;
  canAddNote: boolean;
  message: string;
  sending: boolean;
  onMessageChange: (message: string) => void;
  onSend: (event: SubmitEvent<HTMLFormElement>, isInternal: boolean) => void;
}) {
  return (
    <section aria-labelledby="ticket-internal-notes-title">
      <Card>
        <CardHeader>
          <CardTitle id="ticket-internal-notes-title" className="text-base">
            Internal notes
          </CardTitle>
          <CardDescription>
            Private to authorized support staff. Never sent to the requester.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {canViewNotes ? (
            <TicketMessages
              messages={notes}
              error={error}
              loading={loading}
              onRetry={onRetry}
              emptyMessage="No internal notes yet."
              loadingMessage="Loading internal notes…"
            />
          ) : (
            <p className="text-sm text-muted-foreground">
              Existing notes are not visible with your current permissions.
            </p>
          )}
          {canAddNote ? (
            <TicketMessageComposer
              label="Write an internal note"
              placeholder="Add a private note for the support team"
              buttonLabel="Add internal note"
              sendingLabel="Adding note…"
              message={message}
              sending={sending}
              isInternal
              onMessageChange={onMessageChange}
              onSend={onSend}
            />
          ) : null}
        </CardContent>
      </Card>
    </section>
  );
}

function TicketMessageComposer({
  label,
  placeholder,
  buttonLabel,
  sendingLabel,
  message,
  sending,
  isInternal,
  onMessageChange,
  onSend,
}: {
  label: string;
  placeholder: string;
  buttonLabel: string;
  sendingLabel: string;
  message: string;
  sending: boolean;
  isInternal: boolean;
  onMessageChange: (message: string) => void;
  onSend: (event: SubmitEvent<HTMLFormElement>, isInternal: boolean) => void;
}) {
  return (
    <form
      onSubmit={(event) => {
        onSend(event, isInternal);
      }}
      className="space-y-3 rounded-xl border bg-card p-4 shadow-sm"
    >
      <Textarea
        aria-label={label}
        placeholder={placeholder}
        rows={4}
        maxLength={10000}
        value={message}
        onChange={(event) => {
          onMessageChange(event.currentTarget.value);
        }}
        onKeyDown={(event) => {
          if (
            event.key === "Enter" &&
            (event.metaKey || event.ctrlKey) &&
            message.trim() &&
            !sending
          ) {
            event.currentTarget.form?.requestSubmit();
          }
        }}
      />
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs text-muted-foreground">
          <Kbd>⌘</Kbd> <Kbd>Enter</Kbd> to send · {message.length}/10000
        </p>
        <Button type="submit" disabled={sending || !message.trim()}>
          <Send />
          {sending ? sendingLabel : buttonLabel}
        </Button>
      </div>
    </form>
  );
}

function TicketMessages({
  messages,
  error,
  loading,
  onRetry,
  emptyMessage = "No messages in this ticket yet.",
  loadingMessage = "Loading conversation…",
}: {
  messages: TicketMessage[] | undefined;
  error: unknown;
  loading: boolean;
  onRetry: () => void;
  emptyMessage?: string;
  loadingMessage?: string;
}) {
  if (error) return <LoadError error={error} onRetry={onRetry} />;
  if (loading && !messages) {
    return <p className="text-sm text-muted-foreground">{loadingMessage}</p>;
  }
  if (!messages?.length) {
    return <p className="text-sm text-muted-foreground">{emptyMessage}</p>;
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
  canClaim,
  claiming,
  onClaim,
  canUpdate,
  updating,
  onUpdate,
}: {
  ticket: Ticket;
  history: TicketStatusHistory[] | undefined;
  historyError: unknown;
  onRetryHistory: () => void;
  canClaim: boolean;
  claiming: boolean;
  onClaim: () => void;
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
          {canClaim ? (
            <Button
              size="sm"
              variant="outline"
              className="w-full"
              disabled={claiming}
              onClick={onClaim}
            >
              {claiming ? "Claiming…" : "Claim ticket"}
            </Button>
          ) : null}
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

function TicketWorkflowHistory({
  runs,
  error,
  loading,
  onRetry,
}: {
  runs: WorkflowRun[] | undefined;
  error: unknown;
  loading: boolean;
  onRetry: () => void;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">AI workflow history</CardTitle>
        <CardDescription>Runs associated with this ticket.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {error ? (
          <LoadError error={error} onRetry={onRetry} />
        ) : loading && !runs ? (
          <p className="text-sm text-muted-foreground">Loading AI runs…</p>
        ) : runs?.length ? (
          runs.map((run) => <WorkflowRunItem key={run.run_id} run={run} />)
        ) : (
          <p className="text-sm text-muted-foreground">
            No AI workflow runs are linked to this ticket.
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function WorkflowRunItem({ run }: { run: WorkflowRun }) {
  return (
    <article className="space-y-2 rounded-lg border p-3">
      <WorkflowRunHeading run={run} />
      <WorkflowRunText run={run} />
      <WorkflowRunUsage run={run} />
    </article>
  );
}

function WorkflowRunHeading({ run }: { run: WorkflowRun }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Badge variant={run.status === "failed" ? "destructive" : "secondary"}>
        {run.status ? STATUS_LABEL[run.status] : "Queued"}
      </Badge>
      {run.purpose ? (
        <Badge variant="outline">{purposeLabel(run.purpose)}</Badge>
      ) : null}
      {run.model ? (
        <span className="font-mono text-xs text-muted-foreground">
          {run.model}
        </span>
      ) : null}
    </div>
  );
}

function WorkflowRunText({ run }: { run: WorkflowRun }) {
  return (
    <>
      {run.prompt ? (
        <p className="line-clamp-3 whitespace-pre-wrap text-xs text-muted-foreground">
          {run.prompt}
        </p>
      ) : null}
      {run.response ? (
        <p className="line-clamp-4 whitespace-pre-wrap text-sm leading-5">
          {run.response}
        </p>
      ) : null}
      {run.error ? (
        <p className="text-xs text-destructive">{run.error}</p>
      ) : null}
      {!isTerminal(run.status) ? (
        <p className="text-xs text-muted-foreground">
          Run is still in progress.
        </p>
      ) : null}
    </>
  );
}

function WorkflowRunUsage({ run }: { run: WorkflowRun }) {
  if (run.input_tokens == null && run.output_tokens == null) return null;
  return (
    <p className="text-xs text-muted-foreground">
      {run.input_tokens ?? "—"} input · {run.output_tokens ?? "—"} output tokens
    </p>
  );
}

function purposeLabel(purpose: NonNullable<WorkflowRun["purpose"]>): string {
  return purpose.replaceAll("_", " ");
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
