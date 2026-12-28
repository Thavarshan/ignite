import { useState } from "react";
import {
  Activity,
  KeyRound,
  LogIn,
  LogOut,
  Mail,
  MessageCircle,
  MessageSquare,
  MessageSquarePlus,
  ShieldCheck,
  StickyNote,
  TicketCheck,
  TicketPlus,
  UserCheck,
  UserRoundPen,
  UserRoundPlus,
  type LucideIcon,
} from "lucide-react";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { LoadError } from "@/components/common/load-error";
import { Pager } from "@/components/common/pager";
import { PAGE_SIZE } from "@/components/common/page-size";
import { RelativeTime } from "@/components/common/relative-time";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { usersApi, type UserActivity, type UserActivityPage } from "@/lib/api";
import { useApiResource } from "@/hooks/use-api-resource";

interface ActivityPresentation {
  label: string;
  icon: LucideIcon;
}

const ACTIONS: Record<string, ActivityPresentation> = {
  "account.registered": { label: "Account created", icon: UserRoundPlus },
  "account.invited": { label: "Invitation sent", icon: Mail },
  "account.updated": { label: "Profile updated", icon: UserRoundPen },
  "auth.login": { label: "Signed in", icon: LogIn },
  "auth.logout": { label: "Signed out", icon: LogOut },
  "security.password_changed": {
    label: "Password changed",
    icon: KeyRound,
  },
  "security.password_reset_requested": {
    label: "Password reset requested",
    icon: KeyRound,
  },
  "access.role_assigned": { label: "Role assigned", icon: ShieldCheck },
  "access.role_removed": { label: "Role removed", icon: ShieldCheck },
  "content.thread_created": {
    label: "Started a discussion",
    icon: MessageSquarePlus,
  },
  "content.reply_created": {
    label: "Replied to a discussion",
    icon: MessageCircle,
  },
  "support.ticket_created": {
    label: "Opened a support ticket",
    icon: TicketPlus,
  },
  "support.ticket_updated": {
    label: "Updated a support ticket",
    icon: TicketCheck,
  },
  "support.ticket_assigned": {
    label: "Assigned a support ticket",
    icon: UserCheck,
  },
  "support.ticket_unassigned": {
    label: "Unassigned a support ticket",
    icon: UserCheck,
  },
  "support.ticket_message_created": {
    label: "Replied to a support ticket",
    icon: MessageSquare,
  },
  "support.ticket_note_created": {
    label: "Added an internal ticket note",
    icon: StickyNote,
  },
};

const DEFAULT_ACTIVITY: ActivityPresentation = {
  label: "Account activity",
  icon: Activity,
};

function dateLabel(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
  }).format(new Date(value));
}

function groupByDate(entries: UserActivity[]): [string, UserActivity[]][] {
  const groups = new Map<string, UserActivity[]>();
  for (const item of entries) {
    const date = dateLabel(item.occurred_at);
    const items = groups.get(date);
    if (items) {
      items.push(item);
    } else {
      groups.set(date, [item]);
    }
  }
  return [...groups.entries()];
}

function ActivitySkeleton() {
  return (
    <div role="status" aria-label="Loading activity" className="space-y-4">
      <Skeleton className="h-4 w-28" />
      {Array.from({ length: 3 }, (_, index) => (
        <div key={index} className="flex items-start gap-3">
          <Skeleton className="size-8 shrink-0 rounded-full" />
          <div className="flex-1 space-y-2 pt-1">
            <Skeleton className="h-4 w-40 max-w-full" />
            <Skeleton className="h-3 w-28" />
          </div>
        </div>
      ))}
    </div>
  );
}

function ActivityEmpty() {
  return (
    <Empty className="rounded-lg border-0 bg-muted/30 py-8">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Activity aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No activity yet</EmptyTitle>
        <EmptyDescription>
          Account and community activity will appear here as it happens.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  );
}

function ActivityGroups({
  entries,
  isSelf,
  profileName,
}: {
  entries: UserActivity[];
  isSelf: boolean;
  profileName: string;
}) {
  return (
    <div className="space-y-6">
      {groupByDate(entries).map(([date, items]) => (
        <ActivityDateGroup
          key={date}
          date={date}
          items={items}
          isSelf={isSelf}
          profileName={profileName}
        />
      ))}
    </div>
  );
}

function ActivityDateGroup({
  date,
  items,
  isSelf,
  profileName,
}: {
  date: string;
  items: UserActivity[];
  isSelf: boolean;
  profileName: string;
}) {
  return (
    <section aria-label={date} className="space-y-3">
      <h3 className="text-sm font-medium text-foreground">{date}</h3>
      <ol className="relative space-y-4 before:absolute before:bottom-4 before:left-[15px] before:top-4 before:w-px before:bg-border">
        {items.map((item) => (
          <ActivityEntry
            key={item.id}
            item={item}
            isSelf={isSelf}
            profileName={profileName}
          />
        ))}
      </ol>
    </section>
  );
}

