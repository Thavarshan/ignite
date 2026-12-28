import Head from "@/lib/head";
import { type ReactNode } from "react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { PageLoader } from "@/components/auth/page-loader";
import { LoadError } from "@/components/common/load-error";
import { AppShell } from "@/components/layout/app-shell";
import { TicketDetails } from "@/components/tickets/ticket-details";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { useTicketActions } from "@/hooks/use-ticket-actions";
import { ticketsApi, workflowsApi } from "@/lib/api";
import { useRouter } from "@/lib/router";

/** Support conversation, lifecycle, and staff-only ticket controls. */
export default function TicketPage() {
  const router = useRouter();
  const { status, token } = useRequireAuth();
  const rawId =
    typeof router.query.ticketId === "string" ? router.query.ticketId : "";
  const ticketId = /^\d+$/.test(rawId) ? Number(rawId) : 0;

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading support ticket..." />;
  }

  return <TicketContent token={token} ticketId={ticketId} />;
}

function TicketContent({
  token,
  ticketId,
}: {
  token: string;
  ticketId: number;
}) {
  const { can, isAdmin, roles, user } = useAuth();
  const ticket = useApiResource(
    ticketResourceKey(token, ticketId, "ticket"),
    () => ticketsApi.get(token, ticketId),
  );
  const messages = useApiResource(
    ticketResourceKey(token, ticketId, "ticket-messages"),
    () => ticketsApi.messages(token, ticketId),
  );
  const history = useApiResource(
    ticketResourceKey(token, ticketId, "ticket-history"),
    () => ticketsApi.history(token, ticketId),
  );
  const workflowRuns = useApiResource(
    workflowRunsResourceKey(can, token, ticketId),
    () => workflowsApi.forTicket(token, ticketId),
  );
  const actions = useTicketActions({
    token,
    ticketId,
    onMessageSaved: () => {
      messages.reload();
      ticket.reload();
    },
    onTicketUpdated: () => {
      ticket.reload();
      history.reload();
    },
  });

  if (ticket.error) {
    return (
      <TicketFrame title="Support ticket">
        <LoadError error={ticket.error} onRetry={ticket.reload} />
      </TicketFrame>
    );
  }

  const current = ticket.data;
  const title = current?.title ?? "Support ticket";
  const canReply = canReplyToTicket(can);

  if (ticket.loading && !current) {
    return (
      <TicketFrame title="Support ticket">
        <Card>
          <CardContent className="space-y-3 py-6">
            <div className="h-5 w-1/2 animate-pulse rounded bg-muted" />
            <div className="h-4 w-1/3 animate-pulse rounded bg-muted" />
          </CardContent>
        </Card>
      </TicketFrame>
    );
  }

  if (!current) {
    return (
      <TicketFrame title={title}>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Ticket not found</CardTitle>
            <CardDescription>
              Check the ticket number or return to your support tickets.
            </CardDescription>
          </CardHeader>
        </Card>
      </TicketFrame>
    );
  }

  const permissions = ticketPermissions(
    can,
    isAdmin,
    roles,
    Boolean(user),
    current.assigned_to === null,
  );

  return (
    <TicketFrame
      title={title}
      description={`Ticket #${current.number} · Opened by ${current.requester.name}`}
    >
      <TicketDetails
        ticket={current}
        messages={messages.data?.data}
        messagesError={messages.error}
        messagesLoading={messages.loading}
        onRetryMessages={messages.reload}
        history={history.data?.data}
        historyError={history.error}
        onRetryHistory={history.reload}
        canReply={canReply}
        canViewNotes={permissions.canViewNotes}
        canAddNote={permissions.canAddNote}
        canUpdate={permissions.canUpdate}
        canClaim={permissions.canClaim}
        claiming={actions.updating}
        message={actions.message}
        sending={actions.sending}
        updating={actions.updating}
        onMessageChange={actions.setMessage}
        onSend={(event, isInternal) => {
          void actions.send(event, isInternal);
        }}
        onUpdate={(status, priority) => {
          void actions.update(status, priority);
        }}
        onClaim={() => {
          if (user) {
            void actions.claim(user.id);
          }
        }}
        canViewWorkflows={can("workflows:read")}
        workflowRuns={workflowRuns.data?.data}
        workflowRunsError={workflowRuns.error}
        workflowRunsLoading={workflowRuns.loading}
        onRetryWorkflowRuns={workflowRuns.reload}
      />
    </TicketFrame>
  );
}

function ticketResourceKey(
  token: string,
  ticketId: number,
  resource: string,
): string | null {
  return ticketId > 0 ? `${resource}:${token}:${ticketId}` : null;
}

function workflowRunsResourceKey(
  can: (permission: string) => boolean,
  token: string,
  ticketId: number,
): string | null {
  return can("workflows:read")
    ? ticketResourceKey(token, ticketId, "ticket-workflow-runs")
    : null;
}

function canReplyToTicket(can: (permission: string) => boolean): boolean {
  return can("tickets:create") || can("tickets:update");
}

function ticketPermissions(
  can: (permission: string) => boolean,
  isAdmin: boolean,
  roles: string[],
  hasUser: boolean,
  isUnassigned: boolean,
): {
  canViewNotes: boolean;
  canAddNote: boolean;
  canUpdate: boolean;
  canClaim: boolean;
} {
  const canUpdate = can("tickets:update");
  const isAgentOrAdmin = isAdmin || roles.includes("agent");
  return {
    canViewNotes: can("ticket_notes:read"),
    canAddNote: can("ticket_notes:create") && isAgentOrAdmin,
    canUpdate,
    canClaim: hasUser && isUnassigned && canUpdate && isAgentOrAdmin,
  };
}

function TicketFrame({
  title,
  description,
  children,
}: {
  title: string;
  description?: string;
  children: ReactNode;
}) {
  return (
    <>
      <Head>
        <title>{`${title} · Ignite`}</title>
      </Head>
      <AppShell
        title={title}
        description={description}
        breadcrumbs={[
          { label: "Support tickets", href: "/tickets" },
          { label: title },
        ]}
      >
        {children}
      </AppShell>
    </>
  );
}
