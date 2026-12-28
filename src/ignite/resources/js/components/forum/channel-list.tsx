import type { ReactNode } from "react";
import Link from "@/lib/link";
import { ArrowUpRight, Hash } from "lucide-react";
import { LoadError } from "@/components/common/load-error";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Channel } from "@/lib/api";
import { RelativeTime } from "@/components/common/relative-time";

interface ChannelListProps {
  channels: Channel[];
  error: unknown;
  loading: boolean;
  loaded: boolean;
  searching: boolean;
  query: string;
  onClearSearch: () => void;
  canCreateChannel: boolean;
  createAction?: ReactNode;
  onRetry: () => void;
}

/**
 * Grid of channel cards with loading, error, and empty states. When searching
 * is true, the empty state says that nothing matched the search.
 */
export function ChannelList({
  channels,
  error,
  loading,
  loaded,
  searching,
  query,
  onClearSearch,
  canCreateChannel,
  createAction,
  onRetry,
}: ChannelListProps) {
  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (loading && !loaded) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[0, 1, 2].map((item) => (
          <Skeleton key={item} className="h-32 rounded-xl" />
        ))}
      </div>
    );
  }
  if (channels.length === 0) {
    return (
      <NoChannels
        searching={searching}
        query={query}
        onClearSearch={onClearSearch}
        canCreateChannel={canCreateChannel}
        createAction={createAction}
      />
    );
  }
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {channels.map((channel) => (
        <ChannelCard key={channel.id} channel={channel} />
      ))}
    </div>
  );
}

function NoChannels({
  searching,
  query,
  onClearSearch,
  canCreateChannel,
  createAction,
}: {
  searching: boolean;
  query: string;
  onClearSearch: () => void;
  canCreateChannel: boolean;
  createAction?: ReactNode;
}) {
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Hash />
        </EmptyMedia>
        <EmptyTitle>
          {searching
            ? `No channels match “${query.trim()}”`
            : "No channels yet"}
        </EmptyTitle>
        <EmptyDescription>
          {searching
            ? "Try a different search, or clear it to see all channels."
            : canCreateChannel
              ? "Create the first channel to start a conversation."
              : "No channels have been created yet."}
        </EmptyDescription>
        {searching ? (
          <Button variant="outline" size="sm" onClick={onClearSearch}>
            Clear search
          </Button>
        ) : (
          createAction
        )}
      </EmptyHeader>
    </Empty>
  );
}

function ChannelCard({ channel }: { channel: Channel }) {
  return (
    <Link
      href={`/channels/${channel.slug}`}
      className="group rounded-xl outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
    >
      <Card className="h-full transition-all group-hover:-translate-y-0.5 group-hover:border-primary/40 group-hover:shadow-md">
        <CardHeader className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="flex size-9 items-center justify-center rounded-lg bg-accent text-accent-foreground">
              <Hash className="size-4" />
            </span>
            <ArrowUpRight
              aria-hidden="true"
              className="size-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100"
            />
          </div>
          <CardTitle className="text-base">{channel.name}</CardTitle>
          <CardDescription className="line-clamp-2 min-h-10">
            {channel.description ?? "No description yet."}
          </CardDescription>
          <p className="border-t pt-3 text-xs text-muted-foreground">
            Last active · <RelativeTime value={channel.updated_at} />
          </p>
        </CardHeader>
      </Card>
    </Link>
  );
}
