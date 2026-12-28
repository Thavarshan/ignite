import Head from "@/lib/head";
import { useEffect, useState } from "react";
import { LifeBuoy, Plus } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { CreateTicketDialog } from "@/components/tickets/create-ticket-dialog";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { Pager } from "@/components/common/pager";
import { ResourceView } from "@/components/common/resource-view";
import { RelativeTime } from "@/components/common/relative-time";
import { SearchField } from "@/components/common/search-field";
import { AppShell } from "@/components/layout/app-shell";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { useRouter } from "@/lib/router";
import { PAGE_SIZE } from "@/components/common/page-size";
import { ticketsApi, type Ticket } from "@/lib/api";
import {
  TICKET_PRIORITY_LABEL,
  TICKET_STATUS_LABEL,
} from "@/lib/ticket-status";
import Link from "@/lib/link";

/**
 * Customer and support-agent ticket list backed by the authorized API queue.
 */
export default function TicketsPage() {
  const router = useRouter();
  const { status, token } = useRequireAuth();
  const { can } = useAuth();
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setSearch(query.trim());
    }, 250);
    return () => {
      window.clearTimeout(timeout);
    };
  }, [query]);
  const allowed = can("tickets:read");
  const tickets = useApiResource(
    token && allowed ? `tickets:${token}:${offset}:${search}` : null,
    () =>
      ticketsApi.list(token ?? "", {
        limit: PAGE_SIZE,
        offset,
        search: search || undefined,
      }),
  );

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading support tickets..." />;
  }

  function handleCreated(ticket: Ticket) {
    if (can("tickets:read")) {
      void router.push(`/tickets/${ticket.id}`);
    }
  }

  return (
    <>
      <Head>
        <title>Support tickets · Ignite</title>
      </Head>
      <AppShell
        title="Support tickets"
        description="Open a request or follow up on a conversation with support."
        actions={
          can("tickets:create") ? (
            <CreateTicketDialog
              token={token}
              onSaved={handleCreated}
              trigger={
                <Button size="sm">
                  <Plus />
                  New ticket
                </Button>
              }
            />
          ) : null
        }
      >
        <ResourceView
          allowed={allowed}
          error={tickets.error}
          loading={tickets.loading}
          loaded={Boolean(tickets.data)}
          onRetry={tickets.reload}
          skeleton={<ListSkeleton rows={4} rowClassName="h-20 w-full" />}
        >
          <SearchField
            label="Search tickets"
            placeholder="Search tickets"
            value={query}
            className="max-w-sm"
            onChange={(value) => {
              setQuery(value);
              setOffset(0);
            }}
          />
          <TicketList
            tickets={tickets.data?.data ?? []}
            offset={offset}
            onOffsetChange={setOffset}
            loading={tickets.loading}
            searching={Boolean(search)}
          />
        </ResourceView>
      </AppShell>
    </>
  );
}

function TicketList({
  tickets,
  offset,
  onOffsetChange,
  loading,
  searching,
}: {
  tickets: Ticket[];
  offset: number;
  onOffsetChange: (offset: number) => void;
  loading: boolean;
  searching: boolean;
}) {
  if (tickets.length === 0) {
    return (
      <Empty className="min-h-56 border bg-card">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <LifeBuoy />
          </EmptyMedia>
          <EmptyTitle>
            {searching ? "No matching tickets" : "No support tickets yet"}
          </EmptyTitle>
          <EmptyDescription>
            {searching
              ? "Try a different search term."
              : "Open a ticket to start a conversation with the support team."}
          </EmptyDescription>
        </EmptyHeader>
      </Empty>
    );
  }

  return (
    <div className="space-y-4">
      <div className="space-y-3">
        {tickets.map((ticket) => (
          <Link
            key={ticket.id}
            href={`/tickets/${ticket.id}`}
            className="group block rounded-xl outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <Card
              size="sm"
              className="transition-colors group-hover:border-primary/30 group-hover:bg-muted/20"
            >
              <CardContent className="flex flex-wrap items-center justify-between gap-4">
                <div className="min-w-0 flex-1 space-y-1">
                  <p className="font-medium leading-5 group-hover:text-primary">
                    #{ticket.number} · {ticket.title}
                  </p>
                  <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                    <span>{ticket.requester.name}</span>
                    <span aria-hidden="true">·</span>
                    <span>
                      Updated <RelativeTime value={ticket.updated_at} />
                    </span>
                    {ticket.category ? (
                      <>
                        <span aria-hidden="true">·</span>
                        <span>{ticket.category}</span>
                      </>
                    ) : null}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge
                    variant={ticket.status === "open" ? "default" : "secondary"}
                  >
                    {TICKET_STATUS_LABEL[ticket.status]}
                  </Badge>
                  <Badge variant="outline">
                    {TICKET_PRIORITY_LABEL[ticket.priority]}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
      <Pager
        offset={offset}
        limit={PAGE_SIZE}
        count={tickets.length}
        loading={loading}
        onOffsetChange={onOffsetChange}
      />
    </div>
  );
}
