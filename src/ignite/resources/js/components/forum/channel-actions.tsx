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
  isAdmin: boolean;
  canStartThread: boolean;
  deleting: boolean;
  onChannelSaved: (channel: Channel) => void;
  onDelete: () => Promise<void>;
  onThreadSaved: (thread: Thread) => void;
}

/**
 * Header actions for a channel page. Administrators can edit or delete the
 * channel, and users who may create threads can start one.
 */
export function ChannelActions({
  token,
  slug,
  channel,
  isAdmin,
  canStartThread,
  deleting,
  onChannelSaved,
  onDelete,
  onThreadSaved,
}: ChannelActionsProps) {
  return (
    <>
      {isAdmin && channel ? (
        <>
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
        </>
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
