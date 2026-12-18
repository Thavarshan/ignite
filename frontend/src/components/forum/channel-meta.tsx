import { CalendarDays, Clock, MessagesSquare } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { RelativeTime } from "@/components/common/relative-time";
import type { Channel, Thread } from "@/lib/api";

interface ChannelMetaProps {
  channel: Channel | undefined;
  threads: Thread[] | undefined;
}

/**
 * Line of facts under a channel's title: when it was created, how many threads
 * are on the page being shown, when it last saw activity, and a button to copy
 * a link to it.
 */
export function ChannelMeta({ channel, threads }: ChannelMetaProps) {
  if (!channel) {
    return null;
  }
  const link =
    typeof window === "undefined"
      ? `/channels/${channel.slug}`
      : `${window.location.origin}/channels/${channel.slug}`;

  return (
    <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-muted-foreground">
      <li className="flex items-center gap-1.5">
        <CalendarDays className="size-4" />
        Created <RelativeTime value={channel.created_at} />
      </li>
      <li className="flex items-center gap-1.5">
        <Clock className="size-4" />
        Active <RelativeTime value={channel.updated_at} />
      </li>
      {threads ? (
        <li className="flex items-center gap-1.5">
          <MessagesSquare className="size-4" />
          {threads.length} {threads.length === 1 ? "thread" : "threads"} on this
          page
        </li>
      ) : null}
      <li>
        <CopyButton value={link} label="Copy channel link" />
      </li>
    </ul>
  );
}