function ActivityEntry({
  item,
  isSelf,
  profileName,
}: {
  item: UserActivity;
  isSelf: boolean;
  profileName: string;
}) {
  const presentation = ACTIONS[item.action] ?? DEFAULT_ACTIVITY;
  const Icon = presentation.icon;
  const title = activityTitle(item);
  const actor = activityActor(item, isSelf, profileName);

  return (
    <li className="relative grid min-w-0 grid-cols-[2rem_minmax(0,1fr)] gap-3">
      <span className="z-10 flex size-8 items-center justify-center rounded-full bg-muted text-muted-foreground ring-4 ring-card">
        <Icon aria-hidden="true" className="size-4" />
      </span>
      <div className="min-w-0 space-y-1 pt-0.5">
        <p className="text-sm font-medium leading-snug">{presentation.label}</p>
        {title ? (
          <p className="break-words text-sm text-muted-foreground">{title}</p>
        ) : null}
        <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
          <RelativeTime value={item.occurred_at} />
          {actor ? (
            <>
              <span aria-hidden="true">·</span>
              <span>by {actor}</span>
            </>
          ) : null}
        </p>
      </div>
    </li>
  );
}

function ticketUpdateTitle(
  ticketId: string | number,
  details?: Record<string, string | number> | null,
): string {
  const parts: string[] = [];
  if (details?.status) parts.push(`status to ${details.status}`);
  if (details?.priority) parts.push(`priority to ${details.priority}`);
  if (details?.category) parts.push(`category to ${details.category}`);
  if (details?.team) parts.push(`team to ${details.team}`);
  if (parts.length > 0) {
    return `Ticket #${ticketId} changed ${parts.join(", ")}`;
  }
  return `Ticket #${ticketId}`;
}

function ticketActivityTitle(
  action: string,
  details?: Record<string, string | number> | null,
): string | null {
  const ticketId = details?.ticket_id;
  if (ticketId === undefined) return null;
  if (action === "support.ticket_updated") {
    return ticketUpdateTitle(ticketId, details);
  }
  if (action === "support.ticket_assigned") {
    const assignee = details?.assigned_to_id;
    return assignee !== undefined
      ? `Ticket #${ticketId} assigned to agent #${assignee}`
      : `Ticket #${ticketId}`;
  }
  if (action === "support.ticket_unassigned") {
    return `Ticket #${ticketId} assignment cleared`;
  }
  return `Ticket #${ticketId}`;
}

function activityTitle(item: UserActivity): string | null {
  const title = item.details?.title;
  if (
    typeof title === "string" &&
    (item.action === "content.thread_created" ||
      item.action === "support.ticket_created")
  ) {
    return title;
  }
  if (item.action.startsWith("support.ticket_")) {
    return ticketActivityTitle(item.action, item.details);
  }
  return null;
}

function activityActor(
  item: UserActivity,
  isSelf: boolean,
  profileName: string,
): string | null {
  return item.actor_name && !(isSelf && item.actor_name === profileName)
    ? item.actor_name
    : null;
}

function ActivityPager({
  offset,
  count,
  total,
  loading,
  onOffsetChange,
}: {
  offset: number;
  count: number;
  total: number;
  loading: boolean;
  onOffsetChange: (offset: number) => void;
}) {
  if (total <= PAGE_SIZE) {
    return null;
  }
  return (
    <div className="flex flex-col gap-3 border-t pt-4 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-xs text-muted-foreground">
        Showing {offset + 1}–{Math.min(offset + count, total)} of {total}
      </p>
      <Pager
        offset={offset}
        limit={PAGE_SIZE}
        count={count}
        total={total}
        loading={loading}
        onOffsetChange={onOffsetChange}
      />
    </div>
  );
}

function ActivityCount({ total }: { total: number | undefined }) {
  if (!total) {
    return null;
  }
  return (
    <CardAction>
      <Badge variant="secondary">
        {total} {total === 1 ? "event" : "events"}
      </Badge>
    </CardAction>
  );
}

function ActivityBody({
  error,
  page,
  loading,
  offset,
  isSelf,
  profileName,
  onRetry,
  onOffsetChange,
}: {
  error: unknown;
  page: UserActivityPage | undefined;
  loading: boolean;
  offset: number;
  isSelf: boolean;
  profileName: string;
  onRetry: () => void;
  onOffsetChange: (offset: number) => void;
}) {
  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (!page) {
    return <ActivitySkeleton />;
  }
  if (page.total === 0) {
    return <ActivityEmpty />;
  }
  return (
    <div className="space-y-5">
      <ActivityGroups
        entries={page.data}
        isSelf={isSelf}
        profileName={profileName}
      />
      <ActivityPager
        offset={offset}
        count={page.data.length}
        total={page.total}
        loading={loading}
        onOffsetChange={onOffsetChange}
      />
    </div>
  );
}

/**
 * Shows a user's durable account and community history grouped by date.
 */
export function UserActivityTimeline({
  token,
  username,
  isSelf = false,
  profileName = "",
}: {
  token: string;
  username: string;
  isSelf?: boolean;
  profileName?: string;
}) {
  const [offset, setOffset] = useState(0);
  const activity = useApiResource(
    `user-activity:${token}:${username}:${offset}`,
    async () => ({
      page: await usersApi.activity(token, username, {
        limit: PAGE_SIZE,
        offset,
      }),
      offset,
    }),
  );

  const page =
    activity.data?.offset === offset ? activity.data.page : undefined;

  return (
    <Card className="max-w-xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Activity aria-hidden="true" className="size-4 text-primary" />
          Activity
        </CardTitle>
        <ActivityCount total={page?.total} />
        <CardDescription>
          Recent account and community activity.
        </CardDescription>
      </CardHeader>
      <CardContent aria-busy={activity.loading}>
        <ActivityBody
          error={activity.error}
          page={page}
          loading={activity.loading}
          offset={offset}
          isSelf={isSelf}
          profileName={profileName}
          onRetry={activity.reload}
          onOffsetChange={setOffset}
        />
      </CardContent>
    </Card>
  );
}
