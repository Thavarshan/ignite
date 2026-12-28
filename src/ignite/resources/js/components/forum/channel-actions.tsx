import { MessageSquarePlus, Pencil, Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { ThreadDialog } from "@/components/forum/thread-dialog";
import { Button } from "@/components/ui/button";
import type { Channel, Thread } from "@/lib/api";

interface ChannelActionsProps {
  token: string;
  slug: string;
  channel: Channel | undefined;
  canEdit: boolean;
  canDelete: boolean;
  canStartThread: boolean;
  deleting: boolean;
  onChannelSaved: (channel: Channel) => void;
  onDelete: () => Promise<void>;
  onThreadSaved: (thread: Thread) => void;
}

/**
 * Header actions for a channel page, shown only for the corresponding
 * permissions.
 */
export function ChannelActions({
  token,
  slug,
  channel,
  canEdit,
  canDelete,
  canStartThread,
  deleting,
  onChannelSaved,
  onDelete,
  onThreadSaved,
}: ChannelActionsProps) {
  return (
    <>
      {canEdit && channel ? (
        <ChannelDialog
          token={token}
          channel={channel}
          onSaved={onChannelSaved}
          trigger={
            <Button variant="outline" size="sm">
              <Pencil />
              Edit
            </Button>
          }
        />
      ) : null}
      {canDelete && channel ? (
        <ConfirmDialog
          title="Delete this channel?"
          description="The channel and every thread in it will be removed. This cannot be undone."
          pending={deleting}
          onConfirm={onDelete}
          trigger={
            <Button variant="outline" size="sm">
              <Trash2 />
              Delete
            </Button>
          }
        />
      ) : null}
      {canStartThread && slug ? (
        <ThreadDialog
          token={token}
          channelSlug={slug}
          onSaved={onThreadSaved}
          trigger={
            <Button size="sm">
              <MessageSquarePlus />
              Start a thread
            </Button>
          }
        />
      ) : null}
    </>
  );
}
