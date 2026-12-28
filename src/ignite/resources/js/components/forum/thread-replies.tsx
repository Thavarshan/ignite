import Link from "@/lib/link";
import { useState, type SubmitEvent } from "react";
import { MessageCircle, Pencil, Send, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { LoadError } from "@/components/common/load-error";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Kbd } from "@/components/ui/kbd";
import { Textarea } from "@/components/ui/textarea";
import { repliesApi, type Reply } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { Hint } from "@/components/common/hint";
import { RelativeTime } from "@/components/common/relative-time";
import { formatDateTime, isEdited } from "@/lib/format";

interface ThreadRepliesProps {
  token: string;
  threadSlug: string;
  authorName: string;
  authorId?: number;
  replies: Reply[] | undefined;
  error: unknown;
  userId: number | undefined;
  isAdmin: boolean;
  canRead: boolean;
  canCreate: boolean;
  canUpdate: boolean;
  canDelete: boolean;
  onReload: () => void;
}

/**
 * Replies section of a thread page. Lists the replies with edit and delete
 * actions where allowed, then shows the reply form or a note that replying is
 * not allowed.
 */
export function ThreadReplies({
  token,
  threadSlug,
  authorName,
  authorId,
  replies,
  error,
  userId,
  isAdmin,
  canRead,
  canCreate,
  canUpdate,
  canDelete,
  onReload,
}: ThreadRepliesProps) {
  const count = replies?.length ?? 0;

  return (
    <section className="mt-10 space-y-4">
      <h2 className="flex items-center gap-2 text-lg font-semibold tracking-tight">
        <MessageCircle className="size-5 text-muted-foreground" />
        {count > 0
          ? `${count} ${count === 1 ? "reply" : "replies"}`
          : "Replies"}
      </h2>

      {!canRead ? (
        <p className="text-sm text-muted-foreground">
          You do not have permission to view replies.
        </p>
      ) : error ? (
        <LoadError error={error} onRetry={onReload} />
      ) : (
        <ReplyList
          token={token}
          replies={replies ?? []}
          authorId={authorId}
          userId={userId}
          isAdmin={isAdmin}
          canUpdate={canUpdate}
          canDelete={canDelete}
          onReload={onReload}
        />
      )}

      {canCreate ? (
        <ReplyComposer
          token={token}
          threadSlug={threadSlug}
          authorName={authorName}
          onPosted={onReload}
        />
      ) : (
        <p className="text-sm text-muted-foreground">
          You cannot reply in this thread.
        </p>
      )}
    </section>
  );
}

interface ReplyListProps {
  token: string;
  replies: Reply[];
  authorId?: number;
  userId: number | undefined;
  isAdmin: boolean;
  canUpdate: boolean;
  canDelete: boolean;
  onReload: () => void;
}

