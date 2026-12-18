import Link from "next/link";
import { useState } from "react";
import { ArrowDownUp, MessageSquarePlus, Search } from "lucide-react";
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
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from "@/components/ui/hover-card";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import type { Thread } from "@/lib/api";
import { formatRelative } from "@/lib/format";

type SortOrder = "latest" | "oldest" | "title";

interface ChannelThreadListProps {
  error: unknown;
  loading: boolean;
  threads: Thread[] | undefined;
  offset: number;
  onOffsetChange: (offset: number) => void;
  onRetry: () => void;
}

function sortThreads(threads: Thread[], order: SortOrder): Thread[] {
  const sorted = [...threads];
  if (order === "title") {
    return sorted.sort((a, b) => a.title.localeCompare(b.title));
  }
  const direction = order === "latest" ? -1 : 1;
  return sorted.sort(
    (a, b) => direction * (Date.parse(a.updated_at) - Date.parse(b.updated_at)),
  );
}

/**
 * Thread list for a channel page, with paging. Shows an error with retry, a
 * skeleton during the first load, or an empty state when there are no threads.
 * A search box and a sort control reorder and filter the threads on the
 * current page only.
 */
export function ChannelThreadList({
  error,
  loading,
  threads,
  offset,
  onOffsetChange,
  onRetry,
}: ChannelThreadListProps) {
  const [query, setQuery] = useState("");
  const [order, setOrder] = useState<SortOrder>("latest");

  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (loading && !threads) {
    return <ListSkeleton rows={4} rowClassName="h-16 w-full" />;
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

  const needle = query.trim().toLowerCase();
  const visible = sortThreads(
    rows.filter(
      (thread) =>
        needle === "" ||
        thread.title.toLowerCase().includes(needle) ||
        thread.author.name.toLowerCase().includes(needle),
    ),
    order,
  );

  return (
    <PagedSection
      offset={offset}
      count={rows.length}
      onOffsetChange={onOffsetChange}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <InputGroup className="max-w-xs">
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          <InputGroupInput
            aria-label="Search threads"
            placeholder="Search this page"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
            }}
          />
        </InputGroup>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <ArrowDownUp className="size-4" />
          <ToggleGroup
            type="single"
            variant="outline"
            size="sm"
            aria-label="Sort threads"
            value={order}
            onValueChange={(value) => {
              if (value) {
                setOrder(value as SortOrder);
              }
            }}
          >
            <ToggleGroupItem value="latest">Latest</ToggleGroupItem>
            <ToggleGroupItem value="oldest">Oldest</ToggleGroupItem>
            <ToggleGroupItem value="title">Title</ToggleGroupItem>
          </ToggleGroup>
        </div>
      </div>

      {visible.length === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <Search />
            </EmptyMedia>
            <EmptyTitle>No threads match your search</EmptyTitle>
            <EmptyDescription>
              Try a different word, or page through the channel.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="divide-y overflow-hidden rounded-xl border bg-card">
          {visible.map((thread) => (
            <ThreadRow key={thread.id} thread={thread} />
          ))}
        </ul>
      )}
    </PagedSection>
  );
}

function ThreadRow({ thread }: { thread: Thread }) {
  return (
    <li className="relative flex items-center gap-4 px-5 py-4 transition-colors hover:bg-muted/50">
      <UserAvatar name={thread.author.name} className="size-9" />
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            href={`/threads/${thread.slug}`}
            className="font-medium after:absolute after:inset-0 hover:text-primary"
          >
            {thread.title}
          </Link>
          {thread.assigned_to ? (
            <Badge variant="secondary">With {thread.assigned_to.name}</Badge>
          ) : null}
        </div>
        <p className="text-sm text-muted-foreground">
          <HoverCard openDelay={200}>
            <HoverCardTrigger asChild>
              <Link
                href={`/users/${thread.author.username}`}
                className="relative z-10 font-medium text-foreground/80 hover:underline"
              >
                {thread.author.name}
              </Link>
            </HoverCardTrigger>
            <HoverCardContent className="flex w-64 items-center gap-3">
              <UserAvatar name={thread.author.name} className="size-10" />
              <div className="min-w-0 leading-tight">
                <p className="truncate text-sm font-medium">
                  {thread.author.name}
                </p>
                <p className="truncate text-xs text-muted-foreground">
                  @{thread.author.username}
                </p>
              </div>
            </HoverCardContent>
          </HoverCard>
          <span className="ml-1 text-xs">@{thread.author.username}</span>
        </p>
      </div>
      <time
        className="shrink-0 text-xs text-muted-foreground"
        dateTime={thread.updated_at}
      >
        {formatRelative(thread.updated_at)}
      </time>
    </li>
  );
}
