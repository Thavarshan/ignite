import Link from "next/link";
import { Hash } from "lucide-react";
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
import { Skeleton } from "@/components/ui/skeleton";
import type { Channel } from "@/lib/api";
import { formatRelative } from "@/lib/format";

interface ChannelListProps {
  channels: Channel[];
  error: unknown;
  loading: boolean;
  loaded: boolean;
  searching: boolean;
  isAdmin: boolean;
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
  isAdmin,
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
    return <NoChannels searching={searching} isAdmin={isAdmin} />;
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
  isAdmin,
}: {
  searching: boolean;
  isAdmin: boolean;
}) {
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Hash />
        </EmptyMedia>
        <EmptyTitle>
          {searching ? "No channels match your search" : "No channels yet"}
        </EmptyTitle>
        <EmptyDescription>
          {searching
            ? "Try a different word."
            : isAdmin
              ? "Create the first channel to start a conversation."
              : "An administrator has not created any channels yet."}
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  );
}

function ChannelCard({ channel }: { channel: Channel }) {
  return (
    <Link href={`/channels/${channel.slug}`} className="group">
      <Card className="h-full transition-colors group-hover:border-foreground/25">
        <CardHeader className="space-y-2">
          <CardTitle className="flex items-center gap-2 text-base">
            <Hash className="size-4 text-muted-foreground" />
            {channel.name}
          </CardTitle>
          <CardDescription className="line-clamp-2 min-h-10">
            {channel.description ?? "No description yet."}
          </CardDescription>
          <p className="pt-2 text-xs text-muted-foreground">
            Active {formatRelative(channel.updated_at)}
          </p>
        </CardHeader>
      </Card>
    </Link>
  );
}