function ReplyList({
  token,
  replies,
  authorId,
  userId,
  isAdmin,
  canUpdate,
  canDelete,
  onReload,
}: ReplyListProps) {
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editBody, setEditBody] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  async function handleSaveReply(replyId: number) {
    setSavingEdit(true);
    try {
      await repliesApi.update(token, replyId, editBody.trim());
      toast.success("Reply updated");
      setEditingId(null);
      onReload();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleDeleteReply(replyId: number) {
    try {
      await repliesApi.remove(token, replyId);
      toast.success("Reply deleted");
      onReload();
    } catch (error) {
      toast.error(errorMessage(error));
    }
  }

  return (
    <ul className="space-y-3">
      {replies.map((reply) => {
        const owns = userId === reply.author.id;
        return (
          <ReplyItem
            key={reply.id}
            reply={reply}
            byThreadAuthor={authorId === reply.author.id}
            canEdit={isAdmin || (owns && canUpdate)}
            canDelete={isAdmin || (owns && canDelete)}
            editing={editingId === reply.id}
            editBody={editBody}
            saving={savingEdit}
            onStartEdit={() => {
              setEditingId(reply.id);
              setEditBody(reply.body);
            }}
            onEditBodyChange={setEditBody}
            onCancelEdit={() => {
              setEditingId(null);
            }}
            onSave={() => handleSaveReply(reply.id)}
            onDelete={() => handleDeleteReply(reply.id)}
          />
        );
      })}
    </ul>
  );
}

interface ReplyItemProps {
  reply: Reply;
  byThreadAuthor: boolean;
  canEdit: boolean;
  canDelete: boolean;
  editing: boolean;
  editBody: string;
  saving: boolean;
  onStartEdit: () => void;
  onEditBodyChange: (body: string) => void;
  onCancelEdit: () => void;
  onSave: () => Promise<void>;
  onDelete: () => Promise<void>;
}

function ReplyItem({
  reply,
  byThreadAuthor,
  canEdit,
  canDelete,
  editing,
  editBody,
  saving,
  onStartEdit,
  onEditBodyChange,
  onCancelEdit,
  onSave,
  onDelete,
}: ReplyItemProps) {
  return (
    <li>
      <Card className="transition-colors hover:border-foreground/20">
        <CardContent className="space-y-3">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <UserAvatar name={reply.author.name} className="size-8" />
              <div className="text-sm font-medium flex flex-col">
                <Link
                  href={`/users/${reply.author.username}`}
                  className="hover:underline"
                >
                  {reply.author.name}
                </Link>
                <span className="text-xs font-normal text-muted-foreground">
                  @{reply.author.username}
                </span>
              </div>
              {byThreadAuthor ? (
                <Badge variant="secondary">Author</Badge>
              ) : null}
            </div>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              {isEdited(reply.created_at, reply.updated_at) ? (
                <Hint label={`Edited ${formatDateTime(reply.updated_at)}`}>
                  <span tabIndex={0}>(edited)</span>
                </Hint>
              ) : null}
              <RelativeTime value={reply.created_at} />
            </div>
          </div>
          {editing ? (
            <div className="space-y-2">
              <Textarea
                aria-label="Edit reply"
                rows={4}
                maxLength={10000}
                value={editBody}
                onChange={(event) => {
                  onEditBodyChange(event.target.value);
                }}
              />
              <div className="flex justify-end gap-2">
                <Button variant="outline" size="sm" onClick={onCancelEdit}>
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={saving || !editBody.trim()}
                  onClick={() => void onSave()}
                >
                  Save
                </Button>
              </div>
            </div>
          ) : (
            <p className="whitespace-pre-wrap text-sm leading-6">
              {reply.body}
            </p>
          )}
          {editing ? null : (
            <div className="flex justify-end gap-1">
              {canEdit ? (
                <Button variant="ghost" size="sm" onClick={onStartEdit}>
                  <Pencil />
                  Edit
                </Button>
              ) : null}
              {canDelete ? (
                <ConfirmDialog
                  title="Delete this reply?"
                  description="This reply will be removed from the thread."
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
          )}
        </CardContent>
      </Card>
    </li>
  );
}

interface ReplyComposerProps {
  token: string;
  threadSlug: string;
  authorName: string;
  onPosted: () => void;
}

function ReplyComposer({
  token,
  threadSlug,
  authorName,
  onPosted,
}: ReplyComposerProps) {
  const [draft, setDraft] = useState("");
  const [posting, setPosting] = useState(false);

  async function handlePost(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setPosting(true);
    try {
      await repliesApi.create(token, threadSlug, draft.trim());
      setDraft("");
      onPosted();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setPosting(false);
    }
  }

  return (
    <form
      onSubmit={(event) => void handlePost(event)}
      className="space-y-3 rounded-xl border bg-card p-4 shadow-sm"
    >
      <Textarea
        aria-label="Write a reply"
        placeholder={`Reply to ${authorName}`}
        rows={4}
        maxLength={10000}
        value={draft}
        onChange={(event) => {
          setDraft(event.target.value);
        }}
        onKeyDown={(event) => {
          if (
            event.key === "Enter" &&
            (event.metaKey || event.ctrlKey) &&
            draft.trim() &&
            !posting
          ) {
            event.currentTarget.form?.requestSubmit();
          }
        }}
      />
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs text-muted-foreground">
          <Kbd>⌘</Kbd> <Kbd>Enter</Kbd> to post · {draft.length}/10000
        </p>
        <Button type="submit" disabled={posting || !draft.trim()}>
          <Send />
          Post reply
        </Button>
      </div>
    </form>
  );
}
