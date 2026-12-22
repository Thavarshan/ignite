import { useState } from "react";
import { CalendarDays, LoaderCircle } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { LoadError } from "@/components/common/load-error";
import { Pager } from "@/components/common/pager";
import { PAGE_SIZE } from "@/components/common/page-size";
import { usersApi, type UserActivity } from "@/lib/api";
import { useApiResource } from "@/hooks/use-api-resource";

const ACTION_LABELS: Record<string, string> = {
  "account.registered": "Account created",
  "account.invited": "Account invitation sent",
  "account.updated": "Account details updated",
  "auth.login": "Signed in",
  "auth.logout": "Signed out",
  "security.password_changed": "Password changed",
  "security.password_reset_requested": "Password reset requested",
  "access.role_assigned": "Role assigned",
  "access.role_removed": "Role removed",
  "content.thread_created": "Started a discussion",
  "content.reply_created": "Replied to a discussion",
};

function activityLabel(activity: UserActivity): string {
  const label = ACTION_LABELS[activity.action] ?? "Account activity";
  const title = activity.details?.title;
  return typeof title === "string" &&
    activity.action === "content.thread_created"
    ? `${label}: ${title}`
    : label;
}

function dateLabel(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "full",
  }).format(new Date(value));
}

function timeLabel(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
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

function ActivityFeedback({
  error,
  hasPage,
  loading,
  total,
  onRetry,
}: {
  error: unknown;
  hasPage: boolean;
  loading: boolean;
  total: number;
  onRetry: () => void;
}) {
  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (!hasPage) {
    return (
      <p
        role="status"
        className="flex items-center gap-2 text-muted-foreground"
      >
        <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
        Loading activity…
      </p>
    );
  }
  if (!loading && total === 0) {
    return <p className="text-sm text-muted-foreground">No activity yet.</p>;
  }
  return null;
}

function ActivityGroups({ entries }: { entries: UserActivity[] }) {
  return groupByDate(entries).map(([date, items]) => (
    <section key={date} aria-label={date} className="space-y-3">
      <h3 className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {date}
      </h3>
      <ol className="space-y-3 border-l pl-4">
        {items.map((item) => (
          <li key={item.id} className="relative">
            <span
              aria-hidden="true"
              className="absolute -left-[21px] top-1.5 size-2 rounded-full bg-primary"
            />
            <p className="text-sm font-medium">{activityLabel(item)}</p>
            <p className="text-xs text-muted-foreground">
              <time dateTime={item.occurred_at}>
                {timeLabel(item.occurred_at)}
              </time>
              {item.actor_name ? ` · by ${item.actor_name}` : ""}
            </p>
          </li>
        ))}
      </ol>
    </section>
  ));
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
    <div className="flex items-center justify-between border-t pt-4">
      <p className="text-xs text-muted-foreground">
        {offset + 1}–{Math.min(offset + count, total)} of {total}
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

/**
 * Shows a user's durable account and community history grouped by date.
 */
export function UserActivityTimeline({
  token,
  username,
}: {
  token: string;
  username: string;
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
  const entries = page?.data ?? [];
  const total = page?.total ?? 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <CalendarDays aria-hidden="true" className="size-4 text-primary" />
          Activity
        </CardTitle>
        <CardDescription>
          Account and community activity, newest first.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <ActivityFeedback
          error={activity.error}
          hasPage={Boolean(page)}
          loading={activity.loading}
          total={total}
          onRetry={activity.reload}
        />
        <ActivityGroups entries={entries} />
        {page ? (
          <ActivityPager
            offset={offset}
            count={entries.length}
            total={total}
            loading={activity.loading}
            onOffsetChange={setOffset}
          />
        ) : null}
      </CardContent>
    </Card>
  );
}
