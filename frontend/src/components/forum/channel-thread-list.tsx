import Link from "next/link";
import { MessageSquarePlus } from "lucide-react";
import { LoadError } from "@/components/common/load-error";
import { PagedSection } from "@/components/common/paged-section";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Thread } from "@/lib/api";
import { formatRelative } from "@/lib/format";

interface ChannelThreadListProps {
  error: unknown;
  loading: boolean;
  threads: Thread[] | undefined;
  offset: number;
  onOffsetChange: (offset: number) => void;
  onRetry: () => void;
}

/**
 * Thread table for a channel page, with paging. Shows an error with retry, a
 * skeleton during the first load, or an empty state when there are no threads.
 */
export function ChannelThreadList({
  error,
  loading,
  threads,
  offset,
  onOffsetChange,
  onRetry,
}: ChannelThreadListProps) {
  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (loading && !threads) {
    return <ListSkeleton rows={4} rowClassName="h-14 w-full" />;
  }

  const rows = threads ?? [];
  if (rows.length === 0) {
    return (
      <Empty className="border">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <MessageSquarePlus />
          </EmptyMedia>
          <EmptyTitle>The first word is yours</EmptyTitle>
          <EmptyDescription>
            No threads here yet. Start one and the conversation begins.
          </EmptyDescription>
        </EmptyHeader>
      </Empty>
    );
  }

  return (
    <PagedSection
      offset={offset}
      count={rows.length}
      onOffsetChange={onOffsetChange}
    >
      <div className="rounded-xl border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Thread</TableHead>
              <TableHead className="hidden md:table-cell">Started by</TableHead>
              <TableHead className="text-right">Last activity</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((thread) => (
              <TableRow key={thread.id}>
                <TableCell>
                  <Link
                    href={`/threads/${thread.slug}`}
                    className="font-medium hover:underline"
                  >
                    {thread.title}
                  </Link>
                  {thread.assigned_to ? (
                    <Badge variant="secondary" className="ml-2">
                      With {thread.assigned_to.name}
                    </Badge>
                  ) : null}
                </TableCell>
                <TableCell className="hidden md:table-cell">
                  <div className="flex items-center gap-2">
                    <UserAvatar name={thread.author.name} className="size-6" />
                    <span className="text-sm">
                      <Link
                        href={`/users/${thread.author.username}`}
                        className="hover:underline"
                      >
                        {thread.author.name}
                      </Link>
                      <span className="ml-1 text-xs text-muted-foreground">
                        @{thread.author.username}
                      </span>
                    </span>
                  </div>
                </TableCell>
                <TableCell className="text-right text-muted-foreground">
                  <time dateTime={thread.updated_at}>
                    {formatRelative(thread.updated_at)}
                  </time>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </PagedSection>
  );
}
