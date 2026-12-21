import Link from "@/lib/link";
import { Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import type { Thread } from "@/lib/api";
import { CopyButton } from "@/components/common/copy-button";
import { Hint } from "@/components/common/hint";
import { RelativeTime } from "@/components/common/relative-time";
import { formatDateTime, isEdited, readingMinutes } from "@/lib/format";

interface ThreadPostProps {
  thread: Thread;
  canDelete: boolean;
  deleting: boolean;
  onDelete: () => Promise<void>;
}

function permalink(slug: string): string {
  return typeof window === "undefined"
    ? `/threads/${slug}`
    : `${window.location.origin}/threads/${slug}`;
}

/**
 * Card with the original post of a thread: its author, time, assignee, body,
 * and a confirmed delete action when canDelete is true.
 */
export function ThreadPost({
  thread,
  canDelete,
  deleting,
  onDelete,
}: ThreadPostProps) {
  return (
    <Card className="shadow-sm">
      <CardContent className="space-y-5 pt-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <UserAvatar name={thread.author.name} className="size-11" />
            <div className="leading-tight">
              <p className="text-sm font-medium">
                <Link
                  href={`/users/${thread.author.username}`}
                  className="hover:underline"
                >
                  {thread.author.name}
                </Link>
              </p>
              <p className="text-xs text-muted-foreground">
                @{thread.author.username}
              </p>
              <p className="text-xs text-muted-foreground">
                <RelativeTime value={thread.created_at} />
                {isEdited(thread.created_at, thread.updated_at) ? (
                  <Hint label={`Edited ${formatDateTime(thread.updated_at)}`}>
                    <span tabIndex={0}> · edited</span>
                  </Hint>
                ) : null}
                {` · ${readingMinutes(thread.body)} min read`}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <CopyButton value={permalink(thread.slug)} label="Copy link" />
            {thread.assigned_to ? (
              <Badge variant="secondary">With {thread.assigned_to.name}</Badge>
            ) : null}
            {canDelete ? (
              <ConfirmDialog
                title="Delete this thread?"
                description="The thread and all of its replies will be removed."
                pending={deleting}
                onConfirm={onDelete}
                trigger={
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-destructive"
                  >
                    <Trash2 />
                    Delete
                  </Button>
                }
              />
            ) : null}
          </div>
        </div>
        <Separator />
        <p className="whitespace-pre-wrap text-base leading-7">{thread.body}</p>
      </CardContent>
    </Card>
  );
}
